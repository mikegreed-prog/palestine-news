#!/usr/bin/env python3
"""
Palestine News Aggregator
Scrapes RSS feeds from major outlets, filters for Palestine-related stories,
and generates a bilingual (Chinese/English) static HTML site.

Run manually: python3 scraper.py
Auto-run: set up via GitHub Actions (see README.md)
"""

import feedparser
import requests
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from html import escape

# ─── CONFIG ───────────────────────────────────────────────────────────────────

OUTPUT_FILE = "index.html"
MAX_STORIES = 30

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; PalestineNewsAggregator/1.0)"
}

# RSS feeds to pull from
FEEDS = [
    {"name": "Al Jazeera",       "url": "https://www.aljazeera.com/xml/rss/all.xml",                              "lang": "en"},
    {"name": "Middle East Eye",  "url": "https://www.middleeasteye.net/rss",                                      "lang": "en"},
    {"name": "UN News",          "url": "https://news.un.org/feed/subscribe/en/news/region/middle-east/feed/rss.xml", "lang": "en"},
    {"name": "The Guardian",     "url": "https://www.theguardian.com/world/israelandpalestinians/rss",             "lang": "en"},
    {"name": "Democracy Now",    "url": "https://www.democracynow.org/democracynow.rss",                          "lang": "en"},
    {"name": "Electronic Intifada", "url": "https://electronicintifada.net/rss.xml",                             "lang": "en"},
]

# Keywords to filter for Palestine relevance
KEYWORDS = [
    "palestine", "palestinian", "gaza", "west bank", "rafah", "khan younis",
    "ramallah", "jenin", "hebron", "hamas", "idf", "ceasefire", "occupation",
    "settler", "annexation", "al-aqsa", "unrwa", "nakba", "intifada",
    "巴勒斯坦", "加沙", "约旦河西岸"
]

# ─── SCRAPER ──────────────────────────────────────────────────────────────────

def is_palestine_related(text):
    text_lower = text.lower()
    return any(kw in text_lower for kw in KEYWORDS)

def clean_html(raw):
    """Strip HTML tags from summary text."""
    return re.sub(r'<[^>]+>', '', raw or '').strip()

def fetch_feed(feed):
    try:
        r = requests.get(feed["url"], headers=HEADERS, timeout=15)
        r.raise_for_status()
        parsed = feedparser.parse(r.content)
        articles = []
        for entry in parsed.entries:
            title = entry.get("title", "").strip()
            summary = clean_html(entry.get("summary", entry.get("description", "")))
            link = entry.get("link", "")
            published = entry.get("published", entry.get("updated", ""))

            combined = f"{title} {summary}"
            if not is_palestine_related(combined):
                continue

            # Parse date
            try:
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    dt = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                    date_str = dt.strftime("%Y-%m-%d %H:%M UTC")
                else:
                    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

            articles.append({
                "source": feed["name"],
                "title": title,
                "summary": summary[:400] + ("..." if len(summary) > 400 else ""),
                "link": link,
                "date": date_str,
            })

        print(f"  {feed['name']}: {len(articles)} Palestine stories found")
        return articles

    except Exception as e:
        print(f"  {feed['name']}: FAILED — {e}")
        return []

def scrape_all():
    print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M')}] Starting scrape...")
    all_articles = []
    for feed in FEEDS:
        articles = fetch_feed(feed)
        all_articles.extend(articles)

    # Deduplicate by title similarity
    seen_titles = set()
    unique = []
    for a in all_articles:
        key = a["title"][:60].lower()
        if key not in seen_titles:
            seen_titles.add(key)
            unique.append(a)

    # Sort by date descending, cap at MAX_STORIES
    unique = unique[:MAX_STORIES]
    print(f"  Total unique stories: {len(unique)}")
    return unique

# ─── TRANSLATIONS (static UI strings) ────────────────────────────────────────

UI = {
    "site_name_zh":    "巴勒斯坦新闻",
    "site_name_en":    "Palestine News",
    "tagline_zh":      "每日巴以冲突最新报道",
    "tagline_en":      "Daily coverage of Palestine — aggregated from global sources",
    "source_zh":       "来源",
    "source_en":       "Source",
    "read_more_zh":    "阅读全文",
    "read_more_en":    "Read More",
    "updated_zh":      "最后更新",
    "updated_en":      "Last Updated",
    "toggle_zh":       "中文",
    "toggle_en":       "EN",
    "no_stories_zh":   "暂无最新报道，请稍后再试。",
    "no_stories_en":   "No stories found. Try again later.",
}

