# 巴勒斯坦新闻 | Palestine News

A bilingual (Chinese/English) daily news aggregator focused on Palestine coverage, built for Chinese-speaking audiences.

## What it does

- Scrapes RSS feeds from Al Jazeera, Middle East Eye, The Guardian, UN News, Electronic Intifada, and Democracy Now
- Filters for Palestine-related stories using keyword matching
- Generates a clean bilingual static HTML site
- Auto-updates daily via GitHub Actions (publishes at ~2pm Beijing time)

---

## Setup (no coding required — ~15 minutes)

### Step 1: Create a GitHub account
Go to https://github.com and sign up for a free account if you don't have one.

### Step 2: Create a new repository
1. Click the **+** button → **New repository**
2. Name it something like `palestine-news`
3. Set it to **Public**
4. Click **Create repository**

### Step 3: Upload these files
Upload the following files to your repository root:
- `scraper.py`
- `index.html` (the generated site — run scraper.py once locally to create it)
- `.github/workflows/daily-update.yml`

To upload: In your repo, click **Add file** → **Upload files**, then drag and drop.

For the `.github/workflows/` folder, you need to create it via the GitHub web editor:
1. Click **Add file** → **Create new file**
2. In the filename box, type: `.github/workflows/daily-update.yml`
3. Paste the contents of `daily-update.yml`
4. Click **Commit changes**

### Step 4: Enable GitHub Pages
1. Go to your repo → **Settings** → **Pages**
2. Under **Source**, select **Deploy from a branch**
3. Choose **main** branch, **/ (root)** folder
4. Click **Save**
5. Your site will be live at: `https://YOUR-USERNAME.github.io/palestine-news/`

### Step 5: Connect your custom domain
1. In GitHub Pages settings, enter your domain in the **Custom domain** field (e.g. `palestinenews.com`)
2. Click **Save**
3. Go to your domain registrar (GoDaddy, Namecheap, etc.) and add these DNS records:

   | Type  | Name | Value                  |
   |-------|------|------------------------|
   | A     | @    | 185.199.108.153        |
   | A     | @    | 185.199.109.153        |
   | A     | @    | 185.199.110.153        |
   | A     | @    | 185.199.111.153        |
   | CNAME | www  | YOUR-USERNAME.github.io |

DNS changes take 15 minutes to 24 hours to propagate.

---

## How the daily update works

The GitHub Actions workflow (`.github/workflows/daily-update.yml`) runs automatically every day at 06:00 UTC (2:00pm Beijing time). It:
1. Runs `scraper.py` to pull fresh stories
2. Regenerates `index.html`
3. Commits and pushes the updated file
4. GitHub Pages automatically serves the new version

You can also trigger a manual update anytime:
- Go to your repo → **Actions** tab → **Daily Palestine News Update** → **Run workflow**

---

## Customizing news sources

Edit the `FEEDS` list in `scraper.py` to add or remove sources. Any site with an RSS feed works. To find a site's RSS feed, look for an orange RSS icon, or try appending `/rss`, `/feed`, or `/rss.xml` to the domain.

## Adjusting keywords

Edit the `KEYWORDS` list in `scraper.py` to broaden or narrow what counts as Palestine-related.

## Changing update time

Edit the `cron` line in `.github/workflows/daily-update.yml`. The format is:
```
cron: 'MINUTE HOUR DAY MONTH WEEKDAY'
```
For 8am Beijing time (UTC+8 = 00:00 UTC): `'0 0 * * *'`
Use https://crontab.guru to build cron expressions.

---

## Important notes

- Some outlets block automated scraping. The scraper uses RSS feeds which are openly published and designed for aggregation.
- Content belongs to the original publishers. This site links back to all source articles.
- GitHub Pages hosting is free with no bandwidth limits for static sites.
