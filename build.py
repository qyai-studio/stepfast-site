#!/usr/bin/env python3
"""Static site generator for stepfast marketing site. Stdlib only.
Usage: python3 build.py   ->  writes ./dist/"""
import html
import json
import shutil
from pathlib import Path

import config as C
from pages import PAGES

ROOT = Path(__file__).parent
DIST = ROOT / "dist"
SHARE_IMAGE = f"{C.SITE_URL}/static/stepfast-share.jpg"
SHARE_IMAGE_ALT = "StepFast. Track steps and weight on iPhone. Fasting is optional."

NAV = [
    ("how-it-works", "/how-it-works/", "How it works"),
    ("intermittent-fasting", "/intermittent-fasting/", "Fasting"),
    ("walking-for-weight-loss", "/walking-for-weight-loss/", "Walking"),
    ("glossary", "/glossary/", "Glossary"),
    ("safety", "/safety/", "Safety"),
]


def esc(s):
    return html.escape(s, quote=True)


def url_for(slug):
    return f"{C.SITE_URL}/" + (slug + "/" if slug else "")


def jsonld(objs):
    return "".join(
        f'<script type="application/ld+json">{json.dumps(o, ensure_ascii=False)}</script>' for o in objs
    )


def org():
    return {"@type": "Organization", "@id": f"{C.SITE_URL}/#org", "name": C.PUBLISHER, "url": C.SITE_URL}


def structured_data(p):
    out = []
    if p["kind"] == "home":
        out.append({"@context": "https://schema.org", "@graph": [
            org(),
            {"@type": "WebSite", "@id": f"{C.SITE_URL}/#site", "name": C.SITE_NAME, "url": C.SITE_URL,
             "publisher": {"@id": f"{C.SITE_URL}/#org"}, "inLanguage": "en"},
            {"@type": "MobileApplication", "name": C.SITE_NAME, "operatingSystem": f"iOS {C.MIN_IOS}.0 or later",
             "applicationCategory": "HealthApplication", "downloadUrl": C.APP_STORE_URL,
             "publisher": {"@id": f"{C.SITE_URL}/#org"}, "description": p["description"]},
        ]})
    else:
        crumbs = [("Home", url_for(""))]
        parts = p["slug"].split("/")
        for i, part in enumerate(parts[:-1]):
            sub = "/".join(parts[: i + 1])
            match = next((q for q in PAGES if q["slug"] == sub), None)
            crumbs.append((match["h1"] if match else part.replace("-", " ").title(), url_for(sub) if match else None))
        crumbs.append((p["h1"], url_for(p["slug"])))
        crumbs = [c for c in crumbs if c[1]]
        out.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(crumbs)]})
        if p["kind"] == "article":
            out.append({"@context": "https://schema.org", "@type": "Article", "headline": p["h1"],
                        "description": p["description"], "mainEntityOfPage": url_for(p["slug"]),
                        "dateModified": p.get("modified", C.UPDATED),
                        "datePublished": p.get("published", C.PUBLISHED),
                        "author": {"@type": "Organization", "name": f"{C.SITE_NAME} team"},
                        "publisher": {"@type": "Organization", "name": C.PUBLISHER}})
    return jsonld(out)


def breadcrumbs(p):
    if p["kind"] == "home":
        return ""
    parts = ['<a href="/">Home</a>']
    segs = p["slug"].split("/")
    for i in range(len(segs) - 1):
        sub = "/".join(segs[: i + 1])
        match = next((q for q in PAGES if q["slug"] == sub), None)
        if match:
            parts.append(f'<a href="/{sub}/">{esc(match["h1"])}</a>')
    parts.append(esc(p["h1"]))
    return f'<nav class="crumbs" aria-label="Breadcrumb">{" › ".join(parts)}</nav>'


def header(p):
    nav_items = []
    for key, href, label in NAV:
        current = ' aria-current="page"' if p.get("nav") == key else ""
        nav_items.append(f'<a href="{href}"{current}>{label}</a>')
    links = "".join(nav_items)
    return (f'<a class="skip" href="#main">Skip to content</a><header class="site-header"><div class="wrap">'
            f'<a class="brand" href="/" aria-label="{C.SITE_NAME} home"><img src="/static/stepfast-logo.png" width="40" height="40" alt="" decoding="async">'
            f'<span>{C.SITE_NAME}</span></a><nav class="nav" aria-label="Main">{links}'
            f'<a href="{C.app_link("nav")}" rel="noopener">App Store</a></nav></div></header>')