# ─── HTML GENERATOR ───────────────────────────────────────────────────────────

def render_card(article, idx):
    title = escape(article["title"])
    summary = escape(article["summary"])
    source = escape(article["source"])
    link = escape(article["link"])
    date = escape(article["date"])

    return f"""
    <article class="card" style="animation-delay:{idx * 0.05:.2f}s">
      <div class="card-meta">
        <span class="source-tag">{source}</span>
        <span class="date">{date}</span>
      </div>
      <h2 class="card-title">
        <a href="{link}" target="_blank" rel="noopener noreferrer">{title}</a>
      </h2>
      <p class="card-summary">{summary}</p>
      <a href="{link}" target="_blank" rel="noopener noreferrer" class="read-more">
        <span class="zh">{UI['read_more_zh']}</span>
        <span class="en">{UI['read_more_en']}</span>
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14M12 5l7 7-7 7"/></svg>
      </a>
    </article>"""

def build_site(articles):
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    cards_html = "\n".join(render_card(a, i) for i in range(len(articles)) for a in [articles[i]])

    if not articles:
        cards_html = f"""
        <div class="no-stories">
          <p class="zh">{UI['no_stories_zh']}</p>
          <p class="en">{UI['no_stories_en']}</p>
        </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="Palestine news aggregated daily for Chinese readers | 为中文读者整理的巴勒斯坦每日新闻">
  <title>{UI['site_name_zh']} | {UI['site_name_en']}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600;700&family=Noto+Sans+SC:wght@300;400;500&family=Playfair+Display:wght@700;900&family=Source+Serif+4:ital,wght@0,300;0,400;1,300&display=swap" rel="stylesheet">
  <style>
    /* ── Reset & Variables ── */
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

    :root {{
      --bg:          #0d0d0d;
      --bg2:         #141414;
      --bg3:         #1a1a1a;
      --border:      rgba(255,255,255,0.08);
      --border-hover:rgba(200,160,80,0.5);
      --gold:        #c8a050;
      --gold-light:  #e8c878;
      --text:        #e8e4dc;
      --text-muted:  #888;
      --text-dim:    #555;
      --red:         #c04040;
      --green:       #3a7a5a;
      --radius:      4px;
      --font-zh:     'Noto Serif SC', serif;
      --font-en:     'Source Serif 4', serif;
      --font-ui:     'Noto Sans SC', sans-serif;
    }}

    body {{
      background: var(--bg);
      color: var(--text);
      font-family: var(--font-zh);
      line-height: 1.7;
      min-height: 100vh;
    }}

    /* ── Language Toggle Logic ── */
    body.lang-en .zh {{ display: none; }}
    body.lang-zh .en {{ display: none; }}
    body {{ /* default zh */ }}

    /* ── Header ── */
    header {{
      background: var(--bg2);
      border-bottom: 1px solid var(--border);
      position: sticky;
      top: 0;
      z-index: 100;
      backdrop-filter: blur(12px);
    }}

    .header-inner {{
      max-width: 1100px;
      margin: 0 auto;
      padding: 0 24px;
      height: 64px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
    }}

    .logo {{
      display: flex;
      flex-direction: column;
      gap: 1px;
      text-decoration: none;
    }}

    .logo-primary {{
      font-size: 1.25rem;
      font-weight: 700;
      color: var(--gold);
      letter-spacing: 0.02em;
      line-height: 1.2;
    }}

    .logo-primary .en {{
      font-family: 'Playfair Display', serif;
      font-size: 1.1rem;
    }}

    .logo-sub {{
      font-size: 0.7rem;
      color: var(--text-muted);
      font-family: var(--font-ui);
      font-weight: 300;
      letter-spacing: 0.1em;
      text-transform: uppercase;
    }}

    /* Palestine flag bar */
    .flag-bar {{
      height: 3px;
      background: linear-gradient(to right,
        #000 0% 25%,
        #fff 25% 50%,
        #009736 50% 75%,
        #ee2a35 75% 100%);
      width: 100%;
    }}

    .header-right {{
      display: flex;
      align-items: center;
      gap: 16px;
    }}

    .lang-toggle {{
      display: flex;
      background: var(--bg3);
      border: 1px solid var(--border);
      border-radius: 20px;
      overflow: hidden;
      font-family: var(--font-ui);
      font-size: 0.75rem;
    }}

    .lang-btn {{
      padding: 5px 14px;
      cursor: pointer;
      color: var(--text-muted);
      transition: all 0.2s;
      border: none;
      background: none;
      font-family: inherit;
      font-size: inherit;
    }}

    .lang-btn.active {{
      background: var(--gold);
      color: #000;
      font-weight: 600;
    }}

    /* ── Hero Banner ── */
    .hero {{
      background: var(--bg2);
      border-bottom: 1px solid var(--border);
      padding: 48px 24px 40px;
      text-align: center;
      position: relative;
      overflow: hidden;
    }}

    .hero::before {{
      content: '';
      position: absolute;
      inset: 0;
      background: radial-gradient(ellipse 60% 80% at 50% 120%, rgba(200,160,80,0.06) 0%, transparent 70%);
      pointer-events: none;
    }}

    .hero-kicker {{
      font-family: var(--font-ui);
      font-size: 0.7rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      color: var(--red);
      margin-bottom: 12px;
    }}

    .hero-title {{
      font-size: clamp(2rem, 5vw, 3.5rem);
      font-weight: 900;
      line-height: 1.1;
      color: var(--text);
      margin-bottom: 8px;
    }}

    .hero-title .en {{
      font-family: 'Playfair Display', serif;
      font-style: italic;
    }}

    .hero-tagline {{
      font-size: 0.95rem;
      color: var(--text-muted);
      font-weight: 300;
      max-width: 540px;
      margin: 0 auto 20px;
    }}

    .hero-tagline.en {{ font-family: var(--font-en); font-style: italic; }}

    .updated-badge {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-family: var(--font-ui);
      font-size: 0.7rem;
      color: var(--text-dim);
      background: var(--bg3);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 4px 12px;
    }}

    .updated-badge::before {{
      content: '';
      width: 6px; height: 6px;
      border-radius: 50%;
      background: var(--green);
      animation: pulse 2s infinite;
    }}

    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.3; }}
    }}

    /* ── Main Grid ── */
    main {{
      max-width: 1100px;
      margin: 0 auto;
      padding: 40px 24px 80px;
    }}

    .section-label {{
      font-family: var(--font-ui);
      font-size: 0.65rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      color: var(--text-dim);
      margin-bottom: 24px;
      padding-bottom: 10px;
      border-bottom: 1px solid var(--border);
    }}

    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 1px;
      background: var(--border);
      border: 1px solid var(--border);
    }}

    /* ── Cards ── */
    .card {{
      background: var(--bg2);
      padding: 24px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      opacity: 0;
      transform: translateY(8px);
      animation: fadeUp 0.4s forwards;
      transition: background 0.2s;
    }}

    .card:hover {{
      background: var(--bg3);
    }}

    @keyframes fadeUp {{
      to {{ opacity: 1; transform: translateY(0); }}
    }}

    .card-meta {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex-wrap: wrap;
    }}

    .source-tag {{
      font-family: var(--font-ui);
      font-size: 0.65rem;
      font-weight: 500;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      color: var(--gold);
      background: rgba(200,160,80,0.1);
      border: 1px solid rgba(200,160,80,0.2);
      padding: 2px 8px;
      border-radius: 2px;
    }}

    .date {{
      font-family: var(--font-ui);
      font-size: 0.68rem;
      color: var(--text-dim);
    }}

    .card-title {{
      font-size: 1rem;
      font-weight: 600;
      line-height: 1.45;
    }}

    .card-title a {{
      color: var(--text);
      text-decoration: none;
      transition: color 0.2s;
    }}

    .card-title a:hover {{
      color: var(--gold-light);
    }}

    .card-summary {{
      font-size: 0.85rem;
      color: var(--text-muted);
      line-height: 1.65;
      font-weight: 300;
      flex: 1;
    }}

    .read-more {{
      display: inline-flex;
      align-items: center;
      gap: 5px;
      font-family: var(--font-ui);
      font-size: 0.72rem;
      color: var(--gold);
      text-decoration: none;
      font-weight: 500;
      letter-spacing: 0.05em;
      margin-top: auto;
      transition: gap 0.2s, color 0.2s;
    }}

    .read-more:hover {{
      color: var(--gold-light);
      gap: 8px;
    }}

    /* ── No stories ── */
    .no-stories {{
      grid-column: 1/-1;
      text-align: center;
      padding: 80px 24px;
      color: var(--text-muted);
      font-size: 1.1rem;
    }}

    /* ── Footer ── */
    footer {{
      border-top: 1px solid var(--border);
      padding: 32px 24px;
      text-align: center;
      font-family: var(--font-ui);
      font-size: 0.72rem;
      color: var(--text-dim);
      line-height: 2;
    }}

    footer a {{ color: var(--gold); text-decoration: none; }}
    footer a:hover {{ text-decoration: underline; }}

    /* ── Responsive ── */
    @media (max-width: 600px) {{
      .grid {{ grid-template-columns: 1fr; }}
      .hero {{ padding: 32px 16px; }}
      main {{ padding: 24px 12px 60px; }}
    }}
  </style>
</head>
<body class="lang-zh">

<div class="flag-bar"></div>

<header>
  <div class="header-inner">
    <a href="/" class="logo">
      <span class="logo-primary">
        <span class="zh">{UI['site_name_zh']}</span>
        <span class="en">{UI['site_name_en']}</span>
      </span>
      <span class="logo-sub zh">国际媒体巴以报道聚合</span>
      <span class="logo-sub en">Global Press · Palestine Coverage</span>
    </a>
    <div class="header-right">
      <div class="lang-toggle">
        <button class="lang-btn active" id="btn-zh" onclick="setLang('zh')">中文</button>
        <button class="lang-btn" id="btn-en" onclick="setLang('en')">EN</button>
      </div>
    </div>
  </div>
</header>

<section class="hero">
  <p class="hero-kicker zh">每日更新</p>
  <p class="hero-kicker en">Updated Daily</p>
  <h1 class="hero-title">
    <span class="zh">{UI['site_name_zh']}</span>
    <span class="en">{UI['site_name_en']}</span>
  </h1>
  <p class="hero-tagline zh">{UI['tagline_zh']}</p>
  <p class="hero-tagline en">{UI['tagline_en']}</p>
  <span class="updated-badge">
    <span class="zh">{UI['updated_zh']}：{now_utc}</span>
    <span class="en">{UI['updated_en']}: {now_utc}</span>
  </span>
</section>

<main>
  <p class="section-label">
    <span class="zh">最新报道 — 共 {len(articles)} 篇</span>
    <span class="en">Latest Stories — {len(articles)} articles</span>
  </p>
  <div class="grid">
    {cards_html}
  </div>
</main>

<footer>
  <p>
    <span class="zh">本站内容来自国际新闻媒体，仅作聚合展示，不代表本站立场。</span>
    <span class="en">Content aggregated from international news sources. All rights belong to respective publishers.</span>
  </p>
  <p style="margin-top:8px">
    <span class="zh">来源：</span>
    <span class="en">Sources: </span>
    Al Jazeera · Middle East Eye · The Guardian · UN News · Electronic Intifada · Democracy Now
  </p>
</footer>

<script>
  function setLang(lang) {{
    document.body.className = 'lang-' + lang;
    document.getElementById('btn-zh').classList.toggle('active', lang === 'zh');
    document.getElementById('btn-en').classList.toggle('active', lang === 'en');
    localStorage.setItem('lang', lang);
  }}
  // Restore preference
  const saved = localStorage.getItem('lang');
  if (saved) setLang(saved);
</script>

</body>
</html>"""
    return html

# ─── MAIN ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    articles = scrape_all()
    html = build_site(articles)

    out = Path(OUTPUT_FILE)
    out.write_text(html, encoding="utf-8")
    print(f"\n✓ Site written to {OUTPUT_FILE} ({len(html):,} bytes)")
    print(f"  Open in browser: file://{out.resolve()}")
