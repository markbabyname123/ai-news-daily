#!/usr/bin/env python3
"""Build /archive pages and refresh sitemap/robots from stored daily snapshots.
Keeps prior days in data/archive/ so they are not lost when news.json rolls forward.
"""
from __future__ import annotations
import json, re, hashlib
from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = "ainewsdailyusa.com"
ORIGIN = f"https://{HOST}"
THIN_MIN = 8  # archive days with fewer stories are noindexed and left out of the sitemap
KEY_FILE = ROOT / "data" / "indexnow.key"

def esc(s):
    return escape(str(s or ""), quote=True)

def fmt_long(d: str) -> str:
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%B %-d, %Y")
    except Exception:
        return d

def write_page(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html if html.endswith("\n") else html + "\n", encoding="utf-8")

def shell(title, desc, path, body, robots="index,follow"):
    canon = ORIGIN + path
    header = """<header class="site-header">
  <a class="brand" href="/" aria-label="AI News Daily home"><span class="brand-mark">AI</span><span>AI News <b>Daily</b></span></a>
  <nav><a href="/#latest">Latest News</a><a href="/archive/">Archive</a><a href="/blog/">Blog</a><a href="/#topics">Topics</a><a href="/#about">About</a></nav>
</header>
"""
    footer = """<footer><a class="brand" href="/"><span class="brand-mark">AI</span><span>AI News <b>Daily</b></span></a><span>News summaries link to original sources.</span></footer>
"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{esc(canon)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{esc(canon)}">
  <link rel="stylesheet" href="/styles.css">
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-N5K8QBKHQ1"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-N5K8QBKHQ1');</script>
</head>
<body>
{header}
<main id="main">
{body}
</main>
{footer}
</body>
</html>
"""

