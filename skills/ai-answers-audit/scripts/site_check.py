#!/usr/bin/env python3
"""Technical checks for whether AI engines can read a site. Standard library only.

Usage:
  python3 site_check.py example.com --crawl 40 --out aeo/site-check.json
"""
from __future__ import annotations

import argparse
import json
import re
import ssl
import sys
import urllib.error
import urllib.request
import zlib
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

BROWSER_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)

ROBOTS_TOKENS = {
    "OAI-SearchBot": "search",
    "ChatGPT-User": "search",
    "GPTBot": "training",
    "PerplexityBot": "search",
    "Perplexity-User": "search",
    "Claude-SearchBot": "search",
    "Claude-User": "search",
    "ClaudeBot": "training",
    "Googlebot": "search",
    "Google-Extended": "grounding",
    "Bingbot": "search",
    "DuckAssistBot": "search",
    "MistralAI-User": "search",
    "Meta-ExternalAgent": "training",
    "Amazonbot": "training",
    "Applebot-Extended": "training",
}

CRAWLER_UAS = {
    "OAI-SearchBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot",
    "ChatGPT-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ChatGPT-User/1.0; +https://openai.com/bot",
    "GPTBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.1; +https://openai.com/gptbot",
    "PerplexityBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
    "Perplexity-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Perplexity-User/1.0; +https://perplexity.ai/perplexity-user)",
    "ClaudeBot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "Claude-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Claude-User/1.0; +Claude-User@anthropic.com)",
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm) Chrome/116.0.1938.76 Safari/537.36",
    "Meta-ExternalAgent": "meta-externalagent/1.1 (+https://developers.facebook.com/docs/sharing/webmasters/crawler)",
    "Amazonbot": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; Amazonbot/0.1; +https://developer.amazon.com/support/amazonbot) Chrome/119.0.6045.214 Safari/537.36",
    "DuckAssistBot": "DuckAssistBot/1.2; (+http://duckduckgo.com/duckassistbot.html)",
    "MistralAI-User": "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; MistralAI-User/1.0; +https://docs.mistral.ai/robots)",
}

CDN_CAVEAT = (
    "The CDN test sends each crawler's user agent from this machine's IP. "
    "CDNs often verify real bots by IP, so a block here can be wrong both ways. "
    "Confirm in the CDN bot settings or server logs before changing anything."
)

KEY_PAGE = re.compile(
    r"/(pricing|plans?|blogs?|articles|resources|learn|docs?|documentation|guides?|"
    r"compare|comparisons?|vs|alternatives?|products?|features?|solutions?|platform|"
    r"integrations?|use-cases?|customers?)(/|$|-)|-vs-|-alternatives?(/|$)"
)
BOILERPLATE = re.compile(
    r"/(terms|tos|privacy|legal|cookies?|careers|jobs|security|trust|our-team|team|"
    r"about|about-us|company|imprint|impressum|gdpr|dpa|accessibility|press|brand|contact)(/|$|[-.])"
)
UNKNOWN_PATH = "/this-page-should-not-exist-ai-answers-audit"
CTX = ssl.create_default_context()


def fetch(url, ua=BROWSER_UA, limit=5_000_000, tries=2):
    for _ in range(tries):
        result = _fetch_once(url, ua, limit)
        if result[0] is not None:
            return result
    return result


