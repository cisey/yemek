"""Public-data boundary regressions; synthetic data only."""
import ast
import json
import os
from pathlib import Path
import sys
import unittest

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
from ortak import script_json

MARKER = '<mark data-security-marker="true">literal</mark>'
URL = 'https://www.google.com/maps/place/example'
BAD = ['javascript:0', 'https://www.google.com.evil.invalid/maps/place/example',
       'https://www.google.com@evil.invalid/maps/place/example',
       'https://www.google.com/other', 'data:text/plain,marker']


class SecurityRendering(unittest.TestCase):
    def test_script_json(self):
        source = {'value': '</ScRiPt>' + MARKER + '&' + chr(0x2028)}
        encoded = script_json(source, ensure_ascii=False)
        self.assertEqual(json.loads(encoded), source)
        self.assertNotIn('<', encoded)
        self.assertNotIn('&', encoded)
        self.assertNotIn(chr(0x2028), encoded)

    def test_real_renderer_in_browser(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            args = dict(headless=True)
            if os.environ.get('YEMEK_CHROMIUM'):
                args['executable_path'] = os.environ['YEMEK_CHROMIUM']
            browser = p.chromium.launch(**args)
            for name in ('harita.html', 'bolge.html'):
                for width in (390, 1366):
                    with self.subTest(name=name, width=width):
                        # Run exact production renderer functions in a fresh synthetic document.
                        page = browser.new_page(viewport={'width': width, 'height': 844})
                        page.set_content('<main id="fixture"></main>')
                        src = (BASE / name).read_text(encoding='utf-8')
                        start = src.index('function safeMapsUrl(')
                        end = src.index('function ozetDoldur(', start)
                        page.add_script_tag(content=src[start:end])
                        values = [{'l': URL, 'n': 'Valid', 'p': '4,8', 'y': 100, 't': 'Lokanta'}]
                        values += [{'l': u, 'n': MARKER, 'p': MARKER, 'y': MARKER, 't': MARKER} for u in BAD]
                        page.evaluate('(rows) => document.querySelector("#fixture").innerHTML = rows.map(r => yerKarti(r, null)).join("")', values)
                        self.assertEqual(page.locator('[data-security-marker]').count(), 0)
                        self.assertEqual(page.locator('a.yer').count(), 1)
                        self.assertEqual(page.locator('a.yer').get_attribute('href'), URL)
                        self.assertEqual(page.locator('div.yer').count(), len(BAD))
                        self.assertIn('100 yorum', page.locator('a.yer').inner_text())
                        self.assertIn('— yorum', page.locator('div.yer').first.inner_text())
                        page.close()
            # Actual generated province JS helpers, extracted without execution of the data builder.
            tree = ast.parse((BASE / 'il_uret.py').read_text(encoding='utf-8'))
            node = next(n for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.value, ast.BinOp)
                        and any(isinstance(t, ast.Name) and t.id == 'JS' for t in n.targets))
            js = node.value.left.value % '[]'
            start, end = js.index('function safeLink('), js.index('var param=new URLSearchParams')
            page = browser.new_page()
            page.set_content('<main id="fixture"></main>')
            page.add_script_tag(content="function esc(v) {const e=document.createElement('div');e.textContent=v;return e.innerHTML.replaceAll('\"','&quot;')}" + js[start:end])
            self.assertEqual(page.evaluate('(urls)=>urls.map(mapLink)', BAD), [''] * len(BAD))
            self.assertEqual(page.evaluate('(u)=>mapLink(u)', URL), URL)
            self.assertEqual(page.evaluate('()=>cidLink("6731875074267125376")'), 'https://www.google.com/maps?cid=6731875074267125376')
            self.assertEqual(page.evaluate('()=>cidLink("0&x=1")'), '')
            page.close()
            browser.close()


if __name__ == '__main__':
    unittest.main()
