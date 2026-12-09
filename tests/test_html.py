import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

import asciify_ps as app


class AnsiToHtmlTests(unittest.TestCase):
    def test_page_is_a_standalone_dark_monospace_document(self):
        doc = app.ansi_to_html("hello")
        self.assertTrue(doc.startswith("<!DOCTYPE html>"))
        self.assertIn("<html", doc)
        self.assertIn("</html>", doc)
        self.assertIn("<style>", doc)
        self.assertIn("background", doc)
        self.assertIn("monospace", doc)
        self.assertIn(app.PREVIEW_BG, doc)

    def test_colored_run_becomes_a_span_with_its_color(self):
        doc = app.ansi_to_html("\033[38;2;255;0;0mRED\033[0m")
        self.assertIn('<span style="color:#ff0000">RED</span>', doc)
        self.assertEqual(doc.count("<span"), 1)

    def test_adjacent_same_color_text_forms_one_span(self):
        doc = app.ansi_to_html("\033[31mREDGREEN\033[0m")
        self.assertIn('<span style="color:#f38ba8">REDGREEN</span>', doc)
        self.assertEqual(doc.count("<span"), 1)

    def test_xterm256_and_ansi16_codes_resolve_to_hex(self):
        doc = app.ansi_to_html("\033[38;5;196mA\033[31mB\033[0m")
        self.assertIn('<span style="color:#ff0000">A</span>', doc)
        self.assertIn('<span style="color:#f38ba8">B</span>', doc)

    def test_unknown_sgr_keeps_the_current_color(self):
        doc = app.ansi_to_html("\033[31mX\033[1mY\033[0m")
        self.assertIn('<span style="color:#f38ba8">X</span>', doc)
        self.assertIn('<span style="color:#f38ba8">Y</span>', doc)

    def test_text_is_escaped(self):
        doc = app.ansi_to_html('<&">')
        self.assertIn("&lt;&amp;&quot;", doc)
        self.assertNotIn("<&", doc)

    def test_empty_input_still_produces_a_valid_page(self):
        doc = app.ansi_to_html("")
        self.assertTrue(doc.startswith("<!DOCTYPE html>"))
        self.assertIn("</html>", doc)
        self.assertEqual(doc.count("<span"), 0)

    def test_art_is_wrapped_in_a_pre_block_inside_body(self):
        doc = app.ansi_to_html("A\nB")
        body, pre_open, pre_close = doc.index("<body>"), doc.index("<pre>"), doc.index("</pre>")
        self.assertLess(body, pre_open)
        self.assertLess(pre_open, pre_close)
        wrapped = doc[pre_open:pre_close]
        self.assertIn("A", wrapped)
        self.assertIn("B", wrapped)
        self.assertEqual(wrapped.count("A"), 1)


class HtmlSaveTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.gui = app.AsciiGUI(self.root, enable_dnd=False)
        self.temp = tempfile.TemporaryDirectory()

    def tearDown(self):
        for callback in self.root.tk.splitlist(self.root.tk.call('after', 'info')):
            self.root.after_cancel(callback)
        self.root.destroy()
        self.temp.cleanup()

    def test_save_menu_has_html_entry(self):
        menu = self.gui._save_menu
        labels = [menu.entrycget(i, "label") for i in range(menu.index("end") + 1)]
        self.assertIn("Save .html", labels)

    def test_save_html_writes_standalone_page(self):
        out = Path(self.temp.name) / "art.html"
        self.gui.ansi_text = "\033[38;2;255;0;0mA\033[0mB"
        with patch.object(app.filedialog, "asksaveasfilename", return_value=str(out)):
            self.gui._save_html()
        doc = out.read_text(encoding="utf-8")
        self.assertTrue(doc.startswith("<!DOCTYPE html>"))
        self.assertIn('<span style="color:#ff0000">A</span>', doc)
        self.assertIn("</html>", doc)

    def test_save_html_requires_rendered_art(self):
        out = Path(self.temp.name) / "empty.html"
        with patch.object(app.filedialog, "asksaveasfilename", return_value=str(out)):
            self.gui._save_html()
        self.assertFalse(out.exists())


if __name__ == '__main__':
    unittest.main()