# Site checks

`scripts/site_check.py <domain>` does the checks marked (script). Read its output, then do the manual ones.

## Can AI reach the site?

- **robots.txt (script).** Checks whether search and user bots are blocked from `/`, `/blog/`, `/docs/` and the pricing page. Blocking a training bot is a choice. Blocking a search or user bot means that engine cannot read those pages when it answers. Google-Extended also controls whether Gemini apps may use the site.
- **CDN or firewall (script).** Fetches the homepage as a browser and as several AI crawlers. A 403, 429 or challenge page for the crawlers only means the CDN may be blocking AI even when robots.txt allows it. The script fakes each crawler's user agent from this machine's IP, so confirm in the CDN logs before changing anything.
- **JavaScript (script).** Measures readable text in the raw HTML. Most AI crawlers do not run JavaScript.

## Can AI understand it?

- **Pricing in plain text (script).** Prices inside images or JavaScript cannot be quoted.
- **Schema (script).** Organization and SoftwareApplication or Product are the useful types.
- **Canonical (script).** Homepage and pricing page.
- **llms.txt (script).** Whether `/llms.txt` exists, and whether the URLs it lists exist and are not copies of the homepage. Hygiene, not a ranking lever.
- **Sitemap (script).** URL count, last-modified dates, newest date.
- **Unknown URLs (script).** A made-up path should not return 200 with the homepage. If it does, a crawler cannot tell a dead link from a real page.
- **llms.txt and sitemap URLs that serve the homepage (script, for llms.txt).** A page listed for AI that is not actually there.

## Crawl of key pages (script, with --crawl N)

Takes up to N pages from the sitemap, key pages first, and checks status, noindex, canonical, and almost-empty HTML.

## Manual checks

- **Dead pages AI still cites.** From `results.json`, check every cited URL on the brand's own domain.
- **Server logs.** If the user can export access logs, count AI crawler visits by page.
- **Bing.** Copilot answers from Bing's index. Check Bing Webmaster Tools and IndexNow.
- **Google.** AI Overviews and AI Mode start from Google's index. Check Search Console for the pages that matter.
- **Last updated dates.** Spot-check 3 key pages.
- **AI referrals.** chatgpt.com, perplexity.ai, gemini.google.com, copilot.microsoft.com, claude.ai.
