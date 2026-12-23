#!/usr/bin/env python3
"""Score collected AI answers: who is named, in what order, and which sites are cited.

Usage:
  python3 score_answers.py aeo
  python3 score_answers.py aeo --answers aeo/answers-s2

Reads aeo/brand.json, aeo/prompts.md and aeo/answers/<engine>/<id>.md.
Writes aeo/results.json, or results-<folder>.json when --answers is set.

The script finds names and citations. After the first run, fill each answer's
"recommended" list: the brands the answer presents as a good choice, in order.
Rerun to keep those lists and add recommendation rates.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
from urllib.parse import urlparse

PROMPT_ID = re.compile(r"[pb]\d+")
URL_RE = re.compile(r"https?://[^\s)\]>\"'<]+")
LABEL_RE = re.compile(
    r"[(\[]\s*((?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,})(?:/[^\s)\]]*)?\s*[)\]]",
    re.I,
)
SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n")


def host_of(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if not re.match(r"^[a-z][a-z0-9+.-]*://", value, re.I):
        value = "https://" + value.lstrip("/")
    host = urlparse(value).netloc.lower().split("@")[-1].split(":")[0]
    return host[4:] if host.startswith("www.") else host


def domain_owns(domain: str, host: str) -> bool:
    return bool(host) and (domain == host or domain.endswith("." + host))


def name_re(name: str) -> re.Pattern:
    return re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w-])", re.I)


def load_prompts(path: str) -> dict:
    prompts = {}
    if not os.path.exists(path):
        return prompts
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and PROMPT_ID.fullmatch(cells[0]):
                prompts[cells[0]] = {
                    "prompt": cells[1],
                    "type": cells[2] if len(cells) > 2 else "",
                    "words": cells[3] if len(cells) > 3 else "",
                    "buyer": cells[4] if len(cells) > 4 else "",
                    "stage": cells[5] if len(cells) > 5 else "",
                }
    return prompts


def sentence_around(text: str, pos: int) -> str:
    start = 0
    for match in SENTENCE_RE.finditer(text):
        if match.end() <= pos:
            start = match.end()
        elif match.start() >= pos:
            return text[start:match.start()]
    return text[start:]


def confuse_terms(entries) -> list[str]:
    terms = []
    for entry in entries or []:
        if isinstance(entry, str):
            terms.append(entry)
        elif isinstance(entry, dict):
            terms.extend([entry.get("name") or "", entry.get("domain") or ""])
            terms.extend(entry.get("terms") or [])
    return [t.strip().lower() for t in terms if t and str(t).strip()]


def tracked_brands(brand: dict) -> dict:
    me = brand["brand"]
    tracked = {me: {"domain": host_of(brand.get("domain", "")), "aliases": list(brand.get("aliases") or [])}}
    for name, value in (brand.get("competitors") or {}).items():
        value = value if isinstance(value, dict) else {"domain": value}
        tracked[name] = {"domain": host_of(value.get("domain", "")), "aliases": list(value.get("aliases") or [])}
    return tracked


def rate(rows, key) -> str:
    return f"{sum(1 for row in rows if row[key])}/{len(rows)}" if rows else "0/0"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--answers")
    parser.add_argument("--out")
    args = parser.parse_args()

    with open(os.path.join(args.folder, "brand.json"), encoding="utf-8") as fh:
        brand = json.load(fh)
    prompts = load_prompts(os.path.join(args.folder, "prompts.md"))
    answers_dir = args.answers or os.path.join(args.folder, "answers")
    if args.out:
        out_path = args.out
    elif args.answers:
        out_path = os.path.join(args.folder, f"results-{os.path.basename(os.path.normpath(answers_dir))}.json")
    else:
        out_path = os.path.join(args.folder, "results.json")

    kept = {}
    if os.path.exists(out_path):
        try:
            with open(out_path, encoding="utf-8") as fh:
                for row in json.load(fh).get("answers", []):
                    kept[(row.get("engine"), row.get("id"))] = row
        except Exception:
            sys.exit(f"{out_path} exists but is not valid JSON. Fix or move it first.")

    if not os.path.isdir(answers_dir):
        sys.exit(f"No answers folder at {answers_dir}")

    me = brand["brand"]
    tracked = tracked_brands(brand)
    patterns = {
        name: [name_re(name)] + [name_re(alias) for alias in info["aliases"] if alias]
        for name, info in tracked.items()
    }
    own_domain = tracked[me]["domain"]
    skip_terms = confuse_terms(brand.get("not_confused_with"))
    canonical = {}
    for name, info in tracked.items():
        keys = [name] + info["aliases"] + ([info["domain"]] if info["domain"] else [])
        for key in keys:
            canonical.setdefault(key.strip().lower(), name)

    rows, skipped = [], []
    for engine in sorted(os.listdir(answers_dir)):
        engine_dir = os.path.join(answers_dir, engine)
        if not os.path.isdir(engine_dir):
            continue
        for fname in sorted(os.listdir(engine_dir)):
            if not fname.endswith((".md", ".txt")):
                continue
            pid = os.path.splitext(fname)[0]
            if not PROMPT_ID.fullmatch(pid):
                skipped.append(f"{engine}/{fname}")
                continue
            with open(os.path.join(engine_dir, fname), encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            prose = URL_RE.sub(lambda m: " " * len(m.group(0)), text)
            labels = [m.group(1) for m in LABEL_RE.finditer(prose)]
            prose = LABEL_RE.sub(lambda m: " " * len(m.group(0)), prose)
            firsts, ignored = {}, []
            for name, pats in patterns.items():
                hits = []
                for pat in pats:
                    for match in pat.finditer(prose):
                        sentence = sentence_around(prose, match.start())
                        if name == me and any(term in sentence.lower() for term in skip_terms):
                            ignored.append(sentence.strip()[:120])
                            continue
                        hits.append(match.start())
                if hits:
                    firsts[name] = min(hits)
            order = sorted(firsts, key=firsts.get)
            urls = sorted({u.rstrip(".,;:") for u in URL_RE.findall(text)})
            domains = sorted({host_of(u) for u in urls if host_of(u)} | {host_of(label) for label in labels})
            meta = prompts.get(pid, {})
            rows.append({
                "engine": engine,
                "id": pid,
                "prompt": meta.get("prompt", ""),
                "type": meta.get("type", "branded" if pid.startswith("b") else ""),
                "words": meta.get("words", ""),
                "buyer": meta.get("buyer", ""),
                "stage": meta.get("stage", ""),
                "named_in_order": order,
                "brand_named": me in firsts,
                "brand_position_among_named": (order.index(me) + 1) if me in firsts else None,
                "own_site_cited": any(domain_owns(d, own_domain) for d in domains),
                "cited_domains": domains,
                "cited_urls": urls,
                "searched": bool(urls or labels),
                "mentions_skipped_as_other_product": ignored,
                "names_no_tracked_brand": not order,
                "recommended": kept.get((engine, pid), {}).get("recommended"),
            })

    discovery = [row for row in rows if row["type"] != "branded"]
    summary = {
        "answers": len(discovery),
        "brand_named": rate(discovery, "brand_named"),
        "own_site_cited": rate(discovery, "own_site_cited"),
        "named_first": f"{sum(1 for row in discovery if row['named_in_order'][:1] == [me])}/{len(discovery)}",
        "by_engine": {},
        "by_type": {},
        "by_words": {},
        "by_buyer": {},
        "by_stage": {},
    }
    for field, bucket in (
        ("engine", "by_engine"),
        ("type", "by_type"),
        ("words", "by_words"),
        ("buyer", "by_buyer"),
        ("stage", "by_stage"),
    ):
        groups = collections.defaultdict(list)
        for row in discovery:
            groups[row[field] or "untagged"].append(row)
        summary[bucket] = {
            key: {"named": rate(group, "brand_named"), "own_site_cited": rate(group, "own_site_cited")}
            for key, group in sorted(groups.items())
        }
    summary["times_named_per_brand"] = dict(
        collections.Counter(name for row in discovery for name in row["named_in_order"]).most_common()
    )
    third_party = collections.Counter(
        domain
        for row in discovery
        for domain in row["cited_domains"]
        if not any(domain_owns(domain, info["domain"]) for info in tracked.values())
    )
    summary["top_cited_third_party_domains"] = third_party.most_common(15)
    summary["answers_naming_no_tracked_brand"] = [
        f"{row['engine']}/{row['id']}" for row in discovery if row["names_no_tracked_brand"]
    ]

    unmatched = collections.Counter()
    for row in rows:
        rec = row["recommended"]
        if isinstance(rec, list):
            matched = []
            for item in rec:
                mapped = canonical.get(str(item).strip().lower())
                if mapped is None:
                    unmatched[str(item)] += 1
                    mapped = str(item)
                if mapped not in matched:
                    matched.append(mapped)
            row["recommended_as_matched"] = matched
        recs = row.get("recommended_as_matched")
        row["label"] = (
            None if not isinstance(rec, list)
            else "recommended" if me in recs
            else "mentioned" if row["brand_named"]
            else "not_named"
        )
    summary["recommended_names_matching_no_tracked_brand"] = dict(unmatched.most_common())
    filled = [row for row in discovery if isinstance(row["recommended"], list)]
    summary["recommended_lists_filled"] = f"{len(filled)}/{len(discovery)}"
    if filled:
        all_recs = collections.Counter(name for row in filled for name in row["recommended_as_matched"])
        total = sum(all_recs.values())
        mine = [row for row in filled if me in row["recommended_as_matched"]]
        summary["brand_recommended"] = f"{len(mine)}/{len(filled)}"
        summary["brand_mentioned_not_recommended"] = f"{sum(1 for row in filled if row['label'] == 'mentioned')}/{len(filled)}"
        summary["brand_recommended_first"] = f"{sum(1 for row in filled if row['recommended_as_matched'][:1] == [me])}/{len(filled)}"
        summary["brand_positions_when_recommended"] = [
            f"{row['recommended_as_matched'].index(me) + 1} of {len(row['recommended_as_matched'])}" for row in mine
        ]
        summary["share_of_voice"] = {name: f"{100 * count / total:.1f}%" for name, count in all_recs.most_common()} if total else {}
        summary["recommended_no_vendor"] = [
            f"{row['engine']}/{row['id']}" for row in filled if not row["recommended_as_matched"]
        ]
        for field, bucket in (
            ("engine", "by_engine"),
            ("type", "by_type"),
            ("words", "by_words"),
            ("buyer", "by_buyer"),
            ("stage", "by_stage"),
        ):
            for key, group_summary in summary[bucket].items():
                group = [row for row in filled if (row[field] or "untagged") == key]
                group_summary["recommended"] = f"{sum(1 for row in group if me in row['recommended_as_matched'])}/{len(group)}"
    summary["skipped_files"] = skipped

    payload = {"brand": me, "summary": summary, "answers": rows}
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")

    print(f"{'engine':<10} {'id':<5} {'type':<12} {'words':<9} {'pos':<4} {'cited':<6} named (first-mention order)")
    for row in rows:
        pos = str(row["brand_position_among_named"] or "-")
        cited = "yes" if row["own_site_cited"] else "no"
        named = ", ".join(row["named_in_order"]) or "(none tracked)"
        print(f"{row['engine']:<10} {row['id']:<5} {row['type']:<12} {row['words']:<9} {pos:<4} {cited:<6} {named}")
    print(
        "\nDiscovery answers:", summary["answers"],
        "| brand named:", summary["brand_named"],
        "| own site cited:", summary["own_site_cited"],
        "| named first:", summary["named_first"],
    )
    print("Times named:", summary["times_named_per_brand"])
    print("Top third-party domains cited:", summary["top_cited_third_party_domains"][:10])
    if skipped:
        print("Skipped (ids must be p01 or b01):", ", ".join(skipped))
    ignored_n = sum(len(row["mentions_skipped_as_other_product"]) for row in rows)
    if ignored_n:
        print(f"Skipped {ignored_n} mention(s) of {me} in sentences about a not_confused_with product.")
    if unmatched:
        print("\nNames in recommended lists that match no tracked brand:")
        for name, count in unmatched.most_common():
            print(f"  {name!r} in {count} answer(s)")
    if len(filled) < len(discovery):
        left = len(discovery) - len(filled)
        print(f"\nSaved {out_path}. {left} of {len(discovery)} answers still need a recommended list.")
    else:
        print(
            f"\nSaved {out_path}. Recommended: {summary.get('brand_recommended', '0/0')} | "
            f"first: {summary.get('brand_recommended_first', '0/0')} | "
            f"share of voice: {summary.get('share_of_voice', {}).get(me, '0%')}"
        )


if __name__ == "__main__":
    main()
