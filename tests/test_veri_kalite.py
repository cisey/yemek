import copy
import json
import runpy
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace
from pathlib import Path

from veri_kalite import puan_sayi, kayit_puani, puanli_kayit, inspect_files, baseline_key
from ortak import il_rehber_coz, illeri_oku, temiz_satirlari_yukle
from rehber_uret import rehber_html_uret, populer_html_uret, populer_ilce_uygun_mu
from site_derle import arama_parcalarini_dogrula, _betik_calistir

ROOT = Path(__file__).resolve().parents[1]
CAT = "Kafe & Kahve"
O = {"Yemek": [CAT]}


def make_row(key, p="4,5", c="Merkez", u=0):
    return dict(id=key, n="SYNTH-"+key, p=p, u=u, s=7.409 if p == "7,5" else 4.4, y=375, t="Kafe", c=c, m="Bilinmiyor", A="Yemek", S=CAT, l="https://example.invalid/"+key, e=39.1, b=35.1)


def make_doc(province, rows, guides, extra=()):
    return dict(schema_version=2, il=province, slug=province, O=O, I=rows, ek=list(extra), rehberler={name: dict(tur="ilce", ilce=district, ids=ids, O=O) for name, district, ids in guides})


class RatingTests(unittest.TestCase):
    def test_rating_boundaries(self):
        for raw, val in [(0,0), ('0,0',0), (1,1), ('4,3',4.3), ('5',5), (5.0,5)]:
            self.assertEqual(puan_sayi(raw),val)
        for raw in [None,'',False,True,-1,5.0001,'5,1','7,5',float('inf'),float('-inf'),float('nan'),'NaN','Inf','4.7junk',[],{},'1,2.3']:
            self.assertIsNone(puan_sayi(raw),repr(raw))
        self.assertIsNone(kayit_puani({'p':'0','u':1}))
        self.assertEqual(kayit_puani({'p':'0','u':0}),0)

    def test_mask_copy_preserves_raw_and_real_zero(self):
        raw=make_row('bad','7,5'); before=copy.deepcopy(raw)
        out=puanli_kayit(raw)
        self.assertEqual(raw,before)
        self.assertEqual(out['p'],'');self.assertEqual(out['u'],1);self.assertNotIn('s',out)
        self.assertEqual(out['puan_durumu'],'gecersiz')
        self.assertEqual(puanli_kayit(out),out)
        unknown=puanli_kayit(make_row('unknown','0',u=1))
        self.assertEqual(unknown['puan_durumu'],'bilinmiyor');self.assertEqual(unknown['p'],'')
        zero=puanli_kayit(make_row('zero',0))
        self.assertEqual(zero['p'],'0.0');self.assertEqual(zero['u'],0)

    def test_source_readers_and_guide(self):
        rows=[make_row('bad','7,5'),make_row('zero','0'),make_row('missing',None),make_row('valid','5')]
        doc=make_doc('X',rows,[('District.html','Merkez',[x['id'] for x in rows])]); before=copy.deepcopy(doc)
        _,v=il_rehber_coz(doc,'District.html');self.assertEqual(doc,before)
        self.assertEqual([r['u'] for r in v['I']],[1,0,1,0])
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'X.json'; path.write_text(json.dumps(doc),encoding='utf-8')
            original=path.read_bytes(); loaded=next(illeri_oku(d))[2]['I']
            self.assertEqual(path.read_bytes(),original);self.assertEqual(loaded[0]['p'],'')
        html=rehber_html_uret({'O':O,'I':rows},'Synthetic',seo_dosya_adi='District.html')
        data=json.JSONDecoder().raw_decode(html.split('const V=',1)[1])[0]
        self.assertEqual(len(data['I']),4)
        self.assertEqual(data['I'][0]['p'],'');self.assertNotIn('s',data['I'][0]);self.assertEqual(data['I'][1]['p'],'0')
        self.assertNotIn('7,5',html)
        self.assertNotIn('SYNTH-bad',html.split('const V=',1)[0])

    def test_general_rating_pool_and_actual_dna_median_include_real_zero(self):
        rows=[make_row("zero-"+str(i),"0") for i in range(10)]+[make_row("five-"+str(i),"5") for i in range(10)]
        rows += [make_row("unknown","0",u=1),make_row("bad","7,5")]
        data=[("X","Synthetic Province",{"O":O,"I":rows})]
        with mock.patch("ortak.illeri_oku",return_value=iter(data)):
            pool,_,_,_=temiz_satirlari_yukle()
        self.assertEqual(len(pool),20);self.assertEqual(sum(r["p"]==0 for r in pool),10)
        # Run the actual DNA generator with synthetic rows and no output writes.
        with mock.patch("ortak.illeri_oku",return_value=iter(data)), mock.patch("ortak.guvenli_yaz") as write, mock.patch("ortak.gtag_oku",return_value=""), mock.patch("builtins.print"):
            result=runpy.run_path(str(ROOT/"dna_uret.py"))
        self.assertEqual(result["trp"],2.5)
        self.assertEqual(result["iller"][0]["p"],2.5)
        self.assertEqual(result["iller"][0]["n"],20)
        write.assert_called_once()

    def test_popular_invalid_not_ranked(self):
        rows=[make_row(str(i),'4,5') for i in range(8)] + [make_row('bad','7,5'),make_row('nonfinite','NaN'),make_row('zero','0')]
        html=populer_html_uret({'O':O,'I':rows},'District.html',ad='Synthetic')
        self.assertIsNotNone(html)
        self.assertNotIn('SYNTH-bad',html);self.assertNotIn('SYNTH-nonfinite',html)
        self.assertNotIn('7,5',html)
        invalid=[make_row(str(i),'7,5') for i in range(15)]
        self.assertFalse(populer_ilce_uygun_mu({'I':invalid},'District.html'))


