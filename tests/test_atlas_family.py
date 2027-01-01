"""Fast local contract checks for the Atlas design family (stdlib only)."""
from pathlib import Path
import re
import unittest
ROOT=Path(__file__).resolve().parents[1]

class AtlasFamilyTests(unittest.TestCase):
    def test_palette_and_focus(self):
        css=(ROOT/'atlas-family.css').read_text(encoding='utf8')
        for token in ('#f4f6f9','#121722','#111827','#f1f5f9','#cbd5e1','#394557','#0369a1','#38bdf8','Segoe UI','min-height:44px','outline:3px'):
            self.assertIn(token,css)
        self.assertIn('html[data-tema="light"]',css)
        self.assertIn('html[data-tema="dark"]',css)

    def test_source_asset_paths(self):
        for name in ('index.html','mekanlar.html','harita.html','bolge.html','yakinimda.html','puanlama.html','gizlilik.html','404.html','ulusal_sablon.html'):
            self.assertEqual((ROOT/name).read_text(encoding='utf8').count('href="./atlas-family.css"'),1,name)
        for name in ('rehber.html','populer.html'):
            self.assertEqual((ROOT/'templates'/name).read_text(encoding='utf8').count('href="../atlas-family.css"'),1,name)
        self.assertIn('"atlas-family.css",',(ROOT/'site_derle.py').read_text(encoding='utf8'))

    def test_generated_asset_if_built(self):
        site=ROOT/'_site'
        if not site.is_dir():self.skipTest('Run site_derle.py --cikti _site for generated Pages package')
        self.assertTrue((site/'atlas-family.css').is_file())
        for name in ('index.html','ara.html','kesfet.html','rehberler/Sapanca.html','populer/Sakarya.html'):
            file=site/name
            self.assertTrue(file.is_file(),name)
            match=re.search(r'href="([^"]*atlas-family\.css)"',file.read_text(encoding='utf8'))
            self.assertIsNotNone(match,name)
            self.assertTrue((file.parent/match.group(1)).is_file(),name)

    def test_favicon_source(self):
        from xml.etree import ElementTree
        svg = ElementTree.parse(ROOT/'favicon.svg').getroot()
        self.assertEqual(svg.attrib['viewBox'], '0 0 64 64')
        self.assertEqual(svg.find('{http://www.w3.org/2000/svg}rect').attrib['fill'], '#c2410c')
        self.assertEqual((ROOT/'index.html').read_text(encoding='utf8').count('href="./favicon.svg"'), 1)

    def test_favicon_preserves_unicode_head(self):
        from tempfile import TemporaryDirectory
        from site_derle import _favicon_ekle
        with TemporaryDirectory() as temp:
            root=Path(temp)
            guide=root/'rehberler'/'Ornek.html'
            guide.parent.mkdir()
            original='<html><head><title>İl ve İlçe</title></HEAD><body>İçerik</body></html>'
            guide.write_text(original,encoding='utf8')
            _favicon_ekle(root)
            expected=original.replace('</HEAD>','<link rel="icon" type="image/svg+xml" href="../favicon.svg">\n</HEAD>')
            self.assertEqual(guide.read_text(encoding='utf8'),expected)
            _favicon_ekle(root)
            self.assertEqual(guide.read_text(encoding='utf8'),expected)

    def test_favicon_paths_if_built(self):
        site=ROOT/'_site'
        if not site.is_dir():self.skipTest('Run site_derle.py --cikti _site for generated Pages package')
        self.assertTrue((site/'favicon.svg').is_file())
        pages=[*site.rglob('*.html'), *site.rglob('*.htm')]
        self.assertGreater(len(pages), 900)
        for page in pages:
            html=page.read_text(encoding='utf8')
            head=re.search(r'<head\b.*?</head\s*>', html, re.IGNORECASE|re.DOTALL)
            self.assertIsNotNone(head,str(page))
            match=re.findall(r'<link rel="icon" type="image/svg\+xml" href="([^"]+)">', head.group())
            self.assertEqual(html.count('rel="icon"'),1,str(page))
            self.assertEqual(len(match),1,str(page))
            self.assertEqual((page.parent/match[0]).resolve(), (site/'favicon.svg').resolve(),str(page))


if __name__=='__main__':unittest.main()