def main():
    news_path = ROOT / "data" / "news.json"
    articles = []
    if news_path.exists():
        news = json.loads(news_path.read_text(encoding="utf-8"))
        articles = news.get("articles") or []
    arch_dir = ROOT / "data" / "archive"
    arch_dir.mkdir(parents=True, exist_ok=True)
    by = defaultdict(list)
    for p in arch_dir.glob("*.json"):
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", p.name):
            continue
        try:
            old = json.loads(p.read_text(encoding="utf-8"))
            recs = old if isinstance(old, list) else old.get("articles") or []
            for it in recs:
                if it.get("id"):
                    by[p.stem].append(it)
        except Exception:
            pass
    for it in articles:
        pub = it.get("published_at") or ""
        d = str(pub)[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d):
            continue
        ids = {x.get("id") for x in by[d]}
        if it.get("id") not in ids:
            by[d].append(it)
    for d, recs in by.items():
        recs.sort(key=lambda x: x.get("published_at") or "", reverse=True)
        (arch_dir / f"{d}.json").write_text(
            json.dumps({"date": d, "articles": recs}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    urls = ["/", "/archive/"]
    lis = []
    for d in sorted(by, reverse=True):
        lis.append(f'<li><a href="/archive/{d}/">{esc(fmt_long(d))}</a> — {len(by[d])} stor{"ies" if len(by[d]) != 1 else "y"}</li>')
        if len(by[d]) >= THIN_MIN:
            urls.append(f"/archive/{d}/")
    body = (
        '<section class="section"><div class="section-heading"><div><div class="eyebrow">PAST EDITIONS</div>'
        "<h1>Daily archive</h1></div></div>"
        f"<p>Each page lists AI news items collected for that date, with a link back to the original publisher. {sum(len(v) for v in by.values())} stored items across {len(by)} days. Summaries may contain errors; consult the original source.</p>"
        f'<ul class="archive-list">{"".join(lis)}</ul></section>'
    )
    write_page(ROOT / "archive/index.html", shell(
        "Daily archive · AI News Daily",
        "Past daily editions of AI News Daily, with source-linked stories collected on each date.",
        "/archive/", body))
    for d, recs in by.items():
        cards = []
        for it in recs:
            url = it.get("url") or ""
            cards.append(
                '<article class="news-card">'
                f'<div class="card-top"><span class="tag">{esc(it.get("category") or "AI News")}</span>'
                f'<time class="date">{esc(it.get("date_label") or d)}</time></div>'
                f"<h3>{esc(it.get("title"))}</h3>"
                f"<p>{esc(it.get("summary") or "")}</p>"
                f'<div class="card-bottom"><span>{esc(it.get("source") or "Original source")}</span>'
                f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">Read source ↗</a></div></article>'
            )
        body = (
            '<section class="section"><p><a href="/archive/">Archive</a></p>'
            f'<div class="section-heading"><div><div class="eyebrow">EDITION</div><h1>AI news for {esc(fmt_long(d))}</h1></div></div>'
            f"<p>{len(recs)} source-linked stor{"ies" if len(recs) != 1 else "y"} collected for {esc(fmt_long(d))}. Summaries may contain errors; consult the original source.</p>"
            f'<div class="news-grid">{"".join(cards)}</div></section>'
        )
        write_page(ROOT / f"archive/{d}/index.html", shell(
            f"AI news for {fmt_long(d)} · AI News Daily",
            f"Source-linked AI news items collected for {fmt_long(d)}.",
            f"/archive/{d}/", body,
            robots="index,follow" if len(recs) >= THIN_MIN else "noindex,follow"))
    # robots + sitemap
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n", encoding="utf-8"
    )
    # Static blog pages (/blog/ and /blog/<slug>/) live outside the archive build; keep them in the sitemap.
    blog_urls = []
    blog_dir = ROOT / "blog"
    if (blog_dir / "index.html").exists():
        blog_urls.append("/blog/")
        for d in sorted(blog_dir.iterdir()):
            if d.is_dir() and (d / "index.html").exists():
                blog_urls.append(f"/blog/{d.name}/")
    urls[1:1] = blog_urls
    lastmod = datetime.utcnow().strftime("%Y-%m-%d")
    def lm(u):
        m = re.fullmatch(r"/archive/(\d{4}-\d{2}-\d{2})/", u)
        if m:
            return m.group(1)
        if u.startswith("/blog/") and u != "/blog/":
            f = ROOT / u.strip("/") / "index.html"
            mm = re.search(r'"dateModified":"(\d{4}-\d{2}-\d{2})"', f.read_text(encoding="utf-8")) if f.exists() else None
            return mm.group(1) if mm else lastmod
        return lastmod
    entries = "\n".join(
        f"<url><loc>{ORIGIN}{u}</loc><lastmod>{lm(u)}</lastmod></url>" for u in urls
    )
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + entries + "\n</urlset>\n",
        encoding="utf-8",
    )
    if KEY_FILE.exists():
        key = KEY_FILE.read_text(encoding="utf-8").strip()
        if key:
            (ROOT / f"{key}.txt").write_text(key + "\n", encoding="utf-8")
            (ROOT / "static").mkdir(exist_ok=True)
            (ROOT / "static" / f"{key}.txt").write_text(key + "\n", encoding="utf-8")
    # homepage: server-render the latest stories so crawlers see real content (app.js still takes over for search/filter)
    idx0 = ROOT / "index.html"
    if idx0.exists() and articles:
        h = idx0.read_text(encoding="utf-8")
        cards = []
        for it in articles[:30]:
            cards.append(
                '<article class="news-card">'
                f'<div class="card-top"><span class="tag">{esc(it.get("category") or "AI News")}</span>'
                f'<time class="date">{esc(it.get("date_label") or "Recent")}</time></div>'
                f'<h3>{esc(it.get("title"))}</h3>'
                f'<p>{esc(it.get("summary") or "Read the original source for details and context.")}</p>'
                f'<div class="card-bottom"><span>{esc(it.get("source") or "Original source")}</span>'
                f'<a href="{esc(it.get("url"))}" target="_blank" rel="noopener noreferrer">Read source ↗</a></div></article>'
            )
        blk = "<!--NEWS-START-->" + "".join(cards) + "<!--NEWS-END-->"
        h2 = re.sub(r"<!--NEWS-START-->.*?<!--NEWS-END-->", lambda m: blk, h, flags=re.S)
        upd = news.get("updated_at") if news_path.exists() else None
        if upd:
            try:
                ds = datetime.fromisoformat(upd.replace("Z", "+00:00")).strftime("%b %-d, %Y")
                h2 = re.sub(r'(<div class="updated" id="updated">).*?(</div>)', lambda m: m.group(1) + "Last updated " + ds + m.group(2), h2, count=1, flags=re.S)
            except Exception:
                pass
        if h2 != h:
            idx0.write_text(h2, encoding="utf-8")
    # homepage archive nav
    idx = ROOT / "index.html"
    if idx.exists():
        t = idx.read_text(encoding="utf-8")
        needle = '<a href="#latest">Latest News</a>'
        insert = '<a href="#latest">Latest News</a><a href="/archive/">Archive</a>'
        if '<a href="/archive/">Archive</a>' not in t and needle in t:
            idx.write_text(t.replace(needle, insert, 1), encoding="utf-8")
    print(f"Wrote {len(by)} daily archive pages and sitemap with {len(urls)} URLs")

if __name__ == "__main__":
    main()
