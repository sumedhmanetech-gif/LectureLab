import unittest
from flashcard_view import build_flashcard_html


class FlashcardViewTest(unittest.TestCase):
    def test_content_is_escaped_and_thumbnail_is_validated(self):
        page = build_flashcard_html('<script>alert(1)</script>', 'A & B', 0, 3, 'bad"id', '<Title>')
        self.assertNotIn('<script>alert(1)</script>', page)
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('A &amp; B', page)
        self.assertNotIn('i.ytimg.com', page)
        self.assertIn('CARD 1 / 3', page)

    def test_video_image_flip_controls_and_reduced_motion(self):
        page = build_flashcard_html('Question?', 'Answer.', 1, 3, 'abcdefghijk', 'Lecture')
        self.assertIn('https://i.ytimg.com/vi/abcdefghijk/hqdefault.jpg', page)
        self.assertIn('rotateY(180deg)', page)
        self.assertIn('prefers-reduced-motion', page)
        self.assertIn('aria-pressed', page)
        self.assertIn('CARD 2 / 3', page)
