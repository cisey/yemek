# -*- coding: utf-8 -*-
"""LocalRadar — Tam Site Derleyici ve Yayın Paketleyici (`site_derle.py`).

`data/iller/*.json` (Şema v2) tek doğruluk kaynağından tüm statik siteyi
bağımlılık sırasına (DAG) göre üretir, SEO/sitemap etiketlerini uygular,
yalnızca yayına girecek dosyaları `_site/` klasöründe toplar ve bütünlük
kontrollerinden geçirir.

Kullanım (LocalRadar kökünden):
  python site_derle.py --cikti _site
"""
import argparse
import hashlib
from collections import defaultdict
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

from ortak import DATA_IL_KLASOR, REPO_KOK
import rehber_uret

# Aşama 2A: Birbirinden bağımsız keşif/veri üreticileri (paralel çalışabilir)
BAGIMSIZ_BETIKLER = [
    "indeks_uret.py",
    "ara_uret.py",
    "ulusal_uret.py",
    "gizli_uret.py",
    "ustalar_uret.py",
    "imza_uret.py",
    "ilce_uret.py",
    "dna_uret.py",
    "kumeler_uret.py",
    "yol_uret.py",
    "mahalle_uret.py",
    "kesfet_uret.py",
]

# Aşama 2B: Aşama 2A çıktılarını okuyan özet sayfaları (sıralı çalışır)
BAGIMLI_BETIKLER = [
    "enler_uret.py",  # ustalar.html okur
    "il_uret.py",     # rehberler/, populer/, gizli, ilce, ulusal, ustalar, imza okur
]

# Kök klasörden `_site/` içine kopyalanacak herkese açık dosyalar
YAYIN_KOK_DOSYALAR = [
    "atlas-family.css",
    "atlas-ilce.js",
    "rehber_kimlik.json",
    "index.html",
    "mekanlar.html",
    "harita.html",
    "bolge.html",
    "yakinimda.html",
    "puanlama.html",
    "gizlilik.html",
    "404.html",
    "kesfet.html",
    "ara.html",
    "ara_veri.json",
    "ulusal.html",
    "gizli.html",
    "ustalar.html",
    "imza.html",
    "ilce.html",
    "dna.html",
    "kumeler.html",
    "yol.html",
    "enler.html",
    "il.html",
    "il.htm",
    "mahalle.html",
    "rehberler.json",
    "ozet.json",
    "populer.json",
    "rehber_indeks.json",
    "sitemap.xml",
    "robots.txt",
    "manifest.json",
    "nav.js",
    "sw.js",
    "favicon.svg",
    "ikon-192.png",
    "ikon-512.png",
]

YAYIN_KLASORLER = [
    "rehberler",
    "populer",
    "mahalle",
    "arama_veri",
]

PAKET_ISARETI = ".localradar-yayin"
PAKET_KIMLIGI = "LocalRadar yayın paketi\n"


def _json_oku(yol):
    with open(yol, encoding="utf-8") as dosya:
        return json.load(dosya)