def _fetch_once(url, ua, limit):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "*/*", "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(req, timeout=20, context=CTX) as resp:
            body = resp.read(limit)
            if resp.headers.get("Content-Encoding") == "gzip" or body[:2] == b"\x1f\x8b":
                try:
                    body = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(body)
                except Exception:
                    pass
            return resp.status, dict(resp.headers), body.decode("utf-8", "replace"), resp.geturl()
    except urllib.error.HTTPError as err:
        body = err.read(200_000).decode("utf-8", "replace") if err.fp else ""
        return err.code, dict(err.headers or {}), body, url
    except Exception as err:
        return None, {}, f"ERROR: {err}", url


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.text, self.skip, self.jsonld = [], 0, []
        self.canonical, self.robots, self.title, self.description = None, "", "", ""
        self._in_ld, self._ld_buf, self._in_title = False, [], False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "noscript", "svg", "template"):
            self.skip += 1
            if tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
                self._in_ld, self._ld_buf = True, []
        if tag == "title":
            self._in_title = True
        if tag == "link" and (attrs.get("rel") or "").lower() == "canonical":
            self.canonical = attrs.get("href")
        if tag == "meta":
            name = (attrs.get("name") or "").lower()
            if name in ("robots", "googlebot"):
                self.robots += " " + (attrs.get("content") or "").lower()
            if name == "description":
                self.description = attrs.get("content") or ""

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "template"):
            self.skip = max(0, self.skip - 1)
            if tag == "script" and self._in_ld:
                self.jsonld.append("".join(self._ld_buf))
                self._in_ld = False
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_ld:
            self._ld_buf.append(data)
        elif self._in_title:
            self.title += data
        elif not self.skip:
            self.text.append(data)


def parse_html(html):
    parser = PageParser()
    try:
        parser.feed(html)
    except Exception:
        pass
    text = re.sub(r"\s+", " ", " ".join(parser.text)).strip()
    types = set()
    for blob in parser.jsonld:
        try:
            data = json.loads(blob)
        except Exception:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                kind = item.get("@type")
                if isinstance(kind, list):
                    types.update(map(str, kind))
                elif kind:
                    types.add(str(kind))
                stack.extend(v for v in item.values() if isinstance(v, (dict, list)))
    return {
        "text": text,
        "schema_types": sorted(types),
        "canonical": parser.canonical,
        "robots": parser.robots,
        "title": parser.title.strip(),
        "description": parser.description.strip(),
    }


def norm(url):
    url = (url or "").split("#")[0].split("?")[0].rstrip("/").lower()
    return re.sub(r"^https?://(www\.)?", "", url)


def crawl_order(urls):
    tiers = ([], [], [])
    for url in sorted(urls, key=lambda u: (urlparse(u).path.rstrip("/").count("/"), len(u))):
        path = urlparse(url).path.lower()
        tiers[2 if BOILERPLATE.search(path) else 0 if KEY_PAGE.search(path) else 1].append(url)
    ordered = []
    for tier in tiers:
        sections = {}
        for url in tier:
            sections.setdefault((urlparse(url).path.strip("/").split("/") or [""])[0], []).append(url)
        queues = list(sections.values())
        while queues:
            ordered += [q.pop(0) for q in queues]
            queues = [q for q in queues if q]
    return ordered


def crawl(urls, limit):
    urls = list(dict.fromkeys(urls))
    picked = (urls[:2] + crawl_order(urls[2:]))[:limit]
    rows, problems, unreachable = [], [], []
    for url in picked:
        status, headers, html, final = fetch(url)
        if status is None:
            unreachable.append(f"{url}: {html.removeprefix('ERROR: ')}")
            rows.append({"url": url, "status": None, "error": html})
            continue
        headers = {k.lower(): v for k, v in headers.items()}
        meta = parse_html(html) if status == 200 else {"text": "", "canonical": None, "robots": "", "title": ""}
        noindex = "noindex" in meta["robots"] or "noindex" in (headers.get("x-robots-tag") or "").lower()
        rows.append({
            "url": url,
            "status": status,
            "text_chars": len(meta["text"]),
            "canonical": meta["canonical"],
            "title": meta["title"],
            "noindex": noindex,
        })
        if status != 200:
            problems.append(f"{url} returned {status}.")
            continue
        if noindex:
            problems.append(f"{url} has a noindex tag.")
        if not meta["canonical"]:
            problems.append(f"{url} has no canonical tag.")
        elif norm(urljoin(final, meta["canonical"])) != norm(final):
            problems.append(f"{url} has a canonical pointing to a different page ({meta['canonical']}).")
        if len(meta["text"]) < 200:
            problems.append(f"{url} has only {len(meta['text'])} characters of text in its raw HTML.")
    return rows, problems, unreachable


