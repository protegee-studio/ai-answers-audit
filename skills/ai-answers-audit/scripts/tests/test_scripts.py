"""Fixture checks for the helper scripts. Run: python3 -I tests/test_scripts.py"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import site_check as sc  # noqa: E402

urls = [
    "https://x.io/terms", "https://x.io/privacy", "https://x.io/legal/dpa", "https://x.io/careers",
    "https://x.io/our-team", "https://x.io/about", "https://x.io/security", "https://x.io/cookies",
    "https://x.io/customers/acme", "https://x.io/blog/a-long-post", "https://x.io/blog/b",
    "https://x.io/docs/start", "https://x.io/pricing", "https://x.io/x-vs-y", "https://x.io/alternatives/foo",
    "https://x.io/product/sso", "https://x.io/changelog",
]
order = sc.crawl_order(urls)
assert order.index("https://x.io/pricing") < order.index("https://x.io/terms")
assert all(order.index(k) < 9 for k in [
    "https://x.io/pricing", "https://x.io/blog/b", "https://x.io/docs/start",
    "https://x.io/x-vs-y", "https://x.io/product/sso",
])
assert set(order[-8:]) == {u for u in urls if sc.BOILERPLATE.search(u.removeprefix("https://x.io"))}

robots = "User-agent: *\nDisallow: /docs\n\nUser-agent: GPTBot\nDisallow: /\n"
blocked = sc.check_robots(sc.robots_rules(robots), ["/", "/blog/", "/docs/", "/pricing"])
assert blocked["OAI-SearchBot"] == ["/docs/"] and blocked["GPTBot"] == ["/", "/blog/", "/docs/", "/pricing"]
probs = sc.robots_problems("The site's", blocked)
assert any("Googlebot" in p and "/docs/" in p for p in probs)
assert not any(p.startswith("The site's robots.txt blocks GPTBot") for p in probs)
assert any("Google-Extended" in p and "Gemini" in p for p in probs)
hosts = sc.related_hosts("www.x.io", ["https://docs.x.io/a", "https://blog.x.io/", "https://docs.other.io/", "https://app.x.io/"])
assert hosts == ["blog.x.io", "docs.x.io"]

for token in [
    "Googlebot", "Bingbot", "ChatGPT-User", "Claude-User", "Perplexity-User",
    "Meta-ExternalAgent", "Amazonbot", "DuckAssistBot", "MistralAI-User",
]:
    assert token in sc.ROBOTS_TOKENS and token in sc.CRAWLER_UAS, token


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.startswith("/this-page-should-not-exist") or self.path == "/ai":
            self.path = "/index.html"
        return http.server.SimpleHTTPRequestHandler.do_GET(self)


os.chdir(os.path.join(HERE, "fixture", "site"))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}"
rows, problems, _ = sc.crawl([base + "/pricing/"], 1)
assert rows[0]["canonical"] == "/pricing" and not problems

site_out = os.path.join(tempfile.mkdtemp(), "site-check.json")
site = subprocess.run(
    [sys.executable, "-I", os.path.join(os.path.dirname(HERE), "site_check.py"),
     f"127.0.0.1:{srv.server_address[1]}", "--scheme", "http", "--out", site_out],
    capture_output=True, text=True, check=True,
)
report = json.load(open(site_out, encoding="utf-8"))
assert any("Unknown URL" in p for p in report["problems"]), report["problems"]
assert any("llms.txt lists" in p and "/ai" in p for p in report["problems"]), report["problems"]
srv.shutdown()
print("site_check fixture checks passed")

SCRIPTS = os.path.dirname(HERE)
AEO = os.path.join(HERE, "fixture", "audit")


def run(*args):
    return subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True, check=True)


with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "results.json")
    run(os.path.join(SCRIPTS, "score_answers.py"), AEO, "--out", out)
    data = json.load(open(out, encoding="utf-8"))
    rows = {r["id"]: r for r in data["answers"]}
    assert rows["p01"]["own_site_cited"] and rows["b01"]["own_site_cited"]
    assert data["summary"]["top_cited_third_party_domains"] == [["g2.com", 2]], data["summary"]["top_cited_third_party_domains"]
    assert rows["p02"]["named_in_order"] == ["Inkpost"]
    assert len(rows["p01"]["mentions_skipped_as_other_product"]) == 1 and rows["p01"]["brand_named"]
    assert rows["p01"]["buyer"] == "owner" and rows["p01"]["stage"] == "ready"
    rows["p01"]["recommended"] = ["paperlane forms", "northbeam", "INKPOST"]
    rows["p02"]["recommended"] = ["Inkpost"]
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    run(os.path.join(SCRIPTS, "score_answers.py"), AEO, "--out", out)
    data = json.load(open(out, encoding="utf-8"))
    rows = {r["id"]: r for r in data["answers"]}
    assert rows["p01"]["recommended"] == ["paperlane forms", "northbeam", "INKPOST"]
    assert rows["p01"]["recommended_as_matched"] == ["Paperlane", "Northbeam Forms", "Inkpost"]
    assert data["summary"]["brand_recommended"] == "1/2"
    assert data["summary"]["by_buyer"]["owner"]["recommended"] == "1/2"

print("score_answers fixture checks passed")
print(site.stdout.splitlines()[-1] if site.stdout else "")