def _betik_calistir(betik_adi, cwd=REPO_KOK):
    t0 = time.time()
    p = subprocess.run(
        [sys.executable, betik_adi],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    sure = time.time() - t0
    offline = os.environ.get("YEMEK_OFFLINE_BUILD") == "1"
    if p.returncode != 0:
        if offline:
            raise RuntimeError(f"{betik_adi} basarisiz oldu (kod {p.returncode}); ayrintilari ozel yerel ortamda inceleyin.")
        raise RuntimeError(
            f"{betik_adi} basarisiz oldu (kod {p.returncode}):\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}"
        )
    # Generator diagnostics may contain facility records; never print them in public CI.
    ozet_satir = "tamam" if offline else (p.stdout.strip().splitlines() or ["tamam"])[0]
    return betik_adi, sure, ozet_satir


def arama_parcalarini_dogrula(kok):
    """The index and its lazy-loaded province shards must be exactly consistent."""
    root = Path(kok)
    index = _json_oku(root / "ara_veri.json")
    groups = defaultdict(list)
    if not isinstance(index.get("y"), list) or not index["y"]:
        raise RuntimeError("Arama dizini boş veya geçersiz")
    for row in index["y"]:
        if (not isinstance(row, list) or len(row) != 9 or type(row[1]) is not int
                or not 0 <= row[1] <= 50 or type(row[3]) is not int
                or not 0 <= row[3] < len(index["il"])):
            raise RuntimeError("Arama dizini geçersiz puan veya il başvurusu içeriyor")
        groups[row[3]].append(row)
    shard_dir = root / "arama_veri"
    expected = {f"{code}.json" for code in groups}
    actual = {p.name for p in shard_dir.glob("*.json")}
    if actual != expected:
        raise RuntimeError("Arama parçaları dizinle eşleşmiyor")
    for code, rows in groups.items():
        if _json_oku(shard_dir / f"{code}.json") != rows:
            raise RuntimeError("Arama parçası içeriği dizinle eşleşmiyor")
    return len(expected)


def site_dogrula(hedef_kok):
    """Üretilen `_site/` paketinin eksiksiz ve tutarlı olduğunu doğrular."""
    eksikler = []
    for ad in YAYIN_KOK_DOSYALAR:
        yol = os.path.join(hedef_kok, ad)
        if not os.path.isfile(yol) or os.path.getsize(yol) == 0:
            eksikler.append(ad)
    if eksikler:
        raise RuntimeError(f"Yayin paketinde eksik veya bos kok dosyalar var: {eksikler}")

    kok = Path(hedef_kok)
    rehberler_liste = _json_oku(kok / "rehberler.json")
    populer_liste = _json_oku(kok / "populer.json")

    rehber_dosyalar = [f for f in os.listdir(os.path.join(hedef_kok, "rehberler")) if f.endswith(".html")]
    populer_dosyalar = [f for f in os.listdir(os.path.join(hedef_kok, "populer")) if f.endswith(".html")]
    mahalle_dosyalar = [f for f in os.listdir(os.path.join(hedef_kok, "mahalle")) if f.endswith(".json")]

    if len(rehber_dosyalar) != len(rehberler_liste) or len(rehber_dosyalar) < 680:
        raise RuntimeError(
            f"Rehber sayisi tutarsiz: klasor={len(rehber_dosyalar)}, rehberler.json={len(rehberler_liste)}"
        )
    if len(populer_dosyalar) != len(populer_liste) or len(populer_dosyalar) < 250:
        raise RuntimeError(
            f"Populer sayfa sayisi tutarsiz: klasor={len(populer_dosyalar)}, populer.json={len(populer_liste)}"
        )
    if len(mahalle_dosyalar) < 80:
        raise RuntimeError(f"Mahalle JSON sayisi eksik: {len(mahalle_dosyalar)}")

    populer_hedefler = [ad.replace("-Tum-Ilceler.html", ".html") for ad in populer_liste]
    if set(rehberler_liste) != set(rehber_dosyalar) or set(populer_hedefler) != set(populer_dosyalar):
        raise RuntimeError("Rehber veya Neler Yenir dizinindeki dosya adları yayın paketiyle eşleşmiyor.")
    kimlik = _json_oku(kok / "rehber_kimlik.json")
    if len(kimlik) != len(rehber_dosyalar) or {r["f"] for r in kimlik} != set(rehber_dosyalar):
        raise RuntimeError("Rehber kimlik dizini yayın paketiyle eşleşmiyor")
    if len({(r["il"], r["ilce"]) for r in kimlik}) != len(kimlik):
        raise RuntimeError("Rehber kimliklerinde tekrar var")
    arama_parcalarini_dogrula(kok)
    indeks = _json_oku(kok / "rehber_indeks.json")
    kayip = {satir["f"] for satir in indeks} - set(rehber_dosyalar)
    if kayip:
        raise RuntimeError(f"Konum dizininde eksik rehberler: {sorted(kayip)}")
    adresler = ElementTree.parse(kok / "sitemap.xml").findall("./{*}url/{*}loc")
    if not adresler:
        raise RuntimeError("Sitemap içinde yayın adresi yok.")
    for etiket in adresler:
        adres = urlsplit(etiket.text or "")
        yol = unquote(adres.path)
        if adres.scheme != "https" or adres.netloc != "cisey.github.io" or not yol.startswith("/yemek/"):
            raise RuntimeError(f"Sitemap adresi geçersiz: {etiket.text}")
        hedef = kok / (yol.removeprefix("/yemek/") or "index.html")
        if not hedef.resolve().is_relative_to(kok.resolve()) or not hedef.is_file():
            raise RuntimeError(f"Sitemap hedefi bulunamadı: {etiket.text}")

    # Sızıntı kontrolü: kaynak/üretim dosyaları `_site/` içinde olmamalı
    yasak = [f for f in os.listdir(hedef_kok) if f.endswith(".py") or f in ("data", "templates")]
    if yasak:
        raise RuntimeError(f"Yayin paketine kaynak dosya sizdi: {yasak}")

    return len(rehber_dosyalar), len(populer_dosyalar), len(mahalle_dosyalar)


def _yayin_hedefi(klasor):
    yol = Path(os.path.abspath(klasor))
    hedef = yol.resolve()
    depo = Path(REPO_KOK).resolve()
    if yol != hedef or depo.is_relative_to(hedef):
        raise ValueError(f"Güvenli olmayan yayın klasörü: {yol}")
    if hedef.is_relative_to(depo):
        ust_klasor = hedef.relative_to(depo).parts[0]
        if ust_klasor.startswith(".") or ust_klasor in (*YAYIN_KLASORLER, "data", "templates"):
            raise ValueError(f"Yayın klasörü kaynak diziniyle çakışıyor: {hedef}")
    if hedef.exists():
        isaret = hedef / PAKET_ISARETI
        if isaret.is_symlink() or not isaret.is_file() or isaret.read_text(encoding="utf-8") != PAKET_KIMLIGI:
            raise ValueError(f"Var olan klasör LocalRadar yayın paketi olarak işaretlenmemiş: {hedef}")
    return hedef


def _proje_alt_bilgisi(hedef):
    """Yayın paketindeki ana sayfalara ve üretilen rehberlere aynı bağlantıları koy."""
    projeler = "https://cisey.github.io/"
    depo = "https://github.com/cisey/yemek"
    for yol in hedef.rglob("*.html"):
        onceki = yol.read_text(encoding="utf-8")
        if "data-atlas-footer-links" in onceki:
            continue
        # Varsa sayfanın kendi footer alanını koru ve eksik bağlantıları oraya ekle.
        govde_eslesmeleri = list(re.finditer(r"</body\s*>", onceki, re.IGNORECASE))
        if not govde_eslesmeleri:
            continue
        govde_sonu = govde_eslesmeleri[-1].start()
        footer_kapanislari = list(re.finditer(r"</footer\s*>", onceki[:govde_sonu], re.IGNORECASE))
        footer_sonu = footer_kapanislari[-1].start() if footer_kapanislari else -1
        footer_baslangiclari = list(re.finditer(r"<footer\b[^>]*>", onceki[:footer_sonu], re.IGNORECASE)) if footer_sonu >= 0 else []
        footer_basi = footer_baslangiclari[-1].start() if footer_baslangiclari else -1
        if footer_basi < 0:
            footer_sonu = -1
        footer = onceki[footer_basi:footer_sonu] if footer_basi >= 0 else ""
        gizlilik = os.path.relpath(hedef / "gizlilik.html", yol.parent).replace(os.sep, "/")
        kaynaklar = depo + "/blob/main/README.md#tr"
        def var_mi(adres):
            return f'href="{adres}"' in footer or f"href='{adres}'" in footer
        def link(adres, etiket):
            return f'<a href="{adres}" style="color:inherit;text-decoration:underline;text-underline-offset:.15em">{etiket}</a>'
        baglantilar = [link(adres, etiket) for adres, etiket in (
            (kaynaklar, "Kaynaklar ve lisanslar"), (gizlilik, "Gizlilik"), (depo, "GitHub")
        ) if not var_mi(adres) and not var_mi("./" + adres)]
        satirlar = []
        if baglantilar:
            satirlar.append(' <span aria-hidden="true">·</span> '.join(baglantilar))
        if not var_mi(projeler):
            satirlar.append('Projeler: ' + link(projeler, "Cisey.github.io"))
        if not satirlar:
            continue
        satir = "".join(f'<p{" data-atlas-footer-links" if i == 0 else ""} style="margin:3px 0;padding:0;line-height:1.6;text-align:center;font-size:.74rem">{icerik}</p>' for i, icerik in enumerate(satirlar))
        nokta = footer_sonu if footer_basi >= 0 else govde_sonu
        if footer_basi < 0:
            satir = '<footer class="source-footer">' + satir + "</footer>"
        yol.write_text(onceki[:nokta] + "\n" + satir + "\n" + onceki[nokta:], encoding="utf-8")


def _favicon_ekle(hedef):
    """Use the same favicon in root and generated guide pages."""
    for yol in (*hedef.rglob("*.html"), *hedef.rglob("*.htm")):
        onceki = yol.read_text(encoding="utf-8")
        if 'rel="icon"' in onceki:
            continue
        # Case conversion can expand Turkish capital I with dot (U+0130).
        # Search the original string so the match index stays in the original.
        kapanis = re.search(r"</head\s*>", onceki, re.IGNORECASE)
        if kapanis is None:
            raise RuntimeError(f"HTML head is missing: {yol.name}")
        nokta = kapanis.start()
        goreli = os.path.relpath(hedef / "favicon.svg", yol.parent).replace(os.sep, "/")
        if not goreli.startswith("."):
            goreli = "./" + goreli
        etiket = f'<link rel="icon" type="image/svg+xml" href="{goreli}">'
        yol.write_text(onceki[:nokta] + etiket + "\n" + onceki[nokta:], encoding="utf-8")


def _ortak_gezinme(hedef):
    """Every HTML page uses the same menu and root PWA manifest."""
    for yol in hedef.rglob("*.html"):
        html = yol.read_text(encoding="utf-8")
        original = html
        manifest = os.path.relpath(hedef / "manifest.json", yol.parent).replace(os.sep, "/")
        nav = os.path.relpath(hedef / "nav.js", yol.parent).replace(os.sep, "/")
        if not re.search(r"""<link\b[^>]*rel=["']manifest["']""",html,re.I):
            head = re.search(r'</head\s*>',html,re.I)
            if head:
                html = html[:head.start()] + f'<link rel="manifest" href="{manifest}">\n' + html[head.start():]
        if not re.search(r"""<script\b[^>]*src=["'][^"']*nav\.js["']""",html,re.I):
            bodies = list(re.finditer(r'</body\s*>',html,re.I))
            if bodies:
                pos = bodies[-1].start()
                html = html[:pos] + f'<script src="{nav}"></script>\n' + html[pos:]
        if html != original:
            yol.write_text(html,encoding="utf-8")


def _surumlu_stil(hedef):
    """Version shared CSS by its exact published bytes, avoiding stale browser caches."""
    version = hashlib.sha256((hedef / "atlas-family.css").read_bytes()).hexdigest()[:12]
    pattern = re.compile(r'(<link\b[^>]*\bhref=")((?:\.\.?/)*atlas-family\.css)(?:\?v=[0-9a-f]+)?(?=")', re.I)
    for yol in hedef.rglob("*.html"):
        old = yol.read_text(encoding="utf-8")
        new = pattern.sub(lambda m: m[1] + m[2] + "?v=" + version, old)
        if new != old:
            yol.write_text(new, encoding="utf-8")


def _surumlu_nav(hedef):
    """Give shared navigation JavaScript the same content-hash cache isolation."""
    version = hashlib.sha256((hedef / "nav.js").read_bytes()).hexdigest()[:12]
    pattern = re.compile(r'(<script\b[^>]*\bsrc=")((?:\.\.?/)*nav\.js)(?:\?v=[0-9a-f]+)?(?=")', re.I)
    for yol in hedef.rglob("*.html"):
        old = yol.read_text(encoding="utf-8")
        new = pattern.sub(lambda m: m[1] + m[2] + "?v=" + version, old)
        if new != old:
            yol.write_text(new, encoding="utf-8")


def _paketle(hedef):
    hedef.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".localradar-", dir=hedef.parent) as gecici:
        paket = Path(gecici) / "paket"
        paket.mkdir()
        for ad in YAYIN_KOK_DOSYALAR:
            shutil.copy2(Path(REPO_KOK) / ad, paket / ad)
        for ad in ("cerez.js", "CNAME"):
            kaynak = Path(REPO_KOK) / ad
            if kaynak.is_file():
                shutil.copy2(kaynak, paket / ad)
        for ad in YAYIN_KLASORLER:
            if ad == "arama_veri":
                (paket / ad).mkdir()
                il_nolari = {r[3] for r in _json_oku(paket / "ara_veri.json")["y"]}
                for il_no in il_nolari:
                    dosya = Path(ad) / f"{il_no}.json"
                    shutil.copy2(Path(REPO_KOK) / dosya, paket / dosya)
            else:
                shutil.copytree(Path(REPO_KOK) / ad, paket / ad)
        _proje_alt_bilgisi(paket)
        _favicon_ekle(paket)
        _ortak_gezinme(paket)
        _surumlu_stil(paket)
        _surumlu_nav(paket)
        (paket / ".nojekyll").touch()
        (paket / PAKET_ISARETI).write_text(PAKET_KIMLIGI, encoding="utf-8")
        sayilar = site_dogrula(paket)

        # Doğrulama bitene kadar önceki yayını hazır tut.
        kilit = hedef.parent / f".{hedef.name}.localradar-kilit"
        with kilit.open("x", encoding="utf-8"):
            pass
        try:
            _yayin_hedefi(hedef)
            onceki = Path(gecici + "-onceki")
            if hedef.exists():
                hedef.rename(onceki)
            try:
                paket.rename(hedef)
            except BaseException:
                if onceki.exists():
                    onceki.rename(hedef)
                raise
            if onceki.exists():
                onceki.rename(Path(gecici) / "onceki")
        finally:
            kilit.unlink()
    return sayilar