def robots_rules(robots_txt):
    groups, current, last_was_agent = {}, [], False
    for raw in robots_txt.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, val = [s.strip() for s in line.split(":", 1)]
        key = key.lower()
        if key == "user-agent":
            if not last_was_agent:
                current = []
            current.append(val.lower())
            groups.setdefault(val.lower(), [])
            last_was_agent = True
        elif key in ("allow", "disallow"):
            last_was_agent = False
            for agent in current:
                groups[agent].append((key == "allow", val))
        else:
            last_was_agent = False
    return groups


def blocked(groups, token, path="/"):
    rules = groups.get(token.lower())
    if rules is None:
        rules = groups.get("*", [])
    best = None
    for allow, rule_path in rules:
        if rule_path == "":
            continue
        pattern = re.escape(rule_path).replace(r"\*", ".*")
        if pattern.endswith(r"\$"):
            pattern = pattern[:-2] + "$"
        if re.match(pattern, path):
            if best is None or len(rule_path) > len(best[1]) or (len(rule_path) == len(best[1]) and allow):
                best = (allow, rule_path)
    return bool(best and not best[0])


def related_hosts(domain, urls):
    root = domain.removeprefix("www.")
    found = set()
    for url in urls:
        host = urlparse(url).netloc.lower().split(":")[0]
        if host.startswith(("docs.", "blog.")) and host.endswith("." + root):
            found.add(host)
    return sorted(found)


def check_robots(groups, paths):
    return {token: [p for p in paths if blocked(groups, token, p)] for token in ROBOTS_TOKENS}


def robots_problems(where, blocked_paths):
    problems = []
    for token, paths in blocked_paths.items():
        if not paths:
            continue
        kind, shown = ROBOTS_TOKENS[token], ", ".join(paths)
        if kind == "search":
            problems.append(f"{where} robots.txt blocks {token} from {shown}.")
        elif kind == "grounding":
            problems.append(
                f"{where} robots.txt blocks Google-Extended from {shown}. "
                "That can also keep those pages out of Gemini citations."
            )
    return problems


def looks_challenged(status, headers, body):
    headers = {k.lower(): v for k, v in headers.items()}
    if status in (403, 429, 503) or "cf-mitigated" in headers:
        return True
    return bool(re.search(r"just a moment|attention required|verify you are human|captcha", body[:5000], re.I))


def sitemap_info(base, robots_txt):
    urls = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots_txt) or [base + "/sitemap.xml"]
    seen, locs, lastmods, children_read, all_locs, errors, found = set(), 0, [], 0, [], [], []
    queue = list(urls)
    while queue and children_read < 8:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        status, _, body, _ = fetch(sm)
        children_read += 1
        if status is None:
            errors.append(f"{sm}: {body.removeprefix('ERROR: ')}")
            continue
        if status != 200:
            continue
        found.append(sm)
        if "<sitemapindex" in body:
            queue.extend(re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body))
            continue
        entries = re.findall(r"<url>(.*?)</url>", body, re.S)
        locs += len(entries)
        for entry in entries:
            loc = re.search(r"<loc>\s*([^<\s]+)", entry)
            if loc:
                all_locs.append(loc.group(1))
            last = re.search(r"<lastmod>\s*([^<\s]+)", entry)
            if last:
                lastmods.append(last.group(1)[:10])
    return {
        "sitemaps_found": found,
        "fetch_errors": errors,
        "urls_counted": locs,
        "urls_with_lastmod": len(lastmods),
        "newest_lastmod": max(lastmods) if lastmods else None,
        "distinct_lastmod_dates": len(set(lastmods)),
        "note": "counted from up to 8 sitemap files" if children_read >= 8 else "",
    }, all_locs


def same_page(a, b):
    return bool(a.get("title") and a.get("title") == b.get("title") and a.get("canonical") == b.get("canonical"))


