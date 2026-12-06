import unittest
from datetime import datetime, timedelta, timezone

from flask import g

from app import create_app, db
from app.main.views import _build_wellbeing_pulse_admin_stats
from app.models import Role, User, WellbeingPulseResponse


class WellbeingPulseTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_answer_hides_banner_through_reload_and_login_for_browser_session(self):
        self.assertIn(b'id="wellbeing-pulse"', self.client.get('/').data)

        response = self.client.post('/wellbeing-pulse', data={'value': '3'}, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'id="wellbeing-pulse"', response.data)
        self.assertNotIn(b'id="wellbeing-pulse"', self.client.get('/').data)
        self.assertEqual(WellbeingPulseResponse.query.count(), 1)
        self.assertEqual(WellbeingPulseResponse.query.one().value, 3)

        user = User(email='student@ethz.ch', username='student', password='Password123', confirmed=True)
        db.session.add(user)
        db.session.commit()
        self.assertEqual(self.client.post('/auth/login', data={
            'email': user.email, 'password': 'Password123',
        }).status_code, 302)
        self.assertNotIn(b'id="wellbeing-pulse"', self.client.get('/').data)
        claimed_answer = WellbeingPulseResponse.query.one()
        self.assertEqual(claimed_answer.user_id, user.id)
        self.assertIsNone(claimed_answer.visitor_token)

        fresh_session = self.app.test_client()
        self.assertEqual(fresh_session.post('/auth/login', data={
            'email': user.email, 'password': 'Password123',
        }).status_code, 302)
        self.assertIn(b'id="wellbeing-pulse"', fresh_session.get('/').data)

    def test_login_keeps_the_newer_answer_without_double_counting_the_day(self):
        response_day = datetime.now(timezone.utc).date().isoformat()
        first_user = User(email='first@ethz.ch', username='first', password='Password123', confirmed=True)
        second_user = User(email='second@ethz.ch', username='second', password='Password123', confirmed=True)
        db.session.add_all([first_user, second_user])
        db.session.flush()
        db.session.add(WellbeingPulseResponse(
            value=1, response_day=response_day, user_id=first_user.id,
            created_at=datetime.now(timezone.utc) - timedelta(hours=2),
        ))
        db.session.commit()

        self.client.post('/wellbeing-pulse', data={'value': '4'})
        self.client.post('/auth/login', data={'email': first_user.email, 'password': 'Password123'})
        first_answers = WellbeingPulseResponse.query.filter_by(
            response_day=response_day, user_id=first_user.id
        ).all()
        self.assertEqual(len(first_answers), 1)
        self.assertEqual(first_answers[0].value, 4)

        g.pop('_login_user', None)
        other_browser = self.app.test_client()
        other_browser.post('/wellbeing-pulse', data={'value': '2'})
        anonymous_answer = WellbeingPulseResponse.query.filter_by(user_id=None).one()
        anonymous_answer.created_at = datetime.now(timezone.utc) - timedelta(hours=2)
        db.session.add(WellbeingPulseResponse(
            value=5, response_day=response_day, user_id=second_user.id,
            created_at=datetime.now(timezone.utc),
        ))
        db.session.commit()
        other_browser.post('/auth/login', data={'email': second_user.email, 'password': 'Password123'})
        second_answers = WellbeingPulseResponse.query.filter_by(
            response_day=response_day, user_id=second_user.id
        ).all()
        self.assertEqual(len(second_answers), 1)
        self.assertEqual(second_answers[0].value, 5)
        self.assertEqual(WellbeingPulseResponse.query.count(), 2)

    def test_analytics_separates_signed_in_visitors_and_total_for_selected_period(self):
        self.app.config['TALKTO_ADMIN'] = 'admin@ethz.ch'
        student = User(email='student@ethz.ch', username='student', password='Password123', confirmed=True)
        second_student = User(email='other@ethz.ch', username='other', password='Password123', confirmed=True)
        admin = User(email='admin@ethz.ch', username='admin', password='Password123', confirmed=True)
        db.session.add_all([student, second_student, admin])
        db.session.commit()

        self.client.post('/wellbeing-pulse', data={'value': '3'})
        self.client.post('/auth/login', data={'email': student.email, 'password': 'Password123'})

        g.pop('_login_user', None)
        visitor_browser = self.app.test_client()
        visitor_response = visitor_browser.post('/wellbeing-pulse', data={'value': '1'})
        self.assertEqual(visitor_response.status_code, 302)
        self.assertEqual(WellbeingPulseResponse.query.filter_by(user_id=None).count(), 1)
        signed_in_browser = self.app.test_client()
        signed_in_browser.post('/auth/login', data={
            'email': second_student.email, 'password': 'Password123',
        })
        signed_in_browser.post('/wellbeing-pulse', data={'value': '5'})
        db.session.add(WellbeingPulseResponse(
            value=5, response_day=(datetime.now(timezone.utc) - timedelta(days=3)).date().isoformat(),
            user_id=student.id,
            created_at=datetime.now(timezone.utc) - timedelta(days=3),
        ))
        db.session.commit()

        segments = {item['key']: item for item in _build_wellbeing_pulse_admin_stats(
            datetime.now(timezone.utc) - timedelta(days=1)
        )['segments']}
        self.assertEqual([segments[key]['total'] for key in ('logged_in', 'visitors', 'total')], [2, 1, 3])
        self.assertEqual([choice['count'] for choice in segments['logged_in']['choices']], [0, 0, 1, 0, 1])
        self.assertEqual([choice['count'] for choice in segments['visitors']['choices']], [1, 0, 0, 0, 0])
        self.assertEqual([choice['count'] for choice in segments['total']['choices']], [1, 0, 1, 0, 1])

        admin_browser = self.app.test_client()
        self.assertEqual(admin_browser.post('/auth/login', data={
            'email': admin.email, 'password': 'Password123',
        }).status_code, 302)
        page = admin_browser.get('/analytics?range=24h')
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'How have students been feeling?', page.data)
        self.assertIn(b'SIGNED-IN USERS', page.data)
        self.assertIn(b'VISITORS', page.data)
        self.assertIn(b'ALL RESPONSES', page.data)

    def test_success_sets_a_browser_session_cookie_only(self):
        response = self.client.post('/wellbeing-pulse', data={'value': '4'})
        cookie = next(value for value in response.headers.getlist('Set-Cookie')
                      if value.startswith('commonroom_wellbeing_answered='))
        self.assertIn('HttpOnly', cookie)
        self.assertIn('SameSite=Lax', cookie)
        self.assertNotIn('Max-Age', cookie)
        self.assertNotIn('Expires=', cookie)

    def test_invalid_answer_does_not_hide_banner(self):
        self.assertEqual(self.client.post('/wellbeing-pulse', data={'value': '9'}).status_code, 400)
        self.assertIn(b'id="wellbeing-pulse"', self.client.get('/').data)
        self.assertEqual(WellbeingPulseResponse.query.count(), 0)


if __name__ == '__main__':
    unittest.main()
