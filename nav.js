(function () {
  var path = location.pathname || '';
  var alt = /\/(rehberler|populer)\//i.test(path);
  var P = alt ? '../' : '';
  var sayfa = path.split('/').pop() || 'index.html';
  var isHome = !alt && (sayfa === '' || sayfa === 'index.html');
  var isAra = !alt && sayfa === 'ara.html';
  var isGuideFamily = alt || sayfa === 'il.html';
  var isPopularGuide = /\/populer\//i.test(path);

  // --- Ortak CSS (menü çekmecesi, üst düğmeler, yukarı çık) ---
  var css = [
    '.lr-nav-btn{font:inherit;font-size:13px;font-weight:700;color:var(--text,var(--text-main,#f8fafc));background:var(--card,rgba(255,255,255,.06));border:1px solid var(--line,var(--card-border,rgba(255,255,255,.12)));border-radius:999px;padding:6px 11px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:4px;white-space:nowrap;line-height:1.25}',
    '.lr-nav-btn:hover{border-color:var(--accent,#38bdf8)}',
    'html[data-tema="light"] .lr-nav-btn{background:rgba(15,23,42,.05);color:#111827;border-color:rgba(15,23,42,.14)}',
    '#lrPerde{position:fixed;inset:0;background:rgba(0,0,0,.55);opacity:0;pointer-events:none;transition:opacity .2s;z-index:998}',
    '#lrCek{position:fixed;top:0;bottom:0;left:0;width:82%;max-width:310px;background:#0f172a;color:#f8fafc;transform:translateX(-102%);transition:transform .22s;z-index:999;overflow-y:auto;padding:16px 14px 32px;box-shadow:4px 0 24px rgba(0,0,0,.5);font-family:var(--atlas-font)}',
    'html[data-tema="light"] #lrCek{background:#fff;color:#111827;box-shadow:4px 0 24px rgba(15,23,42,.18)}',
    'body.lr-macik #lrPerde{opacity:1;pointer-events:auto}',
    'body.lr-macik #lrCek{transform:none}',
    '#lrCek h3{margin:0 0 8px;font-size:17px;display:flex;align-items:center;justify-content:space-between}',
    '#lrCek h4{margin:14px 4px 4px;font-size:11.5px;letter-spacing:.07em;text-transform:uppercase;color:#f59e0b}',
    '#lrCek a{display:block;padding:9px 10px;border-radius:10px;text-decoration:none;color:inherit;font-size:14.5px;font-weight:600}',
    '#lrCek a:hover,#lrCek a.aktif{background:rgba(56,189,248,.14);color:#38bdf8}',
    'html[data-tema="light"] #lrCek a:hover,html[data-tema="light"] #lrCek a.aktif{background:rgba(3,105,161,.1);color:#0369a1}',
    '#mcek .lr-other-atlases,#lrCek .lr-other-atlases{display:grid;gap:6px;margin:0 0 8px;padding:4px 0 12px;border-bottom:1px solid var(--atlas-line,#394557)}',
    '#mcek .lr-other-atlases h4,#lrCek .lr-other-atlases h4{margin:0 0 2px;color:var(--atlas-muted,#a9b6c8);font-size:12px;font-weight:600;letter-spacing:0;text-transform:none}',
    '#mcek .lr-other-atlases a,#lrCek .lr-other-atlases a{display:flex;align-items:center;justify-content:space-between;gap:8px;min-height:44px;padding:8px 10px;border:1px solid var(--atlas-line,#394557);border-inline-start:4px solid var(--atlas-color);border-radius:10px;background:var(--atlas-panel,#1b2331);color:var(--atlas-ink,#f1f5f9)}',
    '#mcek .lr-other-atlases a:hover,#lrCek .lr-other-atlases a:hover{background:var(--atlas-accent-soft,rgba(56,189,248,.16));color:var(--atlas-accent,#38bdf8)}',
    '.lr-other-atlases a span{color:var(--atlas-muted,#a9b6c8);pointer-events:none}',
    '#lrYukari{position:fixed;right:16px;bottom:20px;width:44px;height:44px;border-radius:50%;border:1px solid rgba(56,189,248,.45);background:rgba(15,23,42,.92);color:#38bdf8;font-size:19px;font-weight:800;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.4);opacity:0;pointer-events:none;transform:translateY(12px);transition:opacity .2s,transform .2s;z-index:900;display:grid;place-items:center}',
    'html[data-tema="light"] #lrYukari{background:rgba(255,255,255,.95);color:#0369a1;border-color:rgba(3,105,161,.35);box-shadow:0 6px 18px rgba(15,23,42,.16)}',
    '#lrYukari.goster{opacity:1;pointer-events:auto;transform:none}'
  ].join('\n');
  var st = document.createElement('style');
  st.textContent = css;
  document.head.appendChild(st);

  // --- 1) Ortak Menü Çekmecesi (ana sayfa dışındaki tüm sayfalarda) ---
  if (!document.getElementById('mcek')) {
    var perde = document.createElement('div');
    perde.id = 'lrPerde';
    var cek = document.createElement('nav');
    cek.id = 'lrCek';
    cek.setAttribute('aria-label', 'Site menüsü');

    var ic = '<h3>Lezzet Atlası<button type="button" id="lrKapat" aria-label="Menüyü kapat" style="background:none;border:0;color:inherit;font-size:26px;line-height:1;padding:2px 8px;cursor:pointer">×</button></h3>';
    cek.innerHTML = ic;
    document.body.appendChild(perde);
    document.body.appendChild(cek);

    var kapat = function () { document.body.classList.remove('lr-macik'); };
    perde.onclick = kapat;
    cek.querySelector('#lrKapat').onclick = kapat;
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') kapat(); });
    cek.addEventListener('click', function (e) { if (e.target.tagName === 'A') kapat(); });

    var sx = null, dx = 0;
    cek.addEventListener('touchstart', function (e) { sx = e.touches[0].clientX; dx = 0; cek.style.transition = 'none'; }, { passive: true });
    cek.addEventListener('touchmove', function (e) { if (sx === null) return; dx = Math.min(0, e.touches[0].clientX - sx); cek.style.transform = 'translateX(' + dx + 'px)'; }, { passive: true });
    cek.addEventListener('touchend', function () { if (sx === null) return; cek.style.transition = ''; cek.style.transform = ''; if (dx < -60) kapat(); sx = null; });

    // Same compact brand bar as the home page; existing page controls remain below it.
    var hedefBar = document.querySelector('.top, .ust-sol, .ust-bar');
    var geri = document.querySelector('header a.geri, a.geri, a.back, a.back-btn');
    if (!geri && sayfa === 'gizlilik.html') geri = document.querySelector('.w > p:first-child a');
    var nativeTheme = document.querySelector('#temaBtn, .tema-btn');
    var host = hedefBar || geri || document.body.firstElementChild;
    var brandBar = document.createElement('div');
    brandBar.className = 'atlas-home-header lr-brand-header';
    brandBar.setAttribute('aria-label', 'Lezzet Atlası üst menüsü');
    var menuBtn = document.createElement('button');
    menuBtn.type = 'button';
    menuBtn.className = 'lr-nav-btn lr-menu-control';
    menuBtn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';
    menuBtn.setAttribute('aria-label', 'Menüyü aç');
    menuBtn.onclick = function () { document.body.classList.add('lr-macik'); };
    var brandTitle = document.createElement('strong');
    brandTitle.className = 'lr-brand-title';
    var brandHome = document.createElement('a');
    brandHome.className = 'atlas-brand-home';
    brandHome.href = new URL('./', document.currentScript.src).href;
    brandHome.textContent = 'Lezzet Atlası';
    brandTitle.appendChild(brandHome);
    var temaBtn = document.createElement('button');
    temaBtn.type = 'button';
    temaBtn.className = 'lr-theme-control';
    temaBtn.innerHTML = '<svg class="home-theme-sun" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42"/></svg><svg class="home-theme-moon" viewBox="0 0 24 24" aria-hidden="true"><path d="M20.9 13.35A9 9 0 0 1 10.65 3.1a9 9 0 1 0 10.25 10.25Z"/></svg>';
    var doc = document.documentElement;
    function syncTheme() {
      var label = doc.dataset.tema === 'light' ? 'Koyu temaya geç' : 'Açık temaya geç';
      temaBtn.setAttribute('aria-label', label);
      temaBtn.title = label;
    }
    if (nativeTheme) {
      nativeTheme.hidden = true;
      nativeTheme.style.setProperty('display', 'none', 'important');
      temaBtn.onclick = function(){ nativeTheme.click(); syncTheme(); };
    } else {
      function readTheme(){try{doc.dataset.tema=localStorage.getItem('tema')==='light'?'light':'dark'}catch(e){doc.dataset.tema='dark'}syncTheme()}
      readTheme();
      temaBtn.onclick = function(){doc.dataset.tema=doc.dataset.tema==='light'?'dark':'light';try{localStorage.setItem('tema',doc.dataset.tema)}catch(e){}syncTheme()};
      window.addEventListener('storage',function(e){if(e.key==='tema')readTheme()});
      window.addEventListener('pageshow',function(e){if(e.persisted)readTheme()});
    }
    new MutationObserver(syncTheme).observe(doc,{attributes:true,attributeFilter:['data-tema']});
    syncTheme();
    brandBar.append(menuBtn,brandTitle,temaBtn);
    if (hedefBar) {
      hedefBar.classList.add('lr-page-links');
      var oldBrand = hedefBar.querySelector('strong');
      if (oldBrand && oldBrand.textContent.trim()==='Lezzet Atlası') oldBrand.remove();
      hedefBar.before(brandBar);
    } else if (geri) {
      var previous = geri.parentElement.tagName === 'P' ? geri.parentElement : geri;
      previous.before(brandBar);
      hedefBar = document.createElement('div');
      hedefBar.className = 'lr-page-links';
      hedefBar.setAttribute('role','navigation');
      hedefBar.setAttribute('aria-label','Sayfa bağlantıları');
      brandBar.after(hedefBar);
      hedefBar.appendChild(geri);
      if (previous !== geri && !previous.textContent.trim() && !previous.children.length) previous.remove();
    } else if (host && host.tagName !== 'SCRIPT') {
      host.prepend(brandBar);
    } else {
      document.body.prepend(brandBar);
    }
    // A canonical Atlas title already returns home. Remove redundant guide navigation,
    // but retain a popular page's unique detailed-guide link and the actual page controls.
    if (isGuideFamily && hedefBar) {
      hedefBar.querySelectorAll('a').forEach(function(link) {
        if (!isPopularGuide || !/\/rehberler\//i.test(link.pathname)) link.remove();
      });
      if (!hedefBar.querySelector('a')) {
        hedefBar.hidden = true;
        hedefBar.style.setProperty('display','none','important');
      }
    }
    if (!isAra && !isHome && !isGuideFamily) {
      var araBtn = document.createElement('a');
      araBtn.className = 'lr-nav-btn';
      araBtn.href = P + 'ara.html';
      araBtn.textContent = '🔎';
      araBtn.setAttribute('aria-label', 'Türkiye geneli arama');
      araBtn.title = 'Türkiye geneli arama';
      if (!hedefBar) {
        hedefBar = document.createElement('div');
        hedefBar.className = 'lr-page-links';
        hedefBar.setAttribute('role','navigation');
        hedefBar.setAttribute('aria-label','Sayfa bağlantıları');
        brandBar.after(hedefBar);
      }
      hedefBar.appendChild(araBtn);
    }

  }

  // Other Atlases: add the same section to the home and shared drawers.
  var atlasDrawer = document.getElementById('mcek') || document.getElementById('lrCek');
  if (atlasDrawer && !atlasDrawer.querySelector('.lr-other-atlases')) {
    var atlasSection = document.createElement('section');
    atlasSection.className = 'lr-other-atlases';
    atlasSection.setAttribute('aria-label', 'Diğer atlaslar');
    var atlasTitle = document.createElement('h4');
    atlasTitle.textContent = 'Diğer atlaslar';
    atlasSection.appendChild(atlasTitle);
    [
      ['Türkiye Atlası', 'https://cisey.github.io/turkiye-atlasi/', '#0369a1'],
      ['Gezi Atlası', 'https://cisey.github.io/gezi/', '#16a34a'],
      ['Yakıt ve Şarj Atlası', 'https://cisey.github.io/akaryakit-sarj/', '#2563eb'],
      ['Konaklama Atlası', 'https://cisey.github.io/konaklama/', '#b45309']
    ].forEach(function (atlas) {
      var link = document.createElement('a');
      link.textContent = atlas[0];
      link.href = atlas[1];
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.style.setProperty('--atlas-color', atlas[2]);
      var arrow = document.createElement('span');
      arrow.textContent = '↗';
      arrow.setAttribute('aria-hidden', 'true');
      link.appendChild(arrow);
      atlasSection.appendChild(link);
    });
    atlasDrawer.querySelector('h3').insertAdjacentElement('afterend', atlasSection);
  }

  // The manifest is shared by root and subpages; install is only in the drawer.
  if (atlasDrawer && !atlasDrawer.querySelector('#ekleBtn')) {
    var install=document.createElement('button');
    install.type='button';install.id='ekleBtn';install.className='install-action';
    install.textContent='Ana ekrana ekle';install.hidden=true;atlasDrawer.appendChild(install);
    var installPrompt=null;
    if (!((window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone)) {
      install.hidden=false;
      if ('serviceWorker' in navigator) navigator.serviceWorker.register(P+'sw.js').catch(function(){});
      window.addEventListener('beforeinstallprompt',function(e){e.preventDefault();installPrompt=e});
      window.addEventListener('appinstalled',function(){install.hidden=true});
      install.onclick=function(){
        document.body.classList.remove('macik','lr-macik');
        if(installPrompt){installPrompt.prompt();installPrompt.userChoice.finally(function(){installPrompt=null});return;}
        var message=/iphone|ipad|ipod/i.test(navigator.userAgent) ?
          'Safari’de Paylaş simgesine dokun, sonra “Ana Ekrana Ekle”yi seç.' :
          'Tarayıcı menüsünü (⋮) aç, “Ana ekrana ekle” ya da “Uygulamayı yükle”yi seç.';
        if(window.toast){window.toast(message);return;}
        var status=document.createElement('div');status.className='lr-install-status';status.setAttribute('role','status');status.textContent=message;
        document.body.appendChild(status);setTimeout(function(){status.remove()},4500);
      };
    }
  }

  // Scoring help is one shared drawer action, directly above Install.
  if (atlasDrawer && !atlasDrawer.querySelector('.lr-score-link')) {
    var scoreLink=document.createElement('a');
    scoreLink.className='lr-score-link';
    scoreLink.href=new URL('puanlama.html',document.currentScript.src).href;
    scoreLink.textContent='Puanlama';
    atlasDrawer.insertBefore(scoreLink,atlasDrawer.querySelector('#ekleBtn'));
  }

  function setupFooter() {
    if (sayfa==='404.html') document.body.classList.add('lr-error-page');
    var sourceFooter=document.querySelector('footer');
    if(sourceFooter){
      sourceFooter.classList.add('source-footer','lr-sub-footer');
      var wrapper=document.querySelector('body > .wrap, body > .kap, body > .w, body > .container, body > main');
      if(sayfa==='404.html'){
        document.body.classList.add('lr-error-page');
        wrapper=document.body.firstElementChild;
      }
      if(wrapper && sourceFooter.parentElement===document.body && wrapper!==sourceFooter) wrapper.appendChild(sourceFooter);
      // Same persisted preference as the homepage, with real responsive behavior.
      if (!sourceFooter.querySelector('.layout-switch') && sayfa !== '404.html') {
        var layout=document.createElement('div');layout.className='layout-switch';
        layout.setAttribute('role','group');layout.setAttribute('aria-label','Görünüm');
        layout.innerHTML='<button type="button" data-choice="mobile" aria-pressed="false">Mobil</button><span aria-hidden="true">·</span><button type="button" data-choice="desktop" aria-pressed="false">Masaüstü</button>';
        sourceFooter.appendChild(layout);
        var layoutKey='lezzet-atlasi-layout-v1',layoutChoice='auto',mq=matchMedia('(min-width:860px)');
        try{var stored=localStorage.getItem(layoutKey);if(stored==='mobile'||stored==='desktop')layoutChoice=stored}catch(e){}
        var viewport=document.querySelector('meta[name="viewport"]');
        function setLayout(){
          var mode=layoutChoice==='auto'?(mq.matches?'desktop':'mobile'):layoutChoice;
          document.documentElement.dataset.lrLayout=mode;
          document.documentElement.dataset.lrLayoutChoice=layoutChoice;
          if(viewport) viewport.content=mode==='desktop'&&layoutChoice==='desktop'&&screen.width<860?'width=1100':'width=device-width, initial-scale=1, viewport-fit=cover';
          layout.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',String(b.dataset.choice===mode))});
        }
        layout.querySelectorAll('button').forEach(function(b){b.addEventListener('click',function(){layoutChoice=b.dataset.choice;try{localStorage.setItem(layoutKey,layoutChoice)}catch(e){}setLayout()})});
        mq.addEventListener('change',function(){if(layoutChoice==='auto')setLayout()});
        window.addEventListener('storage',function(e){if(e.key===layoutKey){layoutChoice=e.newValue==='mobile'||e.newValue==='desktop'?e.newValue:'auto';setLayout()}});
        setLayout();
      }
    }
  }

  if (!isHome) {
    if (document.readyState==='loading') document.addEventListener('DOMContentLoaded',setupFooter,{once:true});
    else setupFooter();
  }

  // --- 2) Yukarı Çık (↑) Düğmesi ---
  var yukari = document.createElement('button');
  yukari.type = 'button';
  yukari.id = 'lrYukari';
  yukari.textContent = '↑';
  yukari.setAttribute('aria-label', 'Yukarı çık');
  yukari.title = 'Yukarı çık';
  yukari.onclick = function () { window.scrollTo({ top: 0, behavior: 'smooth' }); };
  document.body.appendChild(yukari);
  var yTimer = null;
  window.addEventListener('scroll', function () {
    if (yTimer) return;
    yTimer = setTimeout(function () {
      yTimer = null;
      yukari.classList.toggle('goster', window.scrollY > 520);
    }, 100);
  }, { passive: true });

  // --- 3) Son Gezilen Rehberleri Kaydet (localStorage.lr_son) ---
  try {
    var relUrl = null, etiket = null, ikon = '📖';
    if (alt && /\/rehberler\/([^\/]+\.html)$/i.test(path)) {
      relUrl = 'rehberler/' + RegExp.$1;
      etiket = (document.title || '').split('·')[0].trim();
      ikon = /-Tum-Ilceler\.html$/i.test(relUrl) ? '📚' : '📍';
    } else if (alt && /\/populer\/([^\/]+\.html)$/i.test(path)) {
      relUrl = 'populer/' + RegExp.$1;
      etiket = (document.title || '').replace(/\s*ne yenir.*$/i, '').trim() + ' · Neler yenir?';
      ikon = '🍽️';
    } else if (!alt && sayfa === 'il.html') {
      var qIl = new URLSearchParams(location.search).get('il');
      if (qIl) {
        relUrl = 'il.html?il=' + encodeURIComponent(qIl);
        etiket = qIl;
        ikon = '🏛️';
      }
    }
    if (relUrl && etiket) {
      var mevcut = JSON.parse(localStorage.getItem('lr_son') || '[]');
      if (!Array.isArray(mevcut)) mevcut = [];
      mevcut = mevcut.filter(function (x) { return x && x.u !== relUrl; });
      mevcut.unshift({ a: etiket, u: relUrl, i: ikon });
      localStorage.setItem('lr_son', JSON.stringify(mevcut.slice(0, 5)));
    }
  } catch (e) {}

  // --- 4) Ana Sayfada "Son Baktıkların" Şeridini Çiz ---
  var sonKutu = document.getElementById('sonBaktiklarin');
  if (sonKutu) {
    try {
      var liste = JSON.parse(localStorage.getItem('lr_son') || '[]');
      if (Array.isArray(liste) && liste.length) {
        var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
        sonKutu.style.display = '';
        sonKutu.innerHTML =
          '<div class="kbaslik" style="display:flex;justify-content:space-between;align-items:center">' +
          '<span>🕒 Son baktıkların</span>' +
          '<button type="button" id="sonTemizle" style="background:none;border:0;color:var(--text-muted);font:inherit;font-size:11px;font-weight:600;cursor:pointer;text-transform:none;letter-spacing:0">Temizle</button>' +
          '</div>' +
          '<div class="chips">' +
          liste.map(function (x) { return '<a href="' + esc(x.u) + '">' + esc(x.i || '📍') + ' ' + esc(x.a) + '</a>'; }).join('') +
          '</div>';
        var tb = document.getElementById('sonTemizle');
        if (tb) tb.onclick = function () { localStorage.removeItem('lr_son'); sonKutu.style.display = 'none'; };
      }
    } catch (e) {}
  }
})();
