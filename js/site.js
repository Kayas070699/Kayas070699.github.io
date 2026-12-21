/* KTX Games site behaviour: menu, reveal-on-scroll, looping clips, tilt, stars, slides, install bar. */
(function () {
  'use strict';
  var doc = document, root = doc.documentElement, body = doc.body;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var saveData = navigator.connection && navigator.connection.saveData;
  var finePointer = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches;
  var lang = (root.getAttribute('lang') || 'en').slice(0, 2);
  var T = {
    en: { free: 'Free on Google Play', get: 'Install', hint: 'Bu sayfanın Türkçesi var', hintGo: 'Türkçe aç', pt: 'Esta página tem versão em português', ptGo: 'Abrir' },
    tr: { free: "Google Play'de ücretsiz", get: 'İndir' },
    pt: { free: 'Grátis no Google Play', get: 'Instalar' }
  };
  var t = T[lang] || T.en;
  root.classList.add('js');

  /* ---- nav ---- */
  var nav = doc.querySelector('nav.site-nav');
  var progress = doc.createElement('div');
  progress.className = 'progress';
  body.appendChild(progress);
  if (nav) {
    var btn = nav.querySelector('.menu-btn');
    if (btn) {
      btn.addEventListener('click', function () {
        var open = body.classList.toggle('nav-open');
        btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      });
      nav.addEventListener('click', function (e) {
        if (e.target.closest('.links a')) { body.classList.remove('nav-open'); btn.setAttribute('aria-expanded', 'false'); }
      });
      doc.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') { body.classList.remove('nav-open'); btn.setAttribute('aria-expanded', 'false'); }
      });
    }
  }

  /* ---- scroll-driven bits (one rAF loop) ---- */
  var band = doc.querySelector('.dominion-band .bg');
  var ticking = false;
  function onScroll() {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(function () {
      ticking = false;
      var y = window.scrollY || root.scrollTop;
      var h = root.scrollHeight - innerHeight;
      progress.style.transform = 'scaleX(' + (h > 0 ? Math.min(1, y / h) : 0) + ')';
      if (nav) nav.classList.toggle('scrolled', y > 8);
      if (band && !reduce) {
        var r = band.parentNode.getBoundingClientRect();
        if (r.bottom > 0 && r.top < innerHeight) {
          var p = (r.top + r.height / 2 - innerHeight / 2) / innerHeight;
          band.style.transform = 'translate3d(0,' + (p * -60).toFixed(1) + 'px,0)';
        }
      }
    });
  }
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', onScroll);
  onScroll();

  /* ---- reveal on scroll ---- */
  var autoSel = [
    'section h2', 'section .lead', 'section .eyebrow', '.split > *', '.cards > .card', '.gallery img',
    '.more a', 'article figure', 'article table', '.faq h3', '.tips li', '.news-card', '.also',
    '.showcase .grid > *', '.dominion-band .grid > *', '.join .socials', '.stats', '[data-rv]'
  ].join(',');
  var targets = [].slice.call(doc.querySelectorAll(autoSel)).filter(function (el) {
    return !el.closest('.hero') && !el.closest('nav') && !el.closest('footer');
  });
  var counters = [].slice.call(doc.querySelectorAll('[data-count]'));
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        en.target.classList.add('in');
        io.unobserve(en.target);
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    targets.forEach(function (el) {
      if (el.getBoundingClientRect().top < innerHeight * 0.95) return; /* already on screen: leave it */
      el.classList.add('rv');
      var parent = el.parentNode;
      if (parent && /cards|gallery|more|socials|stats/.test(parent.className)) {
        var i = [].indexOf.call(parent.children, el);
        el.style.setProperty('--d', Math.min(i * 0.08, 0.4) + 's');
      }
      if (parent && parent.classList && (parent.classList.contains('split') || parent.classList.contains('grid'))) {
        el.classList.add([].indexOf.call(parent.children, el) % 2 ? 'from-r' : 'from-l');
      }
      if (el.matches('.slides, .reel, .news-card')) el.classList.add('zoom');
      io.observe(el);
    });

    var cio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        cio.unobserve(en.target);
        countUp(en.target);
      });
    }, { threshold: 0.6 });
    counters.forEach(function (el) { cio.observe(el); });
  }
  function countUp(el) {
    var end = parseFloat(el.getAttribute('data-count')), suffix = el.getAttribute('data-suffix') || '';
    var t0 = null, dur = 1400;
    function step(ts) {
      if (!t0) t0 = ts;
      var k = Math.min(1, (ts - t0) / dur), e = 1 - Math.pow(1 - k, 3);
      el.textContent = Math.round(end * e) + suffix;
      if (k < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  /* ---- looping clips: play only while on screen ---- */
  var vids = [].slice.call(doc.querySelectorAll('video[data-auto]'));
  vids.forEach(function (v) { v.muted = true; v.setAttribute('muted', ''); v.playsInline = true; });
  if (!reduce && !saveData && 'IntersectionObserver' in window) {
    var vio = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var v = en.target;
        if (en.isIntersecting) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
        else v.pause();
      });
    }, { threshold: 0.25 });
    vids.forEach(function (v) { vio.observe(v); });
  }

  /* ---- 3D tilt + glare on game portals ---- */
  if (finePointer && !reduce) {
    [].forEach.call(doc.querySelectorAll('[data-tilt]'), function (card) {
      var glare = card.querySelector('.glare');
      card.addEventListener('pointermove', function (e) {
        var r = card.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        card.style.transform = 'rotateY(' + ((x - 0.5) * 7).toFixed(2) + 'deg) rotateX(' + ((0.5 - y) * 6).toFixed(2) + 'deg) translateY(-4px)';
        if (glare) { glare.style.setProperty('--gx', (x * 100) + '%'); glare.style.setProperty('--gy', (y * 100) + '%'); }
      });
      card.addEventListener('pointerleave', function () { card.style.transform = ''; });
    });
  }

  /* ---- starfield with rising embers ---- */
  var cv = doc.querySelector('canvas.stars');
  if (cv && cv.getContext) {
    var ctx = cv.getContext('2d'), W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
    var stars = [], embers = [], running = true, last = 0;
    function resize() {
      var r = cv.getBoundingClientRect();
      W = r.width; H = r.height;
      cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var n = Math.min(220, Math.round(W * H / 6500));
      stars = [];
      for (var i = 0; i < n; i++) stars.push({ x: Math.random() * W, y: Math.random() * H, r: Math.random() * 1.3 + 0.2, a: Math.random() * 0.6 + 0.2, s: Math.random() * 0.02 + 0.004, p: Math.random() * 6.28, v: Math.random() * 0.06 + 0.01 });
      embers = [];
      var m = Math.min(46, Math.round(W / 30));
      for (var j = 0; j < m; j++) embers.push(newEmber(true));
    }
    function newEmber(anywhere) {
      var warm = Math.random() < 0.72;
      return { x: Math.random() * W, y: anywhere ? Math.random() * H : H + 10, r: Math.random() * 1.8 + 0.6, vy: Math.random() * 0.45 + 0.15, vx: (Math.random() - 0.5) * 0.25, w: Math.random() * 6.28, life: 1, c: warm ? '255,160,80' : '120,220,255' };
    }
    function draw(ts) {
      if (!running) return;
      var dt = last ? Math.min(50, ts - last) / 16.7 : 1; last = ts;
      ctx.clearRect(0, 0, W, H);
      for (var i = 0; i < stars.length; i++) {
        var s = stars[i];
        s.p += s.s * dt; s.x -= s.v * dt; if (s.x < -2) s.x = W + 2;
        ctx.globalAlpha = s.a * (0.6 + 0.4 * Math.sin(s.p));
        ctx.fillStyle = '#fff';
        ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 6.283); ctx.fill();
      }
      for (var j = 0; j < embers.length; j++) {
        var e = embers[j];
        e.y -= e.vy * dt; e.w += 0.03 * dt; e.x += (e.vx + Math.sin(e.w) * 0.25) * dt;
        var fade = Math.max(0, Math.min(1, e.y / (H * 0.9)));
        ctx.globalAlpha = 0.75 * fade;
        var g = ctx.createRadialGradient(e.x, e.y, 0, e.x, e.y, e.r * 4);
        g.addColorStop(0, 'rgba(' + e.c + ',1)'); g.addColorStop(1, 'rgba(' + e.c + ',0)');
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(e.x, e.y, e.r * 4, 0, 6.283); ctx.fill();
        if (e.y < -10) embers[j] = newEmber(false);
      }
      ctx.globalAlpha = 1;
      if (!reduce) requestAnimationFrame(draw);
    }
    resize();
    addEventListener('resize', function () { resize(); if (reduce) draw(0); });
    if (reduce) draw(0);
    else {
      requestAnimationFrame(draw);
      if ('IntersectionObserver' in window) {
        new IntersectionObserver(function (en) {
          var vis = en[0].isIntersecting && !doc.hidden;
          if (vis && !running) { running = true; last = 0; requestAnimationFrame(draw); }
          running = vis;
        }).observe(cv);
      }
      doc.addEventListener('visibilitychange', function () {
        if (!doc.hidden && !running) { running = true; last = 0; requestAnimationFrame(draw); }
        else if (doc.hidden) running = false;
      });
    }
  }

  /* ---- screenshot slideshows ---- */
  [].forEach.call(doc.querySelectorAll('.slides'), function (box) {
    var imgs = box.querySelectorAll('img');
    if (imgs.length < 2) return;
    var dots = doc.createElement('div'), cur = 0, timer = null, visible = false;
    dots.className = 'dots';
    [].forEach.call(imgs, function (img, i) {
      var b = doc.createElement('button');
      b.type = 'button';
      b.setAttribute('aria-label', (img.alt || 'Screenshot') + ' (' + (i + 1) + '/' + imgs.length + ')');
      b.addEventListener('click', function () { go(i); });
      dots.appendChild(b);
    });
    box.parentNode.insertBefore(dots, box.nextSibling);
    function go(i) {
      imgs[cur].classList.remove('on');
      cur = (i + imgs.length) % imgs.length;
      imgs[cur].classList.add('on');
      [].forEach.call(dots.children, function (d, k) {
        d.classList.remove('on'); d.classList.toggle('done', k < cur);
        if (k === cur) { void d.offsetWidth; d.classList.add('on'); }
      });
      clearTimeout(timer);
      if (visible && !reduce) timer = setTimeout(function () { go(cur + 1); }, 4200);
    }
    imgs[0].classList.add('on');
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (en) {
        visible = en[0].isIntersecting;
        if (visible) go(cur); else clearTimeout(timer);
      }, { threshold: 0.35 }).observe(box);
    }
  });

  /* ---- install bar on game pages (phones) ---- */
  var playBtn = doc.querySelector('.pagehead a.btn.primary[href*="play.google.com"]');
  if (playBtn) {
    var icon = doc.querySelector('.pagehead .head img');
    var name = doc.querySelector('.pagehead h1');
    var bar = doc.createElement('div');
    bar.className = 'sticky-cta';
    bar.innerHTML = (icon ? '<img src="' + icon.getAttribute('src') + '" alt="">' : '') +
      '<div class="t"><b></b><small></small></div><a class="btn primary" target="_blank" rel="noopener"></a>';
    bar.querySelector('b').textContent = name ? name.textContent : 'KTX Games';
    bar.querySelector('small').textContent = t.free;
    var a = bar.querySelector('a');
    a.href = playBtn.href.replace(/utm_content=[^&]*&?/, '') + '&utm_content=sticky_bar';
    a.textContent = t.get;
    body.appendChild(bar);
    body.classList.add('has-cta');
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (en) {
        var past = !en[0].isIntersecting && en[0].boundingClientRect.top < 0;
        bar.classList.toggle('show', past);
      }).observe(playBtn);
    }
  }

  /* ---- suggest the Turkish / Portuguese page ---- */
  try {
    var pref = (navigator.languages && navigator.languages[0]) || navigator.language || '';
    pref = pref.slice(0, 2).toLowerCase();
    var alt = pref === 'tr' ? root.getAttribute('data-tr') : pref === 'pt' ? root.getAttribute('data-pt') : null;
    if (alt && lang !== pref && !localStorage.getItem('ktx-lang-hint')) {
      var hint = doc.createElement('div');
      hint.className = 'lang-hint';
      hint.setAttribute('role', 'status');
      hint.lang = pref;
      hint.innerHTML = '<span></span> <a></a><button type="button" aria-label="Kapat">&times;</button>';
      hint.querySelector('span').textContent = pref === 'tr' ? T.en.hint : T.en.pt;
      var ha = hint.querySelector('a');
      ha.href = alt; ha.textContent = (pref === 'tr' ? T.en.hintGo : T.en.ptGo) + ' →';
      hint.querySelector('button').addEventListener('click', function () {
        localStorage.setItem('ktx-lang-hint', '1'); hint.remove();
      });
      ha.addEventListener('click', function () { localStorage.setItem('ktx-lang-hint', '1'); });
      setTimeout(function () { body.appendChild(hint); }, 1200);
    }
  } catch (err) { /* storage blocked: skip the hint */ }

  /* ---- count Google Play clicks ---- */
  doc.addEventListener('click', function (e) {
    var l = e.target.closest && e.target.closest('a[href*="play.google.com"]');
    if (!l) return;
    var m = /[?&]id=([^&]+)/.exec(l.href);
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push({ event: 'play_store_click', game: m ? m[1] : '', link_page: location.pathname });
  });
})();

