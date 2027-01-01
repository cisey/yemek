"""Offline Chromium acceptance against the actual generated publication package."""
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import threading
import unittest
from urllib.parse import urlsplit, parse_qs
from xml.etree import ElementTree
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"

class SilentHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

class BrowserAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SITE.is_dir():
            raise RuntimeError("Build _site before browser acceptance")
        cls.http = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SilentHandler, directory=str(SITE)))
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.http.server_port}/"
        cls.pw = sync_playwright().start()
        kw = {"headless": True, "args": ["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost, EXCLUDE 127.0.0.1"]}
        if os.environ.get("YEMEK_CHROMIUM"):
            kw["executable_path"] = os.environ["YEMEK_CHROMIUM"]
        cls.browser = cls.pw.chromium.launch(**kw)
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.http.shutdown()
        cls.http.server_close()
    def setUp(self):
        self.ctx = self.browser.new_context(service_workers="block", viewport={"width":390,"height":844})
        self.page = self.ctx.new_page()
        self.errors = []
        self.page.on("pageerror", lambda exc:self.errors.append(str(exc)))
        self.page.on("dialog",lambda d:d.accept())
        self.fail_saricam = False
        self.saricam_attempts = 0
        def route(r):
            u=r.request.url
            if not u.startswith(self.base):
                r.abort()
            elif self.fail_saricam and urlsplit(u).path.endswith("/rehberler/Saricam.html"):
                self.saricam_attempts += 1
                if self.saricam_attempts==1:
                    r.fulfill(status=503,body="synthetic failure")
                else:
                    r.continue_()
            else:r.continue_()
        self.ctx.route("**/*", route)
        self.page.add_init_script("""window.gpsCalls=0;window.gpsPending=[];
            Object.defineProperty(navigator,'geolocation',{value:{getCurrentPosition(a,b,o){window.gpsCalls++;window.gpsPending.push([a,b,o]);}}});
            try{if(!localStorage.getItem('gezi_durum'))localStorage.setItem('gezi_durum',JSON.stringify({synthetic_fixture:'fav'}))}catch(e){}
        """)
    def tearDown(self):
        self.ctx.close()
    def go(self, path):
        self.page.goto(self.base+path, wait_until="domcontentloaded")
    def test_other_atlases_drawer(self):
        expected = [
            "https://cisey.github.io/turkiye-atlasi/",
            "https://cisey.github.io/gezi/",
            "https://cisey.github.io/akaryakit-sarj/",
            "https://cisey.github.io/konaklama/",
        ]
        for width, theme, path, button, drawer in (
            (390, "light", "index.html", "#menuBtn", "#mcek"),
            (1366, "dark", "index.html", "#menuBtn", "#mcek"),
            (390, "dark", "rehberler/Sapanca.html", "button.lr-nav-btn", "#lrCek"),
            (1366, "light", "rehberler/Sapanca.html", "button.lr-nav-btn", "#lrCek"),
        ):
            with self.subTest(width=width, theme=theme, path=path):
                self.page.set_viewport_size({"width": width, "height": 844})
                self.go(path)
                self.page.evaluate("(t)=>{localStorage.setItem('tema', t);document.documentElement.dataset.tema=t}", theme)
                icon = self.page.locator('head link[rel="icon"]')
                self.assertEqual(icon.count(), 1)
                self.assertEqual(icon.evaluate("(e)=>e.href"), self.base + "favicon.svg")
                self.page.locator(button).first.click()
                self.assertTrue(self.page.locator("body").evaluate("(e)=>e.classList.contains('macik')||e.classList.contains('lr-macik')"))
                group = self.page.locator(drawer + " .lr-other-atlases")
                self.assertTrue(group.is_visible())
                self.assertEqual(self.page.locator(drawer + " a").count(), 5)
                self.assertEqual(group.locator("a").evaluate_all("(as)=>as.map(a=>a.href)"), expected)
                self.assertEqual(self.page.locator(drawer + " h3 + section.lr-other-atlases").count(), 1)
                colors = group.locator("a").evaluate_all("(as)=>as.map(a=>getComputedStyle(a).borderInlineStartColor)")
                self.assertEqual(colors, ["rgb(3, 105, 161)", "rgb(22, 163, 74)", "rgb(37, 99, 235)", "rgb(180, 83, 9)"])
                self.page.keyboard.press("Escape")
                self.assertFalse(self.page.locator("body").evaluate("(e)=>e.classList.contains('macik')||e.classList.contains('lr-macik')"))

    def test_root_compact_header_footer_and_columns(self):
        for width in (320, 390, 768, 1366):
            for theme in ("light", "dark"):
                with self.subTest(width=width, theme=theme):
                    self.page.set_viewport_size({"width":width,"height":844})
                    self.go("index.html")
                    self.page.evaluate("(t)=>{localStorage.setItem('tema',t);localStorage.removeItem('lezzet-atlasi-layout-v1')}",theme)
                    self.go("index.html")
                    self.page.wait_for_function("document.querySelector('#rehberListesi').children.length>2")
                    head=self.page.locator("header.atlas-home-header")
                    self.assertEqual(head.count(),1)
                    self.assertEqual(head.locator("h1").inner_text(),"Lezzet Atlası")
                    self.assertEqual(head.evaluate("(e)=>[getComputedStyle(e).borderRadius,getComputedStyle(e).borderTopWidth,e.offsetHeight]"),["12px","1px",54])
                    self.assertEqual(head.locator("img").count(),0)
                    self.assertEqual(head.locator(":scope > *").count(),3)
                    self.assertEqual(head.locator("#temaBtn").inner_text().strip(),"")
                    sizes=head.locator("button").evaluate_all("(es)=>es.map(e=>[e.offsetWidth,e.offsetHeight])")
                    self.assertTrue(all(min(s)>=44 for s in sizes),sizes)
                    self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth-innerWidth"),0)
                    layout=self.page.locator("#rehberListesi").evaluate("(e)=>[getComputedStyle(e).display,getComputedStyle(e).gridTemplateColumns]")
                    self.assertEqual(layout[0], "grid" if width==1366 else "block")
                    if width==1366:
                        self.assertEqual(len(layout[1].split()),2)
                    self.assertEqual(self.page.locator("footer.source-footer #ekleBtn").count(),0)
                    self.assertEqual(self.page.locator("#mcek #ekleBtn").count(),1)
                    self.assertEqual(self.page.locator("footer.source-footer .layout-switch button").evaluate_all("(es)=>es.map(e=>getComputedStyle(e).borderRadius)"),["10px","10px"])
                    result=self.page.locator("footer.source-footer").evaluate("""e=>{const f=getComputedStyle(e),p=getComputedStyle(e.querySelector('p')),a=getComputedStyle(e.querySelector('a'));return [f.fontFamily,f.fontSize,f.lineHeight,f.textAlign,f.padding,f.margin,p.textAlign,p.margin,p.fontSize,a.fontSize]}""")
                    self.assertEqual(result,['system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif','11.84px','18.944px','center','14px 0px 4px','22px 0px 4px','center','3px 0px','11.84px','11.84px'])
                    for href in ("https://project-osrm.org/","https://www.openstreetmap.org/copyright","gizlilik.html","https://github.com/cisey/yemek","https://cisey.github.io/","https://github.com/cisey/local-radar"):
                        self.assertEqual(self.page.locator(f'footer.source-footer a[href="{href}"]').count(),1,href)
                    self.assertNotIn("veriler değişebilir",self.page.locator("footer.source-footer").inner_text())
                    self.assertEqual(self.page.locator('.container a[href$="puanlama.html"]').count(),0)
                    self.assertEqual(self.page.locator("#mcek .lr-score-link").evaluate("(e)=>e.href"),self.base+"puanlama.html")
                    if width>=390:
                        self.assertLessEqual(self.page.locator("footer.source-footer").evaluate("(e)=>e.offsetHeight"),185)
        self.go("kesfet.html")
        self.assertEqual(self.page.locator('a[href="mahalle.html"]').count(),1)

    def test_root_theme_install_and_search(self):
        self.go("index.html")
        self.page.evaluate("localStorage.setItem('tema','light')")
        self.go("index.html")
        self.assertTrue(self.page.locator(".home-theme-moon").is_visible())
        self.page.locator("#temaBtn").click()
        self.assertTrue(self.page.locator(".home-theme-sun").is_visible())
        self.go("index.html")
        self.assertEqual(self.page.locator("html").get_attribute("data-tema"),"dark")
        self.page.locator("#menuBtn").click()
        self.page.locator("#ekleBtn").click()
        self.assertTrue(self.page.locator("#toastKutu").is_visible())
        self.page.evaluate("""()=>{window.installPromptCalls=0;let e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>window.installPromptCalls++;e.userChoice=Promise.resolve({outcome:'dismissed'});window.dispatchEvent(e)}""")
        self.page.locator("#menuBtn").click()
        self.page.locator("#ekleBtn").click()
        self.assertEqual(self.page.evaluate("window.installPromptCalls"),1)
        self.page.evaluate("window.dispatchEvent(new Event('appinstalled'))")
        self.assertFalse(self.page.locator("#ekleBtn").is_visible())
        self.page.locator("#searchInput").fill("Sapanca")
        guide=self.page.locator('#rehberListesi a[href*="Sapanca.html"]').first
        self.assertTrue(guide.is_visible())
        guide.click()
        self.assertIn("Sapanca.html",self.page.url)
        self.assertEqual(self.page.locator("html").get_attribute("data-tema"),"dark")
        self.assertEqual(self.page.locator("footer.source-footer [data-atlas-footer-links]").count(),1)
        self.assertFalse(self.errors,self.errors)

    def test_brand_png_icons_match_favicon(self):
        self.go("index.html")
        comparisons=self.page.evaluate("""async()=>{
            let manifest=await (await fetch('manifest.json')).json();
            async function load(src){let image=new Image();image.src=src;await image.decode();return image;}
            let svg=await load('favicon.svg');
            let results=[];
            for(let entry of manifest.icons){
                let n=parseInt(entry.sizes,10),png=await load(entry.src);
                let canvas=document.createElement('canvas');canvas.width=canvas.height=n;
                let ctx=canvas.getContext('2d', {willReadFrequently:true});
                function pixels(img){ctx.clearRect(0,0,n,n);ctx.drawImage(img,0,0,n,n);return ctx.getImageData(0,0,n,n).data;}
                let a=pixels(svg),b=pixels(png),different=0,delta=0;
                for(let i=0;i<a.length;i+=4){
                    let d=[0,1,2,3].map(x=>Math.abs(a[i+x]-b[i+x]));
                    delta+=d.reduce((x,y)=>x+y,0);
                    if(Math.max(...d)>8)different++;
                }
                results.push({size:n,width:png.naturalWidth,height:png.naturalHeight,ratio:different/(n*n),mean:delta/a.length});
            }
            return results;
        }""")
        self.assertEqual([r["size"] for r in comparisons],[192,512])
        for r in comparisons:
            self.assertEqual((r["width"],r["height"]),(r["size"],r["size"]))
            # Small platform-dependent antialiasing differences are permitted.
            self.assertLess(r["ratio"],.025,r)
            self.assertLess(r["mean"],3,r)

    def test_shared_subpage_brand_and_install(self):
        self.go("index.html")
        self.assertEqual(self.page.locator('a[href="ulusal.html"]').count(),0)
        self.go("kesfet.html")
        self.assertEqual(self.page.locator('a[href="ulusal.html"]').count(),1)
        self.assertEqual(self.page.locator('a[href="mahalle.html"]').count(),1)
        for path in ('kesfet.html','il.html?il=Sakarya','ulusal.html','populer/Sakarya.html','rehberler/Sapanca.html','ara.html','yakinimda.html','mahalle.html','harita.html','mekanlar.html','gizlilik.html','404.html','yol.html','kumeler.html','gizli.html','ustalar.html','imza.html','dna.html','enler.html','ilce.html','bolge.html','puanlama.html'):
            for width,theme in ((w,t) for w in (320,390,768,1366) for t in ("light","dark")):
                with self.subTest(path=path,width=width,theme=theme):
                    self.page.set_viewport_size({"width":width,"height":844})
                    self.go(path)
                    self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                    bar=self.page.locator(".lr-brand-header")
                    self.assertEqual(bar.count(),1)
                    self.assertEqual(bar.locator(":scope > *").count(),3)
                    self.assertEqual(bar.locator("strong").inner_text(),"Lezzet Atlası")
                    self.assertEqual(bar.locator("img").count(),0)
                    outline=bar.evaluate("""e=>{const s=getComputedStyle(e);return [s.borderRadius,s.borderTopWidth,s.borderRightWidth,s.borderBottomWidth,s.borderLeftWidth,s.borderTopStyle,e.offsetHeight]}""")
                    self.assertEqual(outline,["12px","1px","1px","1px","1px","solid",54])
                    self.assertEqual(bar.locator(".atlas-brand-home").evaluate("(e)=>[e.offsetHeight,getComputedStyle(e).padding,getComputedStyle(e).borderTopWidth]"),[44,"0px","0px"])
                    geom=bar.evaluate("""e=>{const r=e.getBoundingClientRect(),b=e.querySelector('button').getBoundingClientRect(),t=e.querySelector('strong').getBoundingClientRect();return [r.x,r.width,innerWidth-r.right,b.x-r.x,t.x-r.x]}""")
                    self.assertGreaterEqual(geom[0],11.9,geom)
                    self.assertGreaterEqual(geom[2],11.9,geom)
                    self.assertAlmostEqual(geom[3],5,delta=1)
                    self.assertAlmostEqual(geom[4],55,delta=1)
                    expected=min(width-64,1336) if width>=860 else min(width-32,548)
                    self.assertAlmostEqual(geom[1],expected,delta=1)
                    self.assertAlmostEqual(geom[0],(width-expected)/2,delta=1)
                    if path.startswith(("il.html","rehberler/")):
                        self.assertFalse(self.page.locator(".lr-page-links").is_visible())
                        self.assertEqual(self.page.locator(".lr-page-links a").count(),0)
                    else:
                        nav_geom=self.page.locator(".lr-page-links").evaluate("""e=>{const r=e.getBoundingClientRect(),links=[...e.querySelectorAll('a')].filter(a=>a.getClientRects().length).map(a=>{const v=a.getBoundingClientRect();return [v.x,v.right]});return [r.x,r.width,r.right,links]}""")
                        self.assertAlmostEqual(nav_geom[0],geom[0],delta=1)
                        self.assertAlmostEqual(nav_geom[1],geom[1],delta=1)
                        self.assertTrue(nav_geom[3],nav_geom)
                        self.assertTrue(all(x>=nav_geom[0]-1 and right<=nav_geom[2]+1 for x,right in nav_geom[3]),nav_geom)
                    footer_geom=self.page.locator("footer.source-footer").evaluate("""e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return [r.x,r.width,s.textAlign,s.fontSize,s.lineHeight]}""")
                    self.assertAlmostEqual(footer_geom[0],(width-expected)/2,delta=1)
                    self.assertAlmostEqual(footer_geom[1],expected,delta=1)
                    self.assertEqual(footer_geom[2:],["center","11.84px","18.944px"])
                    style=bar.locator("strong").evaluate("(e)=>[getComputedStyle(e).fontFamily,getComputedStyle(e).fontSize,getComputedStyle(e).fontWeight]")
                    self.assertEqual(style,['system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif','17px','700'])
                    self.assertEqual(self.page.locator("#lrCek").evaluate("(e)=>getComputedStyle(e).fontFamily"),style[0])
                    self.assertEqual(self.page.locator("body").evaluate("(e)=>getComputedStyle(e).fontFamily"),style[0])
                    self.assertEqual(self.page.locator("head link[rel=manifest]").evaluate("(e)=>e.href"),self.base+"manifest.json")
                    self.assertTrue(self.page.locator("h1").first.is_visible())
                    self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth-innerWidth"),0)
                    bar.locator(".lr-theme-control").click()
                    self.assertEqual(self.page.locator("html").get_attribute("data-tema"),"dark" if theme=="light" else "light")
                    bar.locator(".lr-menu-control").click()
                    self.assertEqual(self.page.locator("#lrCek .lr-other-atlases a").count(),4)
                    score=self.page.locator("#lrCek .lr-score-link")
                    self.assertEqual(score.count(),1)
                    self.assertEqual(score.evaluate("(e)=>e.href"),self.base+"puanlama.html")
                    self.assertEqual(score.evaluate("(e)=>e.nextElementSibling.id"),"ekleBtn")
                    self.assertTrue(self.page.locator("#lrCek #ekleBtn").is_visible())
                    self.assertEqual(self.page.locator("footer #ekleBtn").count(),0)
                    if path!="404.html":
                        self.assertEqual(self.page.locator("footer.source-footer .layout-switch button").count(),2)
                        self.assertEqual(self.page.locator("footer.source-footer .layout-switch button[aria-pressed=true]").inner_text(),"Masaüstü" if width>=860 else "Mobil")
                    self.page.keyboard.press("Escape")
        self.go("kesfet.html")
        self.page.locator(".lr-menu-control").click()
        self.page.evaluate("""()=>{window.installPromptCalls=0;let e=new Event('beforeinstallprompt',{cancelable:true});e.prompt=()=>window.installPromptCalls++;e.userChoice=Promise.resolve({outcome:'dismissed'});window.dispatchEvent(e)}""")
        self.page.locator("#lrCek #ekleBtn").click()
        self.assertEqual(self.page.evaluate("window.installPromptCalls"),1)

    def test_cards_layout_preference(self):
        self.page.set_viewport_size({"width":1366,"height":844})
        self.go("mekanlar.html")
        self.page.wait_for_function("document.querySelector('#cards').children.length>0")
        footer=self.page.locator("footer.source-footer .layout-switch")
        self.assertEqual(footer.locator("button").count(),2)
        def columns():
            return len(self.page.locator("#cards").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split())
        self.assertEqual(columns(),3)
        footer.locator('[data-choice="mobile"]').click()
        self.assertEqual(columns(),1)
        self.assertEqual(self.page.locator("html").get_attribute("data-lr-layout"),"mobile")
        self.assertEqual(self.page.evaluate("localStorage.getItem('lezzet-atlasi-layout-v1')"),"mobile")
        self.go("index.html")
        self.assertEqual(self.page.locator("html").get_attribute("data-layout"),"mobile")
        self.go("mekanlar.html")
        self.assertEqual(columns(),1)
        footer.locator('[data-choice="desktop"]').click()
        self.assertEqual(columns(),3)
        self.assertEqual(self.page.locator("html").get_attribute("data-lr-layout"),"desktop")
        self.go("rehberler/Sapanca.html")
        self.assertEqual(self.page.locator("html").get_attribute("data-lr-layout"),"desktop")
        self.assertEqual(self.page.locator("footer.source-footer .layout-switch button[aria-pressed=true]").inner_text(),"Masaüstü")
        self.page.locator("footer.source-footer .layout-switch [data-choice=mobile]").click()
        self.assertEqual(self.page.locator("html").get_attribute("data-lr-layout"),"mobile")
        self.assertEqual(len(self.page.locator("#list>div").first.evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split()),1)

    def test_cards_layout_on_mobile_emulation(self):
        context=self.browser.new_context(viewport={"width":390,"height":844},screen={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1,service_workers="block")
        try:
            context.route("**/*",lambda route:route.continue_() if route.request.url.startswith(self.base) else route.abort())
            page=context.new_page()
            page.goto(self.base+"mekanlar.html",wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('#cards').children.length>0")
            layout=page.locator("footer.source-footer .layout-switch")
            self.assertEqual(len(page.locator("#cards").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split()),1)
            layout.locator('[data-choice=desktop]').click()
            page.wait_for_function("innerWidth>=1000")
            self.assertEqual(len(page.locator("#cards").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split()),3)
            layout.locator('[data-choice=mobile]').click()
            page.wait_for_function("innerWidth<600")
            self.assertEqual(len(page.locator("#cards").evaluate("(e)=>getComputedStyle(e).gridTemplateColumns").split()),1)
        finally:
            context.close()

    def test_scoring_moved_to_drawer(self):
        for width in (390,1366):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":844})
                for path,button,drawer in (("index.html","#menuBtn","#mcek"),("rehberler/Sapanca.html",".lr-menu-control","#lrCek"),("mekanlar.html",".lr-menu-control","#lrCek")):
                    with self.subTest(width=width,theme=theme,path=path):
                        self.go(path)
                        self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                        if path=="index.html":
                            self.assertEqual(self.page.locator('.container a[href$="puanlama.html"]').count(),0)
                        self.page.locator(button).click()
                        link=self.page.locator(drawer+" .lr-score-link")
                        self.assertEqual(link.count(),1)
                        self.assertEqual(link.inner_text(),"Puanlama")
                        self.assertEqual(link.evaluate("(e)=>e.href"),self.base+"puanlama.html")
                        self.assertEqual(link.evaluate("(e)=>[e.previousElementSibling.className,e.nextElementSibling.id,e.offsetHeight,getComputedStyle(e).borderRadius]"),["lr-other-atlases","ekleBtn",48,"10px"])
                        link.click()
                        self.page.wait_for_url(self.base+"puanlama.html")
                        self.page.locator(".atlas-home-header .atlas-brand-home").click()
                        self.page.wait_for_url(self.base)

    def test_brand_title_links_to_canonical_home(self):
        paths=("index.html","kesfet.html","il.html?il=Sakarya","ulusal.html","populer/Sakarya.html","rehberler/Sapanca.html","ara.html","yakinimda.html","mahalle.html","harita.html","mekanlar.html","gizlilik.html","404.html","yol.html","kumeler.html","gizli.html","ustalar.html","imza.html","dna.html","enler.html","ilce.html","bolge.html","puanlama.html")
        for width in (390,1366):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":844})
                for path in paths:
                    with self.subTest(width=width,theme=theme,path=path):
                        self.go(path)
                        self.page.evaluate("(t)=>{localStorage.setItem('tema',t);localStorage.setItem('lezzet-atlasi-layout-v1','mobile')}",theme)
                        title=self.page.locator(".atlas-home-header .atlas-brand-home")
                        self.assertEqual(title.count(),1)
                        self.assertEqual(title.inner_text(),"Lezzet Atlası")
                        self.assertEqual(title.evaluate("(e)=>e.href"),self.base)
                        style=title.evaluate("(e)=>{let s=getComputedStyle(e);return [s.fontSize,s.fontWeight,s.textDecorationLine,e.offsetHeight]}")
                        self.assertEqual(style[:3],["17px","700","none"])
                        self.assertGreaterEqual(style[3],44)
                        sentinel=f"fav-preserved-{width}-{theme}-{path}"
                        self.page.evaluate("(v)=>localStorage.setItem('gezi_durum',JSON.stringify({synthetic_fixture:v}))",sentinel)
                        title.focus()
                        self.assertTrue(title.evaluate("(e)=>e===document.activeElement"))
                        title.press("Enter")
                        self.page.wait_for_url(self.base)
                        self.page.wait_for_selector("header.atlas-home-header h1")
                        self.assertEqual(self.page.locator("html").get_attribute("data-tema"),theme)
                        self.assertEqual(self.page.evaluate("localStorage.getItem('lezzet-atlasi-layout-v1')"),"mobile")
                        self.assertEqual(self.page.evaluate("JSON.parse(localStorage.getItem('gezi_durum')).synthetic_fixture"),sentinel)

    def test_redundant_guide_navigation_removed(self):
        for width in (390,1366):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":844})
                for path in ("il.html?il=Gaziantep","rehberler/Nizip.html","rehberler/Gaziantep-Tum-Ilceler.html","populer/Gaziantep.html"):
                    self.go(path)
                    self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                    row=self.page.locator(".lr-page-links")
                    if path.startswith("populer/"):
                        self.assertEqual(row.locator("a").count(),1)
                        self.assertIn("/rehberler/",row.locator("a").evaluate("(e)=>e.href"))
                    else:
                        self.assertFalse(row.is_visible())
                        self.assertEqual(row.locator("a").count(),0)
                        self.assertEqual(row.evaluate("(e)=>e.offsetHeight"),0)
                    if path.startswith("rehberler/"):
                        self.assertTrue(self.page.locator("#q").is_visible())
                        self.assertTrue(self.page.locator("#fdr").is_visible())
                        self.assertGreater(self.page.locator("#list .row").count(),0)
                    if path.startswith("il.html"):
                        self.assertTrue(self.page.locator("#ilsec").is_visible())
                    self.assertEqual(self.page.locator(".atlas-brand-home").evaluate("(e)=>e.href"),self.base)
        self.go("mekanlar.html")
        self.assertTrue(self.page.locator(".lr-page-links .back-btn").is_visible())
        self.assertTrue(self.page.locator(".lr-page-links a[aria-label='Türkiye geneli arama']").is_visible())
        self.go("yakinimda.html?il=Adana")
        self.assertTrue(self.page.locator("#haritaPill").is_visible())
        self.go("ara.html")
        self.assertTrue(self.page.locator("#q").is_visible())

    def test_cards_secondary_navigation_alignment_and_links(self):
        for width in (390,768,1366,1920):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":900})
                self.go("mekanlar.html")
                self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                measurements=self.page.evaluate("""()=>{let h=document.querySelector('.lr-brand-header').getBoundingClientRect(),n=document.querySelector('.lr-page-links').getBoundingClientRect(),a=document.querySelector('.lr-page-links .back-btn').getBoundingClientRect(),b=document.querySelector('.lr-page-links a[aria-label="Türkiye geneli arama"]').getBoundingClientRect();return [h.x,h.right,n.x,n.right,a.x,b.right]}""")
                self.assertEqual(measurements[0],measurements[2])
                self.assertEqual(measurements[1],measurements[3])
                self.assertEqual(measurements[0],measurements[4])
                self.assertEqual(measurements[1],measurements[5])
        self.page.locator('.lr-page-links .back-btn').click()
        self.assertTrue(self.page.url.endswith('/'))
        self.go("mekanlar.html")
        self.page.locator('.lr-page-links a[aria-label="Türkiye geneli arama"]').click()
        self.assertTrue(self.page.url.endswith('/ara.html'))

    def test_scoring_desktop_header_footer(self):
        for width in (1366,1920):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":900})
                measurements=[]
                for path in ("index.html","puanlama.html"):
                    self.go(path)
                    self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                    measurements.append(self.page.evaluate("""()=>[document.querySelector('.atlas-home-header'),document.querySelector('footer.source-footer')].map(e=>{const r=e.getBoundingClientRect();return [r.x,r.width]})"""))
                    self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth-innerWidth"),0)
                self.assertEqual(measurements[0],measurements[1])

    def test_guide_header_compact(self):
        for width, theme in ((320,"light"),(390,"light"),(390,"dark"),(1366,"light"),(1366,"dark")):
            with self.subTest(width=width,theme=theme):
                self.page.set_viewport_size({"width":width,"height":844})
                self.go("rehberler/Sapanca.html")
                self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                self.assertIn("Lezzet Atlası",self.page.locator('h1').inner_text())
                self.assertNotIn("Local Radar",self.page.locator('h1').inner_text())
                self.assertEqual(self.page.locator('.guide-icon').evaluate("(e)=>e.src"),self.base+"favicon.svg")
                controls=self.page.locator('.lr-brand-header > button').evaluate_all("(es)=>es.map(e=>({w:e.offsetWidth,h:e.offsetHeight}))")
                self.assertEqual(len(controls),2)
                self.assertTrue(all(c["w"]>=44 and c["h"]>=44 for c in controls),controls)
                self.assertEqual(self.page.locator('.lr-brand-header .lr-brand-title').inner_text(),'Lezzet Atlası')
                self.assertFalse(self.page.locator('.lr-page-links').is_visible())
                self.assertEqual(self.page.locator('.lr-page-links > a').count(),0)
                self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth-innerWidth"),0)
                theme_button=self.page.locator('.lr-theme-control')
                theme_button.click()
                other='dark' if theme=='light' else 'light'
                self.assertEqual(self.page.locator('html').get_attribute('data-tema'),other)

    def test_separate_place_record_cards(self):
        for width in (390,1366):
            for theme in ("light","dark"):
                self.page.set_viewport_size({"width":width,"height":844})
                for path in ("rehberler/Sapanca.html","rehberler/Sakarya-Tum-Ilceler.html","yakinimda.html?mod=konum"):
                    with self.subTest(width=width,theme=theme,path=path):
                        self.go(path)
                        self.page.evaluate("(t)=>{localStorage.setItem('tema',t);document.documentElement.dataset.tema=t}",theme)
                        if path.startswith("yakinimda"):
                            self.page.wait_for_function("gpsPending.length>0")
                            self.page.evaluate("gpsPending[0][0]({coords:{latitude:37.0,longitude:35.32}})")
                            self.page.wait_for_function("!yukleniyor&&document.querySelectorAll('.liste-kutu>.row').length>2",timeout=60000)
                            selector=".liste-kutu>.row"
                        else:
                            self.page.wait_for_function("document.querySelectorAll('#list>div>.row').length>2")
                            selector="#list>div>.row"
                        rows=self.page.locator(selector)
                        result=rows.first.evaluate("""e=>{const s=getComputedStyle(e),p=getComputedStyle(e.parentElement);return [s.borderRadius,s.padding,s.gap,s.borderTopWidth,s.borderRightWidth,s.borderBottomWidth,s.borderLeftWidth,p.borderTopWidth,p.gap,p.gridTemplateColumns]}""")
                        self.assertEqual(result[:9],["12px","10px 12px","8px","1px","1px","1px","3px","0px","8px"])
                        self.assertEqual(len(result[9].split()),1 if width==390 else 2)
                        self.assertTrue(rows.first.locator(".pt").inner_text().strip())
                        self.assertTrue(rows.first.locator(".nm").inner_text().strip())
                        self.assertTrue(rows.first.locator(".map-btn").get_attribute("href").startswith("https://"))
                        self.assertEqual(rows.first.locator(".fav").count(),0)
                        self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth-innerWidth"),0)
                        # Adjacent records are physically separated, not only styled.
                        geometry=rows.evaluate_all("""es=>{let a=es[0].getBoundingClientRect(),b=es[1].getBoundingClientRect();return [b.x-a.right,b.y-a.bottom]}""")
                        self.assertAlmostEqual(geometry[1] if width==390 else geometry[0],8,delta=1)
        for path,selector,radius in (("index.html","#rehberListesi .il-a","16px"),("mekanlar.html","#cards .card","16px"),("ulusal.html",".k","12px")):
            self.go(path)
            self.page.locator(selector).first.wait_for()
            self.assertEqual(self.page.locator(selector).first.evaluate("(e)=>getComputedStyle(e).borderRadius"),radius)

    def test_filter_gps_favorites_map_fallback(self):
        self.go("rehberler/Adana-Tum-Ilceler.html")
        p=self.page
        p.wait_for_function("typeof draw==='function' && document.querySelector('#list a.nm-link')")
        p.locator("#tabs button").filter(has_text="Döner & Kebap").first.click()
        p.locator("#q").fill("kebap")
        p.wait_for_timeout(350)
        # Every visible card belongs to the selected category and the count matches.
        self.assertTrue(p.evaluate("""()=>{const expected=I.filter(ok).filter(kategoriUygun);const links=new Set(expected.map(x=>x.l));return expected.length>0&&+yerSayisi.textContent===expected.length&&[...list.querySelectorAll('a.nm-link')].every(e=>links.has(e.getAttribute('href')))}"""))
        p.locator("#q").fill("sentetik-eslesmeyen-123")
        p.wait_for_timeout(350)
        self.assertEqual(p.locator("#yerSayisi").inner_text(),"0")
        self.assertIn("Döner & Kebap",p.locator('#tabs [aria-selected="true"]').inner_text())
        p.locator("#activeFilters button").filter(has_text="Ara: sentetik-eslesmeyen-123").click()
        self.assertEqual(p.locator("#q").input_value(),"")
        self.assertIn("Döner & Kebap",p.locator('#tabs [aria-selected="true"]').inner_text())
        if p.locator("#fdr").count():p.locator("#fdr").evaluate("(e)=>e.open=true")
        p.locator("#sirala").select_option("yakin")
        p.evaluate("draw();draw()")
        self.assertEqual(p.evaluate("gpsCalls"),1)
        p.evaluate("gpsPending[0][1]({code:3})")
        self.assertEqual(p.locator("#sirala").input_value(),"skor")
        self.assertTrue(p.locator("#konumDurum").is_visible())
        p.locator("#sirala").select_option("yakin")
        self.assertEqual(p.evaluate("gpsCalls"),2)
        p.evaluate("gpsPending[1][0]({coords:{latitude:37,longitude:35.32}})")
        self.assertEqual(p.locator("#sirala").input_value(),"yakin")
        p.locator("#tabs button").filter(has_text="Harita").click()
        self.assertTrue(p.locator("#haritaDurum").is_visible())
        self.assertGreater(p.locator("#list a.nm-link").count(),0)
        p.evaluate("()=>{Storage.prototype.removeItem=function(){throw new DOMException('blocked','SecurityError')}}")
        p.evaluate("tumVerileriTemizle()")
        self.assertEqual(p.locator("#q").input_value(),"")
        self.assertEqual(p.evaluate("JSON.parse(localStorage.getItem('gezi_durum')).synthetic_fixture"),"fav")
        self.assertEqual(self.errors,[])
    def test_active_search_filter_chips(self):
        self.go("ara.html?q=kebap&il=Adana")
        p=self.page
        p.locator("#activeFilters button").filter(has_text="Ara: kebap").wait_for()
        p.locator("#activeFilters button").filter(has_text="Ara: kebap").click()
        self.assertEqual(p.locator("#q").input_value(),"")
        self.assertNotEqual(p.locator("#il").input_value(),"")
        p.locator("#activeFilters .atlas-filter-reset").click()
        self.assertEqual(p.locator("#il").input_value(),"")
        self.assertFalse(p.locator("#activeFilters").is_visible())
        self.assertEqual(self.errors,[])
    def test_nearby_retry_and_return(self):
        self.fail_saricam=True
        self.go("yakinimda.html?il=Adana")
        p=self.page
        p.wait_for_function("typeof yukleniyor!=='undefined'&&!yukleniyor&&yuklemeHatasi>0",timeout=60000)
        self.assertTrue(p.locator("#yuklemeUyarisi").is_visible())
        partial=p.evaluate("aktifMekanlar.length")
        p.locator("#yuklemeTekrar").click()
        p.wait_for_function("!yukleniyor&&yuklemeHatasi===0",timeout=60000)
        self.assertGreater(p.evaluate("aktifMekanlar.length"),partial)
        self.assertEqual(self.saricam_attempts,2)
        self.assertFalse(p.locator("#yuklemeUyarisi").is_visible())
        self.assertEqual(p.locator("#haritaPill").get_attribute("href"),"harita.html")
        p.locator("#haritaPill").click()
        p.wait_for_url("**/harita.html")
        self.assertEqual(urlsplit(p.url).query,"")
        self.assertEqual(self.errors,[])
    def test_maps_use_metadata(self):
        for page in ["harita.html","bolge.html"]:
            with self.subTest(page=page):
                self.go(page)
                p=self.page
                p.wait_for_function("typeof ilceDosya!=='undefined'&&Object.keys(ilceDosya).length===601")
                self.assertEqual(p.evaluate("Object.values(ilceDosya).filter(f=>f==='Sarkikaraagac.html').length"),1)
                self.assertTrue(p.evaluate("""()=>{const keys=new Set(yollar.map(y=>y.il+"|"+AtlasIlce.normalize(y.ilce)));return Object.keys(ilceDosya).every(k=>keys.has(k))}"""))
                self.assertTrue(p.evaluate("""()=>{const y=yollar.find(y=>AtlasIlce.normalize(y.ilce)==='sarkikaraagac'&&AtlasIlce.normalize(y.il)==='isparta');if(!y)return false;sec(y.il,y.ilce,y.el);return !!document.querySelector('a[href$="Sarkikaraagac.html"]')}"""))
                self.assertEqual(self.errors,[])
    def test_canonical_and_responsive(self):
        self.go("il.html?il=Hakkari")
        p=self.page
        p.wait_for_function("document.querySelector('#ilsec').value!==''")
        self.assertEqual(parse_qs(urlsplit(p.url).query)["il"][0],"Hakkâri")
        for width in [320,390,1366]:
            p.set_viewport_size({"width":width,"height":844})
            self.go("index.html")
            self.assertTrue(p.evaluate("document.documentElement.scrollWidth <= innerWidth+1"))
        self.assertEqual(self.errors,[])

class PackageAudit(unittest.TestCase):
    def test_identity_canonical_and_source_links(self):
        from gurman_kalite import publication_rows, key
        raw=json.loads((ROOT/"gurman.json").read_text(encoding="utf8"))
        meta=json.loads((SITE/"rehber_kimlik.json").read_text(encoding="utf8"))
        allowed={key(r["il"]) for r in meta}
        groups=publication_rows(raw,allowed)
        rows=[r for group in groups.values() for r in group]
        self.assertEqual(len(rows),178)
        self.assertEqual(sum(len(r)>8 and r[8]=="kaynak" for r in rows),5)
        self.assertEqual(sum(len(r)>8 and r[8]=="inceleme" for r in rows),2)
        self.assertTrue(all(not r[5] and r[6] is None for r in rows if len(r)>8))
        self.assertEqual(len({r[5] for r in rows if r[5]}),sum(bool(r[5]) for r in rows))
        self.assertEqual(len(meta),682)
        self.assertEqual(len(allowed),81)
        self.assertEqual(sum(not r["t"] for r in meta),601)
        urls=[x.text for x in ElementTree.parse(SITE/"sitemap.xml").findall(".//{*}loc")]
        self.assertTrue(all("il.html?il=" not in x for x in urls))
        self.assertEqual(sum(x.endswith("/il.html") for x in urls),1)
        self.assertEqual(len(json.loads((SITE/"populer.json").read_text(encoding="utf8"))),297)
        self.assertEqual(len(list((ROOT/"data/yol_cache").glob("*.json"))),20)
        self.assertIn("81 il · 601 ilçe · 682 rehber · 297 Neler Yenir? sayfası · 20 önbellekli güzergâh", (ROOT/"README.md").read_text(encoding="utf8"))
