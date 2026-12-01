import unittest
from datetime import datetime, timedelta, timezone

from app import create_app, db
from app.main.views import _build_onboarding_feedback_stats
from app.models import OnboardingFeedback, Role, User


class OnboardingFeedbackTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app.config.update(WTF_CSRF_ENABLED=False, TALKTO_ADMIN='admin@ethz.ch')
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_question_appears_after_guide_without_competing_survey(self):
        html = self.client.get('/onboarding').get_data(as_text=True)

        self.assertLess(html.index('Found someone? Say hi.'), html.index('What would you still like to understand better?'))
        self.assertLess(html.index('What would you still like to understand better?'), html.index('Before you run off'))
        self.assertNotIn('<aside class="visit-purpose-survey"', html)
        self.assertIn('name="choice" value="privacy"', html)
        self.assertIn('name="profile_status" value="yes"', html)
        self.assertIn('name="profile_status" value="no"', html)

    def test_visitor_can_answer_once_and_optionally_add_detail(self):
        response = self.client.post('/onboarding/feedback', data={
            'step': 'choice', 'choice': 'privacy', 'profile_status': 'no',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'choice', 'choice': 'posts',
        }).status_code, 302)
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'detail', 'detail': 'Please show who can see my email.',
        }).status_code, 302)
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'detail', 'detail': 'Overwrite the note.',
        }).status_code, 302)
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'choice', 'choice': 'invalid',
        }).status_code, 400)
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'choice', 'choice': 'privacy', 'profile_status': 'unknown',
        }).status_code, 400)

        row = OnboardingFeedback.query.one()
        self.assertEqual((row.choice, row.profile_status, row.detail),
                         ('privacy', 'no', 'Please show who can see my email.'))
        html = self.client.get('/onboarding').get_data(as_text=True)
        self.assertIn('Thank you. Your answer helps me improve this guide.', html)
        stats = _build_onboarding_feedback_stats(datetime.now(timezone.utc) - timedelta(days=1))
        self.assertEqual(stats['total'], 1)
        self.assertEqual(stats['choices'][1], ('How anonymity works', 1))
        self.assertEqual(stats['profile_statuses'][1], ('No profile yet', 1))

    def test_admin_can_read_feedback_and_clear_answers_have_no_detail(self):
        self.client.post('/onboarding/feedback', data={'step': 'choice', 'choice': 'clear'})
        self.assertEqual(self.client.post('/onboarding/feedback', data={
            'step': 'detail', 'detail': 'This should not be saved.',
        }).status_code, 400)
        db.session.add(OnboardingFeedback(choice='matching', profile_status='yes', detail='Show how profiles match.'))
        db.session.add(User(email='admin@ethz.ch', username='admin-test', password='Password123', confirmed=True))
        db.session.commit()

        self.client.post('/auth/login', data={'email': 'admin@ethz.ch', 'password': 'Password123'})
        page = self.client.get('/analytics?range=1w')
        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Onboarding feedback', page.data)
        self.assertIn(b'Show how profiles match.', page.data)


if __name__ == '__main__':
    unittest.main()