/* ---- DOMINION galaxy map: tap a region to reveal its houses and states ---- */
(function () {
  var map = document.querySelector('.gmap[data-idmap]');
  var dataEl = document.getElementById('gmap-data');
  if (!map || !dataEl) return;
  var D = JSON.parse(dataEl.textContent);
  var img = map.querySelector('img');
  var W = 1200, H = 540, ids = null, sel = -1, hov = -1;
  var COL = [[235,64,52],[240,170,60],[70,140,255],[60,210,140],[175,100,255],[150,155,170]];
  var cv = document.createElement('canvas'); cv.width = W; cv.height = H; cv.className = 'gmap-ov';
  map.insertBefore(cv, img.nextSibling);
  var ctx = cv.getContext('2d');
  var chips = document.createElement('div'); chips.className = 'gmap-chips'; map.appendChild(chips);
  var panel = document.createElement('div'); panel.className = 'gmap-panel'; panel.hidden = true;
  map.parentNode.insertBefore(panel, map.nextSibling);

  var src = new Image();
  src.onload = function () {
    var c = document.createElement('canvas'); c.width = W; c.height = H;
    var x = c.getContext('2d'); x.drawImage(src, 0, 0);
    var px = x.getImageData(0, 0, W, H).data;
    ids = new Int16Array(W * H);
    for (var i = 0; i < W * H; i++) ids[i] = px[i * 4] - 1;
    map.classList.add('ready');
  };
  src.src = map.getAttribute('data-idmap');

  function regionAt(e) {
    var r = map.getBoundingClientRect();
    var x = Math.floor((e.clientX - r.left) / r.width * W), y = Math.floor((e.clientY - r.top) / r.height * H);
    if (!ids || x < 0 || y < 0 || x >= W || y >= H) return -1;
    var p = ids[y * W + x];
    return p >= 0 && D.p[p] ? D.p[p].r : -1;
  }

  /* hover = true: a light preview (outline + soft tint, rest of the map untouched) */
  function paint(reg, hover) {
    ctx.clearRect(0, 0, W, H);
    if (reg < 0 || !ids) return;
    var im = ctx.createImageData(W, H), d = im.data, c = COL[reg];
    for (var y = 0; y < H; y++) for (var x = 0; x < W; x++) {
      var i = y * W + x, p = ids[i], inR = p >= 0 && D.p[p].r === reg, o = i * 4;
      if (!inR) { if (!hover) d[o + 3] = 170; continue; }
      if (hover) {
        var e2 = false;
        for (var k2 = 0; k2 < 4 && !e2; k2++) {
          var ax = x + (k2 === 0 ? 1 : k2 === 1 ? -1 : 0), ay = y + (k2 === 2 ? 1 : k2 === 3 ? -1 : 0);
          if (ax < 0 || ay < 0 || ax >= W || ay >= H) continue;
          var q2 = ids[ay * W + ax];
          if (q2 < 0 || D.p[q2].r !== reg) e2 = true;
        }
        d[o] = e2 ? c[0] : 255; d[o + 1] = e2 ? c[1] : 255; d[o + 2] = e2 ? c[2] : 255; d[o + 3] = e2 ? 230 : 22;
        continue;
      }
      var edge = false, inner = false;
      for (var k = 0; k < 4 && !edge; k++) {
        var nx = x + (k === 0 ? 1 : k === 1 ? -1 : 0), ny = y + (k === 2 ? 1 : k === 3 ? -1 : 0);
        if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue;
        var q = ids[ny * W + nx];
        if (q < 0 || D.p[q].r !== reg) edge = true; else if (q !== p) inner = true;
      }
      if (edge) { d[o] = c[0]; d[o + 1] = c[1]; d[o + 2] = c[2]; d[o + 3] = 255; }
      else if (inner) { d[o] = 255; d[o + 1] = 255; d[o + 2] = 255; d[o + 3] = 150; }
      else { d[o] = c[0]; d[o + 1] = c[1]; d[o + 2] = c[2]; d[o + 3] = 38; }
    }
    ctx.putImageData(im, 0, 0);
  }

  function select(reg) {
    sel = reg; hov = -1;
    map.classList.toggle('picked', reg >= 0);
    paint(reg, false);
    chips.innerHTML = '';
    if (reg < 0) { panel.hidden = true; return; }
    var R = D.r[reg], names = [], unnamed = 0;
    D.p.forEach(function (p) {
      if (p.r !== reg) return;
      if (p.ph) { unnamed++; return; }   /* unnamed places: no marker on the map, only counted in the list */
      var el = document.createElement('span');
      el.style.left = p.x + '%'; el.style.top = p.y + '%';
      el.className = 'chip'; el.textContent = p.n;
      if (names.indexOf(p.n) < 0) names.push(p.n);   /* e.g. two Sardes holdings: one entry in the list */
      chips.appendChild(el);
    });
    panel.style.setProperty('--rc', 'rgb(' + COL[reg].join(',') + ')');
    panel.innerHTML = '<div class="t"><b></b><button type="button" class="x" aria-label="' + D.close + '">×</button></div><p></p><ul></ul><a class="btn"></a>';
    panel.querySelector('b').textContent = R.n;
    panel.querySelector('p').textContent = R.d;
    var ul = panel.querySelector('ul');
    names.forEach(function (n) { var li = document.createElement('li'); li.textContent = n; ul.appendChild(li); });
    if (unnamed) { var li = document.createElement('li'); li.className = 'more'; li.textContent = D.unnamed.replace('{n}', unnamed); ul.appendChild(li); }
    var a = panel.querySelector('a'); a.href = R.h; a.textContent = D.more;
    panel.querySelector('.x').onclick = function () { select(-1); };
    panel.hidden = false;
  }

  map.addEventListener('click', function (e) {
    var lab = e.target.closest('a[data-r]');
    var reg = lab ? +lab.getAttribute('data-r') : regionAt(e);
    if (lab || reg >= 0) e.preventDefault();
    if (reg < 0) return;
    select(reg === sel ? -1 : reg);
  });
  map.addEventListener('mousemove', function (e) {
    var lab = e.target.closest('a[data-r]');
    var reg = lab ? +lab.getAttribute('data-r') : regionAt(e);
    map.style.cursor = reg >= 0 ? 'pointer' : '';
    if (sel < 0 && reg !== hov) { hov = reg; paint(reg, true); }
  });
  map.addEventListener('mouseleave', function () { if (sel < 0 && hov >= 0) { hov = -1; paint(-1); } });

  /* capitals: small labels next to the stars drawn in the map image */
  (D.c || []).forEach(function (c) {
    var el = document.createElement('span');
    el.className = 'gmap-cap' + (c.s ? ' story' : '');
    el.style.left = c.x + '%'; el.style.top = c.y + '%';
    el.textContent = c.n;
    if (c.t) el.title = c.t;
    map.appendChild(el);
  });
  /* region labels appear one after another when the map is ready */
  [].forEach.call(map.querySelectorAll(':scope > a[data-r]'), function (a, i) { a.style.animationDelay = (120 + i * 90) + 'ms'; });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && sel >= 0) select(-1); });
})();

