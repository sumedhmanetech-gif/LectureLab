from pathlib import Path
import tomllib
import unittest
from flashcard_view import build_flashcard_html

ROOT = Path(__file__).resolve().parents[1]


def contrast(first, second):
    def luminance(colour):
        channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return sum(v * weight for v, weight in zip(linear, (0.2126, 0.7152, 0.0722)))
    values = sorted((luminance(first), luminance(second)))
    return (values[1] + 0.05) / (values[0] + 0.05)


class ThemeTest(unittest.TestCase):
    def test_native_light_and_dark_are_configured_without_forcing_a_base(self):
        theme = tomllib.loads((ROOT / '.streamlit/config.toml').read_text())['theme']
        self.assertNotIn('base', theme)
        self.assertNotIn('backgroundColor', theme)
        for mode in ('light', 'dark'):
            self.assertGreaterEqual(contrast(theme[mode]['textColor'], theme[mode]['backgroundColor']), 4.5)
            self.assertGreaterEqual(contrast('#ffffff', theme[mode]['primaryColor']), 4.5)

    def test_flashcard_theme_selection_and_safe_default(self):
        for mode in ('light', 'dark'):
            page = build_flashcard_html('Q', 'A', 0, 1, None, 'Lecture', theme=mode)
            self.assertIn(f'data-theme="{mode}"', page)
            self.assertIn('rotateY(180deg)', page)
        page = build_flashcard_html('Q', 'A', 0, 1, None, 'Lecture', theme='"><script>bad()</script>')
        self.assertIn('data-theme="light"', page)
        self.assertNotIn('<script>bad()</script>', page)

    def test_card_body_and_muted_text_contrast_in_both_modes(self):
        for foreground, background in [
            ('#242820', '#fff4c2'), ('#242820', '#e4edcf'),
            ('#f2efe4', '#343024'), ('#f2efe4', '#273b2c'),
            ('#606553', '#f6f3eb'), ('#c0c8b9', '#171c18'),
            ('#b83b1e', '#f6f3eb'), ('#ffad8f', '#171c18'),
        ]:
            with self.subTest(foreground=foreground, background=background):
                self.assertGreaterEqual(contrast(foreground, background), 4.5)
