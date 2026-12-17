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