def llms_urls(body, base):
    found = []
    for match in re.findall(r"https?://[^\s)>\]]+", body):
        found.append(match.rstrip(".,;"))
    for match in re.findall(r"\((/[^)\s]+)\)", body):
        found.append(urljoin(base + "/", match.lstrip("/")))
    return list(dict.fromkeys(found))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("domain")
    parser.add_argument("--pricing", default="/pricing")
    parser.add_argument("--crawl", type=int, default=0)
    parser.add_argument("--out")
    parser.add_argument("--scheme", default="https", choices=("https", "http"))
    args = parser.parse_args()

    domain = re.sub(r"^https?://", "", args.domain).strip("/")
    base = f"{args.scheme}://" + domain
    report, problems, unreachable = {"domain": domain}, [], []

    status, headers, html, final_url = fetch(base + "/")
    if status is None:
        print(f"Could not reach {base}: {html.removeprefix('ERROR: ')}")
        return 2
    home = parse_html(html) if status == 200 else {"text": "", "schema_types": [], "canonical": None, "title": "", "description": ""}
    report["homepage"] = {
        "status": status,
        "final_url": final_url,
        "raw_html_text_chars": len(home["text"]),
        "schema_types": home["schema_types"],
        "canonical": home["canonical"],
        "title": home["title"],
    }
    if status != 200:
        problems.append(f"Homepage returned {status} to a normal browser request.")
    else:
        if len(home["text"]) < 500:
            problems.append(f"Homepage raw HTML has only {len(home['text'])} characters of text.")
        if not home["schema_types"]:
            problems.append("No JSON-LD schema on the homepage.")
        if not home["canonical"]:
            problems.append("No canonical tag on the homepage.")

    r_status, _, robots_txt, _ = fetch(base + "/robots.txt")
    if r_status is None:
        unreachable.append(f"{base}/robots.txt: {robots_txt.removeprefix('ERROR: ')}")
    robots_txt = robots_txt if r_status == 200 else ""
    groups = robots_rules(robots_txt)
    key_paths = list(dict.fromkeys(["/", "/blog/", "/docs/", args.pricing]))
    blocked_paths = check_robots(groups, key_paths)
    report["robots_txt"] = {
        "status": r_status,
        "paths_checked": key_paths,
        "blocked_paths": {t: p for t, p in blocked_paths.items() if p},
    }
    problems.extend(robots_problems("The site's", blocked_paths))

    report["crawler_fetch"] = {}
    report["crawler_fetch_caveat"] = CDN_CAVEAT
    browser_ok = status == 200
    for name, ua in CRAWLER_UAS.items():
        c_status, c_headers, c_body, _ = fetch(base + "/", ua=ua)
        if c_status is None:
            report["crawler_fetch"][name] = {"status": None, "error": c_body}
            unreachable.append(f"homepage as {name}: {c_body.removeprefix('ERROR: ')}")
            continue
        challenged = looks_challenged(c_status, c_headers, c_body)
        report["crawler_fetch"][name] = {"status": c_status, "challenged": challenged}
        if browser_ok and challenged:
            problems.append(f"Homepage loads for a browser but {name} gets status {c_status} or a challenge page.")

    l_status, _, l_body, _ = fetch(base + "/llms.txt", limit=500_000)
    has_llms = l_status == 200 and not l_body.lstrip().lower().startswith(("<!doctype", "<html"))
    report["llms_txt"] = {"status": l_status, "present": has_llms, "lines": len(l_body.splitlines()) if has_llms else 0}
    report["llms_txt_links"] = []
    if has_llms:
        for url in llms_urls(l_body, base)[:20]:
            s, _, body, final = fetch(url)
            meta = parse_html(body) if s == 200 else {"title": "", "canonical": None, "text": ""}
            row = {"url": url, "status": s, "final_url": final, "title": meta["title"]}
            report["llms_txt_links"].append(row)
            if s is None:
                unreachable.append(f"{url}: {body.removeprefix('ERROR: ')}")
            elif s != 200:
                problems.append(f"llms.txt lists {url}, which returned {s}.")
            elif url.rstrip("/") != (base + "/").rstrip("/") and same_page(meta, home):
                problems.append(f"llms.txt lists {url}, which serves the homepage.")

    p_status, _, p_html, p_url = fetch(base + args.pricing)
    pricing = parse_html(p_html) if p_status == 200 else {"text": "", "canonical": None, "description": "", "schema_types": []}
    prices = re.findall(r"(?:[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?(?:USD|EUR|GBP))", pricing["text"])
    report["pricing_page"] = {
        "url": p_url,
        "status": p_status,
        "raw_html_text_chars": len(pricing["text"]),
        "prices_in_raw_html": prices[:12],
        "canonical": pricing["canonical"],
        "description": pricing["description"],
        "schema_types": pricing["schema_types"],
    }
    if p_status == 200 and not prices:
        problems.append(f"No prices found in the raw HTML of {args.pricing}.")
    elif p_status is None:
        unreachable.append(f"{p_url}: {p_html.removeprefix('ERROR: ')}")
    elif p_status != 200:
        problems.append(f"{args.pricing} returned {p_status}. If pricing lives elsewhere, rerun with --pricing <path>.")
    if p_status == 200 and not pricing["canonical"]:
        problems.append(f"{args.pricing} has no canonical tag.")
    if p_status == 200 and not pricing["description"]:
        problems.append(f"{args.pricing} has no meta description.")

    report["sitemap"], sitemap_urls = sitemap_info(base, robots_txt)
    sm = report["sitemap"]
    unreachable.extend(sm["fetch_errors"])
    if sm["urls_counted"] == 0 and not (sm["fetch_errors"] and not sm["sitemaps_found"]):
        problems.append("No sitemap found (checked robots.txt and /sitemap.xml).")
    elif sm["urls_counted"] and sm["urls_with_lastmod"] == 0:
        problems.append("Sitemap has no last-modified dates.")
    elif sm["distinct_lastmod_dates"] == 1 and sm["urls_counted"] > 20:
        problems.append("Every sitemap URL has the same last-modified date.")

    links = [urljoin(final_url, href) for href in re.findall(r"""href\s*=\s*["']([^"']+)""", html)] if status == 200 else []
    report["subdomain_robots_txt"] = {}
    for sub in related_hosts(domain, sitemap_urls + links):
        s_status, _, s_txt, _ = fetch(f"{args.scheme}://{sub}/robots.txt")
        if s_status is None:
            unreachable.append(f"{args.scheme}://{sub}/robots.txt: {s_txt.removeprefix('ERROR: ')}")
            continue
        s_blocked = check_robots(robots_rules(s_txt if s_status == 200 else ""), ["/"])
        report["subdomain_robots_txt"][sub] = {"status": s_status, "blocked_paths": {t: p for t, p in s_blocked.items() if p}}
        problems.extend(robots_problems(sub, s_blocked))

    u_status, _, u_html, u_final = fetch(base + UNKNOWN_PATH)
    unknown = parse_html(u_html) if u_status == 200 else {"title": "", "canonical": None, "text": ""}
    report["unknown_url"] = {"path": UNKNOWN_PATH, "status": u_status, "final_url": u_final, "title": unknown["title"]}
    if u_status == 200 and same_page(unknown, home):
        problems.append(
            f"Unknown URL {UNKNOWN_PATH} returned 200 with the homepage. Dead links look like real pages."
        )

    if args.crawl:
        same_site = [u for u in sitemap_urls if norm(u).split("/")[0].endswith(domain.removeprefix("www."))]
        must = [base + "/", base + args.pricing]
        rows, crawl_problems, crawl_unreachable = crawl(
            must + [u for u in same_site if norm(u) not in {norm(m) for m in must}],
            args.crawl,
        )
        report["crawl"] = rows
        problems.extend(crawl_problems)
        unreachable.extend(crawl_unreachable)

    report["problems"] = problems
    report["could_not_fetch"] = unreachable
    out = json.dumps(report, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(out + "\n")
        print(f"Saved {args.out}")
    else:
        print(out)
    print("\nProblems found:" if problems else "\nNo problems found by the automatic checks.")
    for problem in problems:
        print(" -", problem)
    print("\nCaveat:", CDN_CAVEAT)
    if unreachable:
        print("\nCould not fetch these (network errors, not site problems):")
        for item in unreachable:
            print(" -", item)
    return 0


if __name__ == "__main__":
    sys.exit(main())
