"""Apply the shared nav, footer, head extras and banner upgrades to every KTX site page. Idempotent.
Run from the repo root: python -I _tools/layout.py .  Add new pages to PAGES first. Jekyll does not publish _tools/."""
import re, sys, pathlib

ROOT = pathlib.Path(sys.argv[1])
EMAIL = "techzagros@gmail.com"

def play(pkg, campaign):
    return ("https://play.google.com/store/apps/details?id=com.ktxtechnology." + pkg +
            "&amp;utm_source=ktxgames.com&amp;utm_medium=website&amp;utm_campaign=" + campaign +
            "&amp;referrer=utm_source%3Dktxgames.com%26utm_medium%3Dwebsite%26utm_campaign%3D" + campaign)

SPRITE = ('<svg class="sr" aria-hidden="true" focusable="false"><defs>'
  '<symbol id="i-play" viewBox="0 0 24 24"><path d="M6 3.6v16.8a1 1 0 0 0 1.5.9l14-8.4a1 1 0 0 0 0-1.8l-14-8.4A1 1 0 0 0 6 3.6z"/></symbol>'
  '<symbol id="i-yt" viewBox="0 0 24 24"><path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.7 15.1V8.9l5.8 3.1z"/></symbol>'
  '<symbol id="i-ig" viewBox="0 0 24 24"><path fill-rule="evenodd" d="M7 2h10a5 5 0 0 1 5 5v10a5 5 0 0 1-5 5H7a5 5 0 0 1-5-5V7a5 5 0 0 1 5-5zm0 2a3 3 0 0 0-3 3v10a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3V7a3 3 0 0 0-3-3zm5 3.5a4.5 4.5 0 1 1 0 9 4.5 4.5 0 0 1 0-9zm0 2a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zm5.3-4a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4z"/></symbol>'
  '<symbol id="i-tt" viewBox="0 0 24 24"><path d="M16.6 2h-3.4v13.4a2.9 2.9 0 1 1-2.9-2.9c.3 0 .6 0 .9.1V9.1a6.3 6.3 0 1 0 5.4 6.3V8.6a8 8 0 0 0 4.4 1.4V6.6a4.5 4.5 0 0 1-4.4-4.6z"/></symbol>'
  '<symbol id="i-wt" viewBox="0 0 24 24"><path d="M4 3h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-7.5L7 21v-4H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1zm3 4.5v2h10v-2zm0 4v2h7v-2z"/></symbol>'
  '<symbol id="i-mail" viewBox="0 0 24 24"><path d="M3 5h18a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1zm1 2.4V17h16V7.4l-8 5.3zM5.6 7 12 11.2 18.4 7z"/></symbol>'
  '</defs></svg>')

L = {
  "en": dict(home="/", mk="/mythkeepers/", dc="/dark-crawler/", news="News", press="Press", menu="Menu",
             blurb="An independent studio making free games for Android, and the DOMINION universe.",
             games="Games", studio="Studio", legal="Legal", guide="Mythkeepers guide", guideurl="/mythkeepers/guide/", newsl="News", pressl="Press kit",
             contact="Contact", priv="Privacy (Dark Crawler)", delete="Delete account (SubTracker)", rights="All rights reserved."),
  "tr": dict(home="/tr/", mk="/tr/mythkeepers/", dc="/tr/dark-crawler/", news="Haberler", press="Basın", menu="Menü",
             blurb="Android için ücretsiz oyunlar ve DOMINION evrenini yapan bağımsız bir oyun stüdyosu.",
             games="Oyunlar", studio="Stüdyo", legal="Yasal", guide="Mythkeepers rehberi", guideurl="/tr/mythkeepers/rehber/", newsl="Haberler", pressl="Basın kiti",
             contact="İletişim", priv="Gizlilik (Dark Crawler)", delete="Hesap silme (SubTracker)", rights="Tüm hakları saklıdır."),
  "pt": dict(home="/", mk="/pt/mythkeepers/", dc="/dark-crawler/", news="Notícias", press="Imprensa", menu="Menu",
             blurb="Um estúdio independente de jogos gratuitos para Android e do universo DOMINION.",
             games="Jogos", studio="Estúdio", legal="Legal", guide="Guia de Mythkeepers (EN)", guideurl="/mythkeepers/guide/", newsl="Notícias", pressl="Kit de imprensa",
             contact="Contato", priv="Privacidade (Dark Crawler)", delete="Excluir conta (SubTracker)", rights="Todos os direitos reservados."),
}