/* ---- email signup: posts to a Google Form. Forms stay hidden while SIGNUP.url is empty. ---- */
(function () {
  'use strict';
  var SIGNUP = {
    url: 'https://docs.google.com/forms/d/e/1FAIpQLSdjrTF-idPrz8Xwc4UTva12LLdX4weBZOTLUNMuFfexC7h9mQ/formResponse',
    email: 'entry.1651941176',  // "Email" question
    source: 'entry.728234341'  // "Source" question: which page the sign-up came from
  };
  if (!SIGNUP.url || !window.fetch) return;
  Array.prototype.forEach.call(document.querySelectorAll('form[data-signup]'), function (f) {
    var msg = f.querySelector('.msg'), btn = f.querySelector('button');
    f.hidden = false;
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (btn.disabled) return;
      if (f.elements.website.value) return; // filled in by bots only
      var data = new URLSearchParams();
      data.append(SIGNUP.email, f.elements.email.value.trim());
      data.append(SIGNUP.source, f.getAttribute('data-signup'));
      btn.disabled = true;
      msg.textContent = '';
      // Google sends no CORS headers, so only network failures can be detected here.
      fetch(SIGNUP.url, { method: 'POST', mode: 'no-cors', body: data }).then(function () {
        f.classList.add('done');
        msg.textContent = f.getAttribute('data-ok');
      }, function () {
        btn.disabled = false;
        msg.textContent = f.getAttribute('data-err');
      });
    });
  });
})();