def footer():
    contact = f' · <a href="mailto:{esc(C.CONTACT_EMAIL)}">{esc(C.CONTACT_EMAIL)}</a>' if C.CONTACT_EMAIL else ""
    return (f'<footer class="site-footer"><div class="wrap"><nav aria-label="Footer">'
            f'<a href="/how-it-works/">How it works</a><a href="/intermittent-fasting/">Intermittent fasting</a>'
            f'<a href="/weight-tracking/">Weight tracking</a>'
            f'<a href="/glossary/">Glossary</a>'
            f'<a href="/walking-for-weight-loss/">Walking</a><a href="/tools/step-goal/">Step goal planner</a>'
            f'<a href="/walking-10000-steps-weight-loss/">10,000 steps and weight loss</a>'
            f'<a href="/how-long-to-walk-for-weight-loss/">How long to walk</a>'
            f'<a href="/safety/">Safety</a><a href="{C.LEGAL_PRIVACY}">Privacy</a><a href="{C.LEGAL_TERMS}">Terms</a></nav>'
            f'<p>StepFast is published by {C.PUBLISHER}{contact}. For adults {C.MIN_AGE} and older. '
            f'StepFast is a wellness app, not a medical device. It does not give medical advice, diagnose or treat any condition. '
            f'Talk to a doctor before changing how you eat or exercise.</p>'
            f'<p>App Store is a service mark of Apple Inc.</p></div></footer>')


def render(p):
    body = p["body"]()
    canonical = url_for(p["slug"])
    if p["kind"] == "home":
        main = f'<main id="main" class="wrap">{body}</main>'
    else:
        modified = p.get("modified", C.UPDATED)
        review = ""
        if p["kind"] == "article":
            reviewer = f" · {esc(C.REVIEWER)}" if C.REVIEWER else ""
            review = (f'<p class="meta">Written by the {C.SITE_NAME} team{reviewer} · '
                      f'Updated <time datetime="{modified}">{modified}</time></p>')
        main = (f'<main id="main" class="wrap narrow">{breadcrumbs(p)}<h1>{esc(p["h1"])}</h1>{review}{body}</main>')
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p["title"])}</title>
<meta name="description" content="{esc(p["description"])}">
<link rel="canonical" href="{canonical}">
<meta name="apple-itunes-app" content="app-id={C.APP_ID}">
<meta property="og:type" content="{'article' if p['kind'] == 'article' else 'website'}">
<meta property="og:site_name" content="{C.SITE_NAME}">
<meta property="og:title" content="{esc(p["title"])}">
<meta property="og:description" content="{esc(p["description"])}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SHARE_IMAGE}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(SHARE_IMAGE_ALT)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image:alt" content="{esc(SHARE_IMAGE_ALT)}">
<meta name="theme-color" content="#f9d84b">
<link rel="icon" type="image/png" sizes="256x256" href="/static/stepfast-logo.png">
<link rel="stylesheet" href="/static/style.css">
<script async src="https://www.googletagmanager.com/gtag/js?id={C.GA_MEASUREMENT_ID}"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','{C.GA_MEASUREMENT_ID}');</script>
{structured_data(p)}
</head>
<body>
{header(p)}
{main}
{footer()}
<script src="/static/app.js" defer></script>
</body>
</html>
"""


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(ROOT / "static", DIST / "static")
    if (ROOT / "CNAME").exists():
        shutil.copy2(ROOT / "CNAME", DIST / "CNAME")
    for p in PAGES:
        out = DIST / p["slug"] / "index.html" if p["slug"] else DIST / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(p), encoding="utf-8")
    urls = "".join(
        f"<url><loc>{url_for(p['slug'])}</loc><lastmod>{p.get('modified', C.UPDATED)}</lastmod></url>" for p in PAGES
    )
    (DIST / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
        encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {C.SITE_URL}/sitemap.xml\n", encoding="utf-8")
    nf = {"slug": "404", "title": "Page not found | StepFast", "description": "This page does not exist.",
          "h1": "Page not found", "kind": "page", "nav": None,
          "body": lambda: '<p>That page does not exist. <a href="/">Go to the home page</a>.</p>'}
    page = render(nf).replace('<link rel="canonical" href="' + url_for("404") + '">', '<meta name="robots" content="noindex">')
    (DIST / "404.html").write_text(page, encoding="utf-8")
    print(f"Built {len(PAGES)} pages into {DIST}")


if __name__ == "__main__":
    main()