def nav(lang, cur, alts):
    s = L[lang]
    def a(key, href, label):
        c = ' aria-current="page"' if key == cur else ''
        return f'<a href="{href}"{c}>{label}</a>'
    langs = []
    for code in ("en", "tr", "pt"):
        if code not in alts:
            continue
        c = ' aria-current="true"' if code == lang else ''
        hl = {"en": "en", "tr": "tr", "pt": "pt-BR"}[code]
        langs.append(f'<a href="{alts[code]}" hreflang="{hl}" lang="{hl}"{c}>{code.upper()}</a>')
    return ('<nav class="site-nav" aria-label="Main">\n  <div class="wrap">\n'
            f'    <a class="brand" href="{s["home"]}"><img src="/img/ktx_logo.png" alt="" width="32" height="32">KTX GAMES</a>\n'
            f'    <button class="menu-btn" type="button" aria-label="{s["menu"]}" aria-expanded="false"><span></span><span></span><span></span></button>\n'
            '    <div class="links">\n      '
            + "\n      ".join([a("mk", s["mk"], "Mythkeepers"), a("dc", s["dc"], "Dark Crawler"),
                                a("dom", "/dominion/", "DOMINION"), a("news", "/news/", s["news"]),
                                a("press", "/press/", s["press"])])
            + '\n      <span class="lang">' + "".join(langs) + '</span>\n    </div>\n  </div>\n</nav>')

def footer(lang, alts):
    s = L[lang]
    langs = " · ".join(f'<a href="{alts[c]}" hreflang="{c}">{n}</a>' for c, n in (("en", "English"), ("tr", "Türkçe"), ("pt", "Português")) if c in alts)
    return ('<footer class="site-foot">\n' + SPRITE + '\n  <div class="wrap foot-grid">\n'
      f'    <div><a class="brand" href="{s["home"]}"><img src="/img/ktx_logo.png" alt="" width="32" height="32">KTX GAMES</a>\n'
      f'      <p>{s["blurb"]}</p>\n'
      '      <div class="icons">'
      '<a href="https://www.youtube.com/@ktxgamesstudio" target="_blank" rel="noopener" aria-label="YouTube"><svg aria-hidden="true"><use href="#i-yt"/></svg></a>'
      '<a href="https://www.instagram.com/ktxgamesofficial/" target="_blank" rel="noopener" aria-label="Instagram"><svg aria-hidden="true"><use href="#i-ig"/></svg></a>'
      '<a href="https://www.tiktok.com/@dominion.galactic" target="_blank" rel="noopener" aria-label="TikTok"><svg aria-hidden="true"><use href="#i-tt"/></svg></a>'
      '<a href="https://www.webtoons.com/en/canvas/dominion-galactic-realms/list?title_no=1188174" target="_blank" rel="noopener" aria-label="WEBTOON"><svg aria-hidden="true"><use href="#i-wt"/></svg></a>'
      f'<a href="mailto:{EMAIL}" aria-label="E-mail"><svg aria-hidden="true"><use href="#i-mail"/></svg></a>'
      '</div></div>\n'
      f'    <div><h4>{s["games"]}</h4><a href="{s["mk"]}">Mythkeepers</a><a href="{s["guideurl"]}">{s["guide"]}</a><a href="{s["dc"]}">Dark Crawler</a><a href="/dominion/">DOMINION</a><a href="/subtracker/">SubTracker</a></div>\n'
      f'    <div><h4>{s["studio"]}</h4><a href="/news/">{s["newsl"]}</a><a href="/press/">{s["pressl"]}</a><a href="mailto:{EMAIL}">{EMAIL}</a></div>\n'
      f'    <div><h4>{s["legal"]}</h4><a href="/privacy-policy-darkcrawler.html">{s["priv"]}</a><a href="/delete-account.html">{s["delete"]}</a></div>\n'
      '  </div>\n'
      f'  <div class="wrap foot-bottom"><span>© 2026 KTX Games. {s["rights"]}</span><span>{langs}</span></div>\n'
      '</footer>')

HEAD = ('<meta name="theme-color" content="#08080b">\n'
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700&amp;display=swap">\n'
        '<script src="/js/site.js" defer></script>\n')

