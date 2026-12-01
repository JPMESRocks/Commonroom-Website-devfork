import unittest
from datetime import datetime, timedelta, timezone

from app import create_app, db
from app.main.views import _build_post_page_feedback_stats
from app.models import Post, PostPageFeedback, Role, User


class PostPageFeedbackTestCase(unittest.TestCase):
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

    def test_feedback_is_placed_after_reading_and_without_the_visit_survey(self):
        db.session.add_all([Post(body=f'Example post {number}', is_starter=True) for number in range(4)])
        db.session.commit()

        html = self.client.get('/post').get_data(as_text=True)

        self.assertLess(html.index("What's missing here?"), html.index('Example post 3'))
        self.assertLess(html.index('Example post 1'), html.index('What are you here for today?'))
        self.assertLess(html.index('What are you here for today?'), html.index('Example post 0'))
        self.assertNotIn('<aside class="visit-purpose-survey"', html)

    def test_anonymous_answers_and_optional_details_are_saved_once(self):
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'reason', 'step': 'start', 'choice': 'paused',
        }).status_code, 302)
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'reason', 'step': 'followup', 'follow_up': 'privacy',
        }).status_code, 302)
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'reason', 'step': 'start', 'choice': 'reading',
        }).status_code, 302)
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'missing', 'step': 'submit', 'message': 'I was hoping for more student stories.',
        }).status_code, 302)
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'missing', 'step': 'submit', 'message': 'A duplicate note.',
        }).status_code, 302)
        self.assertEqual(self.client.post('/post/feedback', data={
            'kind': 'reason', 'step': 'followup', 'follow_up': 'invalid',
        }).status_code, 400)

        self.assertEqual(PostPageFeedback.query.count(), 2)
        answer = PostPageFeedback.query.filter_by(kind='reason').one()
        self.assertEqual((answer.choice, answer.follow_up), ('paused', 'privacy'))
        note = PostPageFeedback.query.filter_by(kind='missing').one()
        self.assertEqual(note.message, 'I was hoping for more student stories.')
        stats = _build_post_page_feedback_stats(datetime.now(timezone.utc) - timedelta(days=1))
        self.assertEqual((stats['reasons'], stats['missing_notes']), (1, 1))

    def test_admin_can_read_written_feedback(self):
        db.session.add(PostPageFeedback(kind='missing', message='More student stories, please.'))
        db.session.add(User(email='admin@ethz.ch', username='admin-test', password='Password123', confirmed=True))
        db.session.commit()

        self.client.post('/auth/login', data={'email': 'admin@ethz.ch', 'password': 'Password123'})
        page = self.client.get('/analytics?range=1w')

        self.assertEqual(page.status_code, 200)
        self.assertIn(b'Post feedback', page.data)
        self.assertIn(b'More student stories, please.', page.data)


if __name__ == '__main__':
    unittest.main()
