import unittest
from unittest.mock import patch

from app import create_app, db
from app.models import (AuthFunnelAttempt, AuthFunnelEvent, ExperienceFeedback,
                        GeneralFeedback, OnboardingFeedback, PostPageFeedback,
                        Role, User, VisitPurposeSurveyEvent)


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
            self.assertEqual(GeneralFeedback.query.order_by(GeneralFeedback.id.desc()).first().follow_up_contact,
                             'helper@example.org')

            sent = self.client.post('/feedback', data=self.feedback_data(
                allow_follow_up='y', follow_up_contact='quiet-nebula-4318',
            ))
            self.assertEqual(sent.status_code, 302)
            self.assertEqual(send_email.call_args.kwargs['follow_up_contact'], 'quiet-nebula-4318')
            self.assertEqual(GeneralFeedback.query.order_by(GeneralFeedback.id.desc()).first().follow_up_contact,
                             'quiet-nebula-4318')

            sent = self.client.post('/feedback', data=self.feedback_data(
                follow_up_contact='should-not-be-sent@example.org',
            ))
            self.assertEqual(sent.status_code, 302)
            self.assertIsNone(send_email.call_args.kwargs['follow_up_contact'])
            self.assertIsNone(GeneralFeedback.query.order_by(GeneralFeedback.id.desc()).first().follow_up_contact)
            self.assertEqual(GeneralFeedback.query.count(), 3)
            self.assertTrue(all(row.is_logged_in is False for row in GeneralFeedback.query.all()))

    def test_logged_in_feedback_sends_status_but_never_account_username(self):
        db.session.add(User(email='reader@ethz.ch', username='private-account-name',
                            password='Password123', confirmed=True))
        db.session.commit()
        self.assertEqual(self.client.post('/auth/login', data={
            'email': 'reader@ethz.ch', 'password': 'Password123',
        }).status_code, 302)

        with patch('app.main.views.send_email') as send_email:
            response = self.client.post('/feedback', data=self.feedback_data())
            self.assertEqual(response.status_code, 302)
            self.assertTrue(send_email.call_args.kwargs['is_authenticated'])
            self.assertNotIn('user', send_email.call_args.kwargs)
            self.assertIsNone(send_email.call_args.kwargs['follow_up_contact'])

        row = GeneralFeedback.query.one()
        self.assertTrue(row.is_logged_in)
        self.assertIsNone(row.follow_up_contact)
        self.assertFalse(hasattr(row, 'user_id'))
        with self.app.test_request_context():
            from flask import render_template
            email_text = render_template('feedback/email/feedback.txt',
                category=row.category, feedback_type=row.feedback_type,
                message=row.message, allow_follow_up=row.allow_follow_up,
                follow_up_contact=row.follow_up_contact, is_authenticated=True)
        self.assertIn('Login status: Logged in', email_text)
        self.assertNotIn('private-account-name', email_text)

    def test_each_feedback_surface_records_only_login_status(self):
        visitor = self.app.test_client()
        visitor.post('/visit-purpose-survey', data={'audience': 'visitor', 'choice': 'read'})
        visitor.post('/post/feedback', data={'kind': 'reason', 'step': 'start', 'choice': 'reading'})
        visitor.post('/onboarding/feedback', data={'step': 'choice', 'choice': 'clear'})
        visitor.post('/experience-feedback', data={
            'context': 'tag_search', 'choice': 'no', 'follow_up': 'missing_tags',
        })

        db.session.add(User(email='reader@ethz.ch', username='private-account-name',
                            password='Password123', confirmed=True))
        db.session.commit()
        member = self.app.test_client()
        member.post('/auth/login', data={'email': 'reader@ethz.ch', 'password': 'Password123'})
        member.post('/visit-purpose-survey', data={'audience': 'existing', 'choice': 'read'})
        member.post('/post/feedback', data={'kind': 'reason', 'step': 'start', 'choice': 'reading'})
        member.post('/onboarding/feedback', data={'step': 'choice', 'choice': 'clear'})
        member.post('/experience-feedback', data={
            'context': 'tag_search', 'choice': 'no', 'follow_up': 'missing_tags',
        })

        for model in (VisitPurposeSurveyEvent, PostPageFeedback,
                      OnboardingFeedback, ExperienceFeedback):
            rows = model.query.order_by(model.id).all()
            self.assertEqual([row.is_logged_in for row in rows], [False, True], model.__name__)
            self.assertFalse(hasattr(rows[0], 'user_id'), model.__name__)
        self.assertFalse(hasattr(VisitPurposeSurveyEvent.query.first(), 'visitor_token'))

    def test_sign_in_exit_feedback_keeps_status_without_user_reference(self):
        db.session.add_all([
            AuthFunnelAttempt(attempt_token='visitor-feedback', action='post'),
            AuthFunnelAttempt(attempt_token='member-feedback', action='post'),
            User(email='reader@ethz.ch', username='private-account-name',
                 password='Password123', confirmed=True),
        ])
        db.session.commit()
        attempts = AuthFunnelAttempt.query.order_by(AuthFunnelAttempt.id).all()
        with self.client.session_transaction() as session:
            session['auth_funnel_attempt_id'] = attempts[0].id
        self.client.post('/analytics/auth-funnel-event', json={
            'event_type': 'survey_answered', 'page_key': 'login', 'reason': 'privacy',
        })

        member = self.app.test_client()
        member.post('/auth/login', data={'email': 'reader@ethz.ch', 'password': 'Password123'})
        with member.session_transaction() as session:
            session['auth_funnel_attempt_id'] = attempts[1].id
        member.post('/analytics/auth-funnel-event', json={
            'event_type': 'survey_answered', 'page_key': 'login', 'reason': 'privacy',
        })

        rows = AuthFunnelEvent.query.order_by(AuthFunnelEvent.id).all()
        self.assertEqual([row.is_logged_in for row in rows], [False, True])
        self.assertTrue(all(not hasattr(row, 'user_id') for row in rows))


if __name__ == '__main__':
    unittest.main()
