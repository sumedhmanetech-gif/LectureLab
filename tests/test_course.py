import json
import unittest
from unittest.mock import patch
from course import chunks, parse_transcript, add_transcript, restore, process_section, export_markdown

class CourseTests(unittest.TestCase):
    def course(self):
        return {'version':1,'language':'English','level':'Beginner','videos':[],'log':[]}

    def test_subtitles_and_plain_text(self):
        cues = parse_transcript('1\n00:01:02,000 --> 00:01:05,000\nHello Python\n\n2\n01:00:00,000 --> 01:00:03,000\nFunctions')
        self.assertEqual([x['start'] for x in cues], [62,3600])
        self.assertEqual(cues[0]['text'],'Hello Python')
        self.assertIsNone(parse_transcript('hello')[0]['start'])

    def test_twelve_hours_no_loss_and_bounded_requests(self):
        cues = [{'start':i*10,'text':'Python variables and functions. '*30} for i in range(4320)]
        parts = chunks(cues)
        self.assertGreater(len(parts),100)
        self.assertEqual(''.join(c['text'] for c in cues), ''.join(c['text'] for p in parts for c in p))
        self.assertTrue(all(sum(len(c['text']) for c in p)<=14000 for p in parts))
        self.assertEqual(parts[-1][-1]['start'],43190)
        self.assertEqual(len(chunks([{'start':None,'text':'x'*30000}])),3)

    def test_checkpoint_keeps_completed_work(self):
        c=self.course()
        add_transcript(c,'Python','',parse_transcript('x'*30000))
        c['videos'][0]['sections'][0]['notes']='Saved explanation'
        loaded=restore(json.dumps(c))
        self.assertEqual(loaded['videos'][0]['sections'][0]['notes'],'Saved explanation')
        self.assertIn('Saved explanation',export_markdown(loaded))
        self.assertFalse(add_transcript(c,'Python','',parse_transcript('x'*30000)))
        loaded['videos'][0]['link']='https://example.com'
        with self.assertRaises(ValueError): restore(json.dumps(loaded))

    def test_generation_and_failure_preserve_work(self):
        c=self.course();add_transcript(c,'Python','',parse_transcript('x'*30000))
        v=c['videos'][0];s=v['sections'][0]
        with patch('course.call_gemini',return_value='Detailed notes') as call:
            process_section(object(),c,v,s)
        self.assertIn('ILLUSTRATIVE',call.call_args.args[1])
        with patch('course.call_gemini',side_effect=TimeoutError):
            with self.assertRaises(TimeoutError):process_section(object(),c,v,v['sections'][1])
        self.assertEqual(s['notes'],'Detailed notes')
        self.assertIsNone(v['sections'][1]['notes'])

    def test_workspace_opens(self):
        from streamlit.testing.v1 import AppTest
        with patch('gemini_client.get_client',return_value=None):
            app=AppTest.from_file(str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'app.py')).run()
            app.radio[0].set_value('Long course').run()
            self.assertEqual(len(app.exception),0)
            self.assertTrue(any('Long lectures' in t.value for t in app.title))
