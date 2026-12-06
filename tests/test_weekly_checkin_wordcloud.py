import unittest

from app import create_app, db
from app.checkin_wordcloud import group_checkin_answers
from app.main.views import _weekly_checkin_week_key
from app.models import WeeklyCheckInResponse


class WeeklyCheckInWordcloudTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app('testing')
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.first = self.app.test_client()
        self.second = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.context.pop()

    def test_similar_answers_make_one_larger_bubble_and_all_words_remain_visible(self):
        self.assertEqual(self.first.post('/weekly-checkin', data={'answer': 'Exercise sheets'}).status_code, 302)
        self.assertEqual(self.second.post('/weekly-checkin', data={'answer': 'problem sets'}).status_code, 302)

        page = self.first.get('/sunday-check-in').get_data(as_text=True)
        self.assertIn('What&#39;s taking up more time than it should this week?', page)
        self.assertIn('aria-label="Exercise sheets: 2 answers"', page)
        self.assertIn('--bubble-font-size:21px', page)
        self.assertIn('<li>Exercise sheets</li>', page)
        self.assertIn('<li>problem sets</li>', page)
        self.assertIn('value="Exercise sheets"', page)
        self.assertNotIn('sunday-checkin-dogs', page)

    def test_an_answer_can_be_changed_without_increasing_the_count(self):
        self.first.post('/weekly-checkin', data={'answer': 'Group project'})
        self.first.post('/weekly-checkin', data={'answer': 'Lecture recordings'})

        rows = WeeklyCheckInResponse.query.filter_by(week_key=_weekly_checkin_week_key()).all()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].answer, 'Lecture recordings')
        page = self.first.get('/').get_data(as_text=True)
        self.assertIn('Your answer is in the cloud', page)
        self.assertIn('aria-label="Lectures: 1 answer"', page)
        self.assertNotIn('Group project</li>', page)

    def test_old_poll_and_invalid_or_unsafe_answers_do_not_appear(self):
        db.session.add(WeeklyCheckInResponse(
            week_key=_weekly_checkin_week_key().replace('s3-', 's2-'),
            choice='plan_best', visitor_token='old-visitor',
        ))
        db.session.commit()

        for answer in ('', ' ', 'x' * 121, 'https://example.com', 'me@example.com'):
            self.assertEqual(self.first.post('/weekly-checkin', data={'answer': answer}).status_code, 400)
        self.assertEqual(self.first.post('/weekly-checkin', data={
            'answer': '<script>alert(1)</script>', 'next': '//evil.example',
        }).headers['Location'], '/sunday-check-in')
        page = self.first.get('/sunday-check-in').get_data(as_text=True)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('plan_best', page)

    def test_wording_variants_are_grouped_without_merging_unrelated_topics(self):
        bubbles = group_checkin_answers([
            'lab report', 'Lab reports', 'group work', 'exam prep', 'studying for exams',
        ])
        self.assertEqual([(item['label'], item['count']) for item in bubbles], [
            ('Exam prep', 2), ('lab report', 2), ('Group work', 1),
        ])


if __name__ == '__main__':
    unittest.main()
