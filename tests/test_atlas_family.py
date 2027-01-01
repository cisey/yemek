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
        import hashlib
        version=hashlib.sha256((site/'atlas-family.css').read_bytes()).hexdigest()[:12]
        for file in site.rglob("*.html"):
            match=re.search(r'href="([^"]*atlas-family\.css)\?v=([0-9a-f]{12})"',file.read_text(encoding='utf8'))
            self.assertIsNotNone(match,str(file))
            self.assertEqual(match[2],version,str(file))
            self.assertTrue((file.parent/match[1]).is_file(),str(file))

    def test_shared_css_version_changes_with_content(self):
        from tempfile import TemporaryDirectory
        from site_derle import _surumlu_stil
        with TemporaryDirectory() as temp:
            site=Path(temp); (site/"rehberler").mkdir()
            root=site/"index.html"; nested=site/"rehberler"/"Nizip.html"
            root.write_text('<head><link rel="stylesheet" href="./atlas-family.css"></head>',encoding="utf8")
            nested.write_text('<head><link rel="stylesheet" href="../atlas-family.css"></head>',encoding="utf8")
            css=site/"atlas-family.css";css.write_text("body{}",encoding="utf8")
            _surumlu_stil(site)
            first=[p.read_text(encoding="utf8") for p in (root,nested)]
            self.assertTrue(all("?v=" in h for h in first))
            _surumlu_stil(site);self.assertEqual(first,[p.read_text(encoding="utf8") for p in (root,nested)])
            css.write_text("body{color:red}",encoding="utf8")
            _surumlu_stil(site)
            next=[p.read_text(encoding="utf8") for p in (root,nested)]
            self.assertNotEqual(first,next)
            self.assertTrue(all(h.count("?v=")==1 for h in next))

    def test_shared_navigation_version_changes_with_content(self):
        from tempfile import TemporaryDirectory
        from site_derle import _surumlu_nav
        with TemporaryDirectory() as temp:
            site=Path(temp); (site/"rehberler").mkdir()
            root=site/"index.html"; nested=site/"rehberler"/"Nizip.html"
            root.write_text('<body><script src="nav.js"></script></body>',encoding="utf8")
            nested.write_text('<body><script src="../nav.js"></script></body>',encoding="utf8")
            nav=site/"nav.js";nav.write_text("void 0",encoding="utf8")
            _surumlu_nav(site)
            first=[p.read_text(encoding="utf8") for p in (root,nested)]
            self.assertTrue(all("?v=" in h for h in first))
            _surumlu_nav(site);self.assertEqual(first,[p.read_text(encoding="utf8") for p in (root,nested)])
            nav.write_text("void 1",encoding="utf8");_surumlu_nav(site)
            updated=[p.read_text(encoding="utf8") for p in (root,nested)]
            self.assertNotEqual(first,updated)
            self.assertTrue(all(h.count("?v=")==1 for h in updated))

    def test_only_shared_font_on_atlas_sources(self):
        paths=[ROOT/name for name in ('index.html','harita.html','mekanlar.html','puanlama.html','ulusal_sablon.html','yakinimda.html','nav.js','atlas-family.css')]
        paths += list((ROOT/'templates').glob('*.html'))
        for path in paths:
            self.assertNotIn('plus jakarta sans', path.read_text(encoding='utf8').lower(),str(path))

    def test_shared_navigation_paths_if_built(self):
        site=ROOT/'_site'
        if not site.is_dir():self.skipTest('Build package before validation')
        for page in site.rglob('*.html'):
            html=page.read_text(encoding='utf8')
            head=re.search(r'<head\b.*?</head\s*>',html,re.I|re.S)
            self.assertIsNotNone(head,str(page))
            manifest=re.findall(r'<link\b[^>]*rel="manifest"[^>]*href="([^"]+)"',head.group())
            self.assertEqual(len(manifest),1,str(page))
            self.assertEqual((page.parent/manifest[0]).resolve(),(site/'manifest.json').resolve(),str(page))
            import hashlib
            nav=re.findall(r'<script\b[^>]*src="([^"]*nav\.js)\?v=([0-9a-f]{12})"',html)
            self.assertEqual(len(nav),1,str(page))
            self.assertEqual((page.parent/nav[0][0]).resolve(),(site/'nav.js').resolve(),str(page))
            self.assertEqual(nav[0][1],hashlib.sha256((site/'nav.js').read_bytes()).hexdigest()[:12],str(page))
            self.assertNotIn('plus jakarta sans',html.lower(),str(page))

    def test_favicon_source(self):
        from xml.etree import ElementTree
        svg = ElementTree.parse(ROOT/'favicon.svg').getroot()
        self.assertEqual(svg.attrib['viewBox'], '0 0 64 64')
        self.assertEqual(svg.find('{http://www.w3.org/2000/svg}rect').attrib['fill'], '#c2410c')
        self.assertEqual((ROOT/'index.html').read_text(encoding='utf8').count('href="./favicon.svg"'), 1)

    def test_manifest_brand_icon_dimensions(self):
        import json
        import struct
        manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))
        self.assertEqual([(i['src'],i['sizes'],i['type']) for i in manifest['icons']], [
            ('ikon-192.png','192x192','image/png'),
            ('ikon-512.png','512x512','image/png'),
        ])
        for n in (192,512):
            png=(ROOT/f'ikon-{n}.png').read_bytes()
            self.assertEqual(png[:8],bytes.fromhex('89504e470d0a1a0a'))
            self.assertEqual(struct.unpack('>II',png[16:24]),(n,n))
        self.assertIn('href="ikon-192.png"',(ROOT/'index.html').read_text(encoding='utf8'))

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

    def test_footer_unicode_body_and_footer(self):
        from html.parser import HTMLParser
        from tempfile import TemporaryDirectory
        from site_derle import _proje_alt_bilgisi

        class Placement(HTMLParser):
            def __init__(self):
                super().__init__()
                self.body=False
                self.footer=False
                self.placements=[]
            def handle_starttag(self, tag, attrs):
                if tag=="body": self.body=True
                if tag=="footer": self.footer=True
                if "data-atlas-footer-links" in dict(attrs):
                    self.placements.append((self.body,self.footer))
            def handle_endtag(self, tag):
                if tag=="footer": self.footer=False
                if tag=="body": self.body=False

        with TemporaryDirectory() as temp:
            root=Path(temp)
            for name, footer in (("plain.html",""),("existing.html","<FOOTER>İl</FOOTER>")):
                (root/name).write_text(f'<html><head><title>İl</title></head><BODY>İl ve İlçe{footer}</BODY></html>',encoding='utf8')
            _proje_alt_bilgisi(root)
            for page in root.glob("*.html"):
                html=page.read_text(encoding='utf8')
                parser=Placement();parser.feed(html)
                self.assertEqual(parser.placements,[(True,True)],page.name)
                self.assertTrue(html.endswith('</BODY></html>'),page.name)
            once={page:page.read_text(encoding='utf8') for page in root.glob('*.html')}
            _proje_alt_bilgisi(root)
            self.assertEqual(once,{page:page.read_text(encoding='utf8') for page in root.glob('*.html')})

    def test_footer_body_if_built(self):
        site=ROOT/'_site'
        if not site.is_dir():self.skipTest('Run site_derle.py --cikti _site for generated Pages package')
        for page in site.rglob('*.html'):
            html=page.read_text(encoding='utf8')
            i=html.find('data-atlas-footer-links')
            if i<0:continue
            body_start=re.search(r'<body\b',html,re.I)
            body_end=list(re.finditer(r'</body\s*>',html,re.I))
            footer_end=list(re.finditer(r'</footer\s*>',html,re.I))
            self.assertTrue(body_start and body_end and footer_end,str(page))
            self.assertTrue(body_start.start()<i<footer_end[-1].start()<body_end[-1].start(),str(page))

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