EN_TR = {"en": "/", "tr": "/tr/"}
PAGES = {
  "index.html":                       ("en", None,   {"en": "/", "tr": "/tr/"}, "home"),
  "tr/index.html":                    ("tr", None,   {"en": "/", "tr": "/tr/"}, "home_tr"),
  "mythkeepers/index.html":           ("en", "mk",   {"en": "/mythkeepers/", "tr": "/tr/mythkeepers/", "pt": "/pt/mythkeepers/"}, None),
  "tr/mythkeepers/index.html":        ("tr", "mk",   {"en": "/mythkeepers/", "tr": "/tr/mythkeepers/", "pt": "/pt/mythkeepers/"}, None),
  "pt/mythkeepers/index.html":        ("pt", "mk",   {"en": "/mythkeepers/", "tr": "/tr/mythkeepers/", "pt": "/pt/mythkeepers/"}, None),
  "mythkeepers/guide/index.html":     ("en", "mk",   {"en": "/mythkeepers/guide/", "tr": "/tr/mythkeepers/rehber/"}, None),
  "tr/mythkeepers/rehber/index.html": ("tr", "mk",   {"en": "/mythkeepers/guide/", "tr": "/tr/mythkeepers/rehber/"}, None),
  "dark-crawler/index.html":          ("en", "dc",   {"en": "/dark-crawler/", "tr": "/tr/dark-crawler/"}, None),
  "tr/dark-crawler/index.html":       ("tr", "dc",   {"en": "/dark-crawler/", "tr": "/tr/dark-crawler/"}, None),
  "dominion/index.html":              ("en", "dom",  EN_TR, None),
  "dominion/worlds/index.html":       ("en", "dom",  {"en": "/dominion/worlds/", "tr": "/tr/dominion/evren/"}, None),
  "tr/dominion/evren/index.html":     ("tr", "dom",  {"en": "/dominion/worlds/", "tr": "/tr/dominion/evren/"}, None),
  "news/index.html":                  ("en", "news", EN_TR, None),
  "news/mythkeepers-0-9-10-dragon-opening.html": ("en", "news", EN_TR, None),
  "press/index.html":                 ("en", "press", EN_TR, None),
  "subtracker/index.html":            ("en", None,   EN_TR, None),
  "404.html":                         ("en", None,   EN_TR, None),
}

DC_BANNER_VIDEO = ('<video data-auto muted loop playsinline preload="none" poster="/media/dc_wide.jpg" aria-hidden="true">'
                   '<source src="/media/dc_wide.mp4" type="video/mp4"></video>')

for rel, (lang, cur, alts, campaign) in PAGES.items():
    p = ROOT / rel
    h = p.read_text(encoding="utf-8")
    n0 = h
    # nav: first <nav>...</nav> (old plain nav or our own)
    h, k = re.subn(r'<nav(?: class="site-nav"[^>]*)?>.*?</nav>', lambda m: nav(lang, cur, alts), h, count=1, flags=re.S)
    assert k == 1, rel + ": nav"
    h, k = re.subn(r'<footer(?: class="site-foot")?>.*?</footer>', lambda m: footer(lang, alts), h, count=1, flags=re.S)
    if k == 0:
        h = h.replace('</body>', footer(lang, alts) + '\n</body>', 1)
    # head extras once
    if '/js/site.js' not in h:
        h = h.replace('<link rel="stylesheet" href="/css/site.css">', HEAD + '<link rel="stylesheet" href="/css/site.css">', 1)
        assert '/js/site.js' in h, rel + ": head"
    h = re.sub(r'<meta name="theme-color"[^>]*>\n(?=.*<meta name="theme-color")', '', h, flags=re.S)  # keep one
    # language hint targets on English pages
    if lang == "en":
        attrs = ""
        if "tr" in alts and alts["tr"] not in ("/tr/",) or rel == "index.html":
            attrs += f' data-tr="{alts["tr"]}"'
        if "pt" in alts:
            attrs += f' data-pt="{alts["pt"]}"'
        h = re.sub(r'<html lang="en"[^>]*>', f'<html lang="en"{attrs}>', h, count=1)
    # play links on the home pages
    if campaign:
        h = h.replace('href="PLAY_MK"', 'href="' + play("mythkeepers", campaign) + '"')
        h = h.replace('href="PLAY_DC"', 'href="' + play("darkcrawler", campaign) + '"')
    # banners: slow zoom on image banners, warship clip on Dark Crawler
    if rel.endswith("dark-crawler/index.html"):
        h = re.sub(r'(<div class="banner"[^>]*>)(</div>)', lambda m: m.group(1) + DC_BANNER_VIDEO + m.group(2), h, count=1) if 'dc_wide.mp4' not in h else h
    else:
        h = h.replace('<div class="banner" ', '<div class="banner kb" ', 1)
    if h != n0:
        p.write_text(h, encoding="utf-8", newline="\n")
        print("updated", rel)
    else:
        print("same   ", rel)

# contact address everywhere it is shown
for rel in ("press/index.html", "privacy-policy-darkcrawler.html", "privacy-policy-monstermergepals.html", "delete-account.html"):
    p = ROOT / rel
    h = p.read_text(encoding="utf-8")
    h2 = h.replace("contact.firatkaya@gmail.com", EMAIL).replace("kayafrat99@gmail.com", EMAIL)
    if h2 != h:
        p.write_text(h2, encoding="utf-8", newline="\n")
        print("email  ", rel)
