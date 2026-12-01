import unittest

from app import create_app, db
from app.models import ExperienceFeedback, Role


class ExperienceFeedbackTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app.config.update(WTF_CSRF_ENABLED=False)
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        Role.insert_roles()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_tag_search_no_answer_saves_a_specific_follow_up_once(self):
        response = self.client.post('/experience-feedback', data={
            'context': 'tag_search', 'choice': 'no', 'follow_up': 'missing_tags',
        }, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ExperienceFeedback.query.count(), 1)
        self.assertEqual(ExperienceFeedback.query.one().follow_up, 'missing_tags')

        self.client.post('/experience-feedback', data={
            'context': 'tag_search', 'choice': 'no', 'follow_up': 'profiles_fit',
        }, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(ExperienceFeedback.query.count(), 1)

    def test_chat_feedback_rejects_unrelated_follow_up(self):
        response = self.client.post('/experience-feedback', data={
            'context': 'chat', 'choice': 'message', 'follow_up': 'missing_tags',
        })
        self.assertEqual(response.status_code, 400)


if __name__ == '__main__':
    unittest.main()