def site_derle(cikti_klasoru=None, is_parcacigi=4):
    hedef = _yayin_hedefi(cikti_klasoru) if cikti_klasoru else None
    t_bas = time.time()
    print("=== [1/5] JSON kaynagindan rehberler + 'Neler yenir?' + dizinler derleniyor ===")
    r_say, il_p, ilce_p = rehber_uret.derle(
        il_klasoru=DATA_IL_KLASOR,
        hedef_kok=REPO_KOK,
        rehber_uret_aktif=True,
        populer_uret_aktif=True,
        indeks_guncelle=True,
    )
    metadata = _json_oku(Path(REPO_KOK) / "data" / "ilce_listesi.json")["rehberler"]
    identities = [{key: row[key] for key in ("f", "il", "ilce", "t")} for row in metadata]
    (Path(REPO_KOK) / "rehber_kimlik.json").write_text(json.dumps(identities, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"   -> {r_say} rehber HTML, {il_p + ilce_p} populer HTML hazir ({time.time() - t_bas:.1f} sn)")

    print("=== [2/5] Turkiye geneli kesif sayfalari paralel uretiliyor ===")
    with ThreadPoolExecutor(max_workers=max(1, is_parcacigi)) as havuz:
        gelecekler = {havuz.submit(_betik_calistir, b): b for b in BAGIMSIZ_BETIKLER}
        for fut in as_completed(gelecekler):
            ad, sure, satir = fut.result()
            print(f"   -> {ad:18s} ({sure:4.1f} sn): {satir[:80]}")

    print("=== [3/5] Bagimli ozet sayfalari (enler + il) uretiliyor ===")
    for b in BAGIMLI_BETIKLER:
        ad, sure, satir = _betik_calistir(b)
        print(f"   -> {ad:18s} ({sure:4.1f} sn): {satir[:80]}")

    # Statik kaynak sayfalardaki eski proje adreslerini yayin adresine tasi.
    for ad in YAYIN_KOK_DOSYALAR:
        if not ad.endswith(".html"):
            continue
        yol = Path(REPO_KOK) / ad
        onceki = yol.read_text(encoding="utf-8")
        guncel = onceki.replace("/LocalRadar/", "/yemek/").replace(
            "github.com/cisey/LocalRadar", "github.com/cisey/yemek"
        )
        if guncel != onceki:
            yol.write_text(guncel, encoding="utf-8")

    print("=== [4/5] SEO etiketleri, JSON-LD, sitemap.xml ve robots.txt uretiliyor ===")
    ad, sure, satir = _betik_calistir("seo_ekle.py")
    print(f"   -> {ad:18s} ({sure:4.1f} sn): {satir[:80]}")

    if hedef is not None:
        print(f"=== [5/5] Temiz yayin paketi hazirlaniyor: {hedef} ===")
        n_r, n_p, n_m = _paketle(hedef)
        toplam_sure = time.time() - t_bas
        print(
            f"TAMAMLANDI ({toplam_sure:.1f} sn): _site dogrulandi -> "
            f"{len(YAYIN_KOK_DOSYALAR)} kok dosya, {n_r} rehber, {n_p} populer, {n_m} mahalle JSON"
        )
    else:
        print(f"TAMAMLANDI ({time.time() - t_bas:.1f} sn): yerinde derleme bitti.")


def main():
    p = argparse.ArgumentParser(description="LocalRadar tam site derleyici ve GitHub Pages paketleyici.")
    p.add_argument("--cikti", default="_site", help="Yayın paketinin yazılacağı klasör (varsayılan: _site)")
    p.add_argument("--yerinde", action="store_true", help="Ayrı _site paketi oluşturmadan yalnızca yerinde derle")
    p.add_argument("--paralel", type=int, default=4, help="Paralel keşif betiği sayısı")
    args = p.parse_args()
    site_derle(cikti_klasoru=None if args.yerinde else args.cikti, is_parcacigi=args.paralel)


if __name__ == "__main__":
    main()
