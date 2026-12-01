# AI News Daily

A static, SEO-oriented AI news site with scheduled RSS aggregation and optional AI summaries.

## What is included
- Responsive news homepage, search and topic filters
- RSS ingestion from AI/technology publishers
- Original-source links and publication dates
- Optional Gemini-generated neutral summaries
- GitHub Actions scheduled refresh every two hours
- Cloudflare Pages-compatible static output
- Basic metadata, canonical URL placeholder, robots.txt and sitemap.xml

## Important publishing notes
This is an automated news aggregator, not an independent fact-checking newsroom. RSS items are sourced from publishers and primary sources, but automated collection does not prove every claim. Keep the source links visible, review licensing/terms for each feed, and add human editorial review for sensitive or consequential claims. Do not copy full articles or images.

## Deploy (free-tier setup)
1. Create a GitHub repository named `ai-news-daily`.
2. Upload all files in this project to the repository's `main` branch.
3. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret**.
   - Name: `GEMINI_API_KEY`
   - Value: your own Gemini API key. This is optional; without it, the site uses short RSS descriptions.
4. In Cloudflare, open **Workers & Pages → Create → Pages → Connect to Git**.
5. Select the `ai-news-daily` repository.
6. Framework preset: **None**. Build command: leave blank. Build output directory: `/` (or `.` if required by the interface).
7. Deploy. Cloudflare will provide a `*.pages.dev` address.
8. Replace `YOUR-SITE.pages.dev` in `index.html`, `robots.txt`, and `sitemap.xml` with the real Pages hostname. Replace `YOUR-DOMAIN.com` in the contact link if desired.
9. Commit the changes.

## Run the news updater manually
Requires Python 3.10+:
```bash
python scripts/update_news.py
```
Optional: set `GEMINI_API_KEY` in the environment for AI summaries.

## How the schedule works
GitHub Actions runs every two hours at minute 17 (GitHub's scheduled workflows can be delayed and are not guaranteed to run at an exact minute). You can also run it from **Actions → Update AI news → Run workflow**.

## SEO next steps
- Verify the site in Google Search Console and submit `/sitemap.xml`.
- Use the real domain in canonical and Open Graph URLs.
- Add an editorial/about page, contact details, corrections policy and privacy policy before monetization.
- Add article-specific pages only when you have original, useful editorial content. This starter intentionally avoids generating hundreds of thin duplicate pages.
- Monitor index coverage, page experience and search queries in Search Console.

## GitHub username
The intended GitHub account name supplied by the site owner is `markbabyname123`. This project does not log in to GitHub or use account passwords. Never put passwords, access tokens or API keys in source files.
