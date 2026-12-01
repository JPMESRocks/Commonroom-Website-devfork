import unittest
from unittest.mock import patch

from app import create_app, db
from app.models import Role


class FeedbackFollowUpTestCase(unittest.TestCase):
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

    def feedback_data(self, **overrides):
        data = {
            'category': 'onboarding',
            'feedback_type': 'other',
            'message': 'This part of the introduction was unclear to me.',
        }
        data.update(overrides)
        return data

    def test_contact_is_requested_only_for_follow_up_and_sent_with_feedback(self):
        html = self.client.get('/feedback').get_data(as_text=True)
        self.assertIn('id="feedback-follow-up-contact"', html)
        self.assertIn('id="follow_up_contact"', html)

        with patch('app.main.views.send_email') as send_email:
            missing = self.client.post('/feedback', data=self.feedback_data(allow_follow_up='y'))
            self.assertEqual(missing.status_code, 200)
            self.assertIn(b'Please enter a username or email address', missing.data)
            send_email.assert_not_called()

            sent = self.client.post('/feedback', data=self.feedback_data(
                allow_follow_up='y', follow_up_contact='helper@example.org',
            ))
            self.assertEqual(sent.status_code, 302)
            self.assertEqual(send_email.call_args.kwargs['follow_up_contact'], 'helper@example.org')

            sent = self.client.post('/feedback', data=self.feedback_data(
                allow_follow_up='y', follow_up_contact='quiet-nebula-4318',
            ))
            self.assertEqual(sent.status_code, 302)
            self.assertEqual(send_email.call_args.kwargs['follow_up_contact'], 'quiet-nebula-4318')

            sent = self.client.post('/feedback', data=self.feedback_data(
                follow_up_contact='should-not-be-sent@example.org',
            ))
            self.assertEqual(sent.status_code, 302)
            self.assertIsNone(send_email.call_args.kwargs['follow_up_contact'])


if __name__ == '__main__':
    unittest.main()