class DistrictTests(unittest.TestCase):
    def test_report_deterministic_and_same_count_change_detected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); a=root/'A.json'; b=root/'B.json'
            base=make_doc('A',[make_row('one',c='X'),make_row('two',c='Y'),make_row('bad','7,5',c='Y')],[('X.html','X',['one','two']),('Y.html','Y',['two','bad','missing'])])
            other=make_doc('B',[make_row('one',c='X')],[('X2.html','X',['one'])])
            a.write_text(json.dumps(base),encoding='utf-8'); b.write_text(json.dumps(other),encoding='utf-8')
            before=(a.read_bytes(),b.read_bytes())
            summary,issues,hashes=inspect_files(root);self.assertEqual((a.read_bytes(),b.read_bytes()),before)
            self.assertEqual(summary['issue_counts'],{'district_conflict':1,'invalid_rating':1,'missing_guide_identity':1,'multiple_district_guides':1,'multiple_provinces':1})
            self.assertEqual(inspect_files(root),(summary,issues,hashes))
            self.assertEqual(len(hashes),2)
            self.assertFalse(any('n' in x or 'e' in x or 'phone' in x for x in issues))
            base['rehberler']['X.html']['ids']=['one','bad']
            a.write_text(json.dumps(base),encoding='utf-8'); after=inspect_files(root)[0]
            self.assertEqual(summary['issue_counts'],after['issue_counts'])
            self.assertNotEqual(baseline_key(summary),baseline_key(after))

    def test_same_invalid_record_value_or_type_changes_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"A.json"; row=make_row("bad","7,5"); doc=make_doc("A",[row],[("X.html","Merkez",["bad"])])
            def audit(value):
                row["p"]=value;p.write_text(json.dumps(doc),encoding="utf-8");return inspect_files(d)
            before,issues,_=audit("7,5")
            for value in ["8,0",8.0,"7.5",float("nan"),float("inf")]:
                after,other,_=audit(value)
                self.assertEqual(before["issue_counts"],after["issue_counts"])
                self.assertNotEqual(before["unresolved_sha256"],after["unresolved_sha256"])
                self.assertNotIn("rating_value",other[0]);self.assertEqual(len(other[0]["rating_value_sha256"]),64)
                self.assertEqual(after,audit(value)[0])
            self.assertEqual(issues[0]["kind"],"invalid_rating")

    def test_duplicate_pool_and_guide_are_reported_not_merged(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'A.json';doc=make_doc('A',[make_row('a',c='X')],[('X.html','X',['a','a'])],[make_row('a',c='Y')]);p.write_text(json.dumps(doc),encoding='utf-8');before=p.read_bytes()
            summary,_,_=inspect_files(d)
            self.assertEqual(summary['issue_counts'],{'duplicate_guide_membership':1,'duplicate_pool_identity':1})
            self.assertEqual(p.read_bytes(),before)


class PackageTests(unittest.TestCase):
    def test_offline_generator_does_not_print_record_diagnostics(self):
        with mock.patch.dict("os.environ", {"YEMEK_OFFLINE_BUILD":"1"}), mock.patch("site_derle.subprocess.run") as run:
            run.return_value=SimpleNamespace(returncode=0,stdout="SYNTHETIC-PRIVATE-ROW",stderr="")
            self.assertEqual(_betik_calistir("fixture.py")[2],"tamam")
            run.return_value=SimpleNamespace(returncode=1,stdout="SYNTHETIC-PRIVATE-ROW",stderr="SYNTHETIC-PRIVATE-ERROR")
            with self.assertRaises(RuntimeError) as result: _betik_calistir("fixture.py")
            self.assertNotIn("SYNTHETIC-PRIVATE",str(result.exception))

    def test_search_shards_exact_and_rating_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'arama_veri').mkdir(); row=['Synthetic',50,1,0,0,0,'',1,1]; zero=row.copy();zero[1]=0
            index={'il':['X'],'y':[row,zero]}
            def write(path,val):path.write_text(json.dumps(val),encoding='utf-8')
            write(p/'ara_veri.json',index);write(p/'arama_veri/0.json',[row,zero]);self.assertEqual(arama_parcalarini_dogrula(p),1)
            write(p/'arama_veri/0.json',[row]);self.assertRaises(RuntimeError,arama_parcalarini_dogrula,p)
            write(p/'arama_veri/0.json',[row,zero]);row[1]=75;write(p/'ara_veri.json',index);self.assertRaises(RuntimeError,arama_parcalarini_dogrula,p)

    def test_all_generated_guides_if_built(self):
        site=ROOT/'_site'
        if not site.is_dir():self.skipTest('generated package absent')
        count=0
        for path in sorted((site/'rehberler').glob('*.html')):
            html=path.read_text(encoding='utf-8'); data=json.JSONDecoder().raw_decode(html.split('const V=',1)[1])[0]
            for row in data['I']:
                if row.get('u'):
                    self.assertEqual(row['p'],'',path.name);self.assertNotIn('s',row,path.name)
                else:self.assertIsNotNone(kayit_puani(row),path.name)
            count+=1
        self.assertGreaterEqual(count,680)
        self.assertGreater(arama_parcalarini_dogrula(site),0)


if __name__=='__main__':
    unittest.main()
