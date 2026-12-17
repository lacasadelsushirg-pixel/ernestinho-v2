#!/usr/bin/env python3
"""Read-only reconciliation and candidate triage. Never writes or promotes pages.

Run inside an isolated generated tree, or against an existing published tree
with --root. Full output is the batch inventory; --summary limits output.
Identical long strings are warnings, not proof of mistranslation. Markup and
media differences are candidates for human/Playwright review, not proof of loss.
"""
import argparse
import collections
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
import re
import time
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ORIGIN = "https://www.ernestinhocarioca.com.br"
PREFIX = {"es": "", "pt-BR": "/pt", "en": "/en", "fr": "/fr"}
ALIASES = {"ES": "es", "PT": "pt-BR", "PT-BR": "pt-BR", "EN": "en", "FR": "fr"}
SAMPLE = ("/", "/experiencias/full-day-rio/", "/experiencias/cristo-city-tour/",
          "/transportes/", "/transportes/transporte-privado/", "/hospedaje/805/",
          "/guia/aeropuertos/", "/guia/dinero/", "/gastronomia/aipo-aipim-391/",
          "/gastronomia/coisa-de-carioca/")
def locale_of(route):
    for language, prefix in PREFIX.items():
        if prefix and route.startswith(prefix + "/"):
            return language, route[len(prefix):]
    return "es", route

def route_valid(route):
    return bool(re.fullmatch(r"/(?:[a-zA-Z0-9_.~-]+/)*", route)) and not any(
        part in (".", "..") for part in route.split("/"))
def read_sitemap(filename):
    if not filename.is_file():
        return set()
    urls = []
    for e in ET.parse(str(filename)).getroot().iter():
        if e.tag.split("}")[-1] != "loc":
            continue
        u = urlsplit(e.text.strip())
        if u.scheme != "https" or u.netloc != urlsplit(ORIGIN).netloc or u.query or u.fragment or not route_valid(u.path):
            raise ValueError("Unexpected sitemap URL: " + e.text)
        urls.append(u.path)
    if len(set(urls)) != len(urls):
        raise ValueError("Duplicate loc in " + str(filename))
    return set(urls)
def path_for(root, route):
    if not route_valid(route):
        raise ValueError("Unsafe route: " + route)
    return root / route.strip("/") / "index.html"

def norm(s):
    return " ".join(s.split()).casefold()

class Inspect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.canonical = []
        self.alt = {}
        self.robots = []
        self.resources = []
        self.links = []
        self.text = []
        self.suppressed = 0
        self.body = False
        self.title = []
        self.in_title = False
        self.in_style = False
        self.description = None
        self.hooks = []
        self.tags = collections.Counter()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = a.get("lang")
        if tag == "body": self.body = True
        if tag == "title": self.in_title = True
        if tag in ("script", "style", "noscript", "template"): self.suppressed += 1
        if tag == "style": self.in_style = True
        if tag == "link":
            rel = (a.get("rel") or "").lower().split()
            if "canonical" in rel: self.canonical.append(a.get("href"))
            if "alternate" in rel and a.get("hreflang"):
                k = a["hreflang"]
                if k in self.alt: raise ValueError("Duplicate hreflang " + k)
                self.alt[k] = a.get("href")
        if tag == "meta":
            name = (a.get("name") or "").lower()
            if name in ("robots", "googlebot"): self.robots.append(a.get("content") or "")
            if name == "description": self.description = a.get("content")
        if tag in ("img", "source", "video", "audio", "iframe", "script", "link"):
            for key in ("src", "srcset", "poster", "data-src", "data-srcset", "href"):
                if a.get(key): self.resources.append((tag, key, a[key]))
        if a.get("style"):
            self.resources.extend(("inline-style", "url", v) for v in re.findall(r"url\(([^)]+)\)", a["style"], re.I))
        if tag == "img":
            self.hooks.append(("img_alt", a.get("alt")))
        if tag == "a" and a.get("href"): self.links.append(a["href"])
        if self.body and not self.suppressed:
            self.tags[tag] += 1
            for k in ("id", "onclick", "data-i18n", "data-i18n-html", "data-i18n-attr"):
                if a.get(k): self.hooks.append((k, a[k]))
    def handle_endtag(self, tag):
        if tag == "body": self.body = False
        if tag == "title": self.in_title = False
        if tag == "style": self.in_style = False
        if tag in ("script", "style", "noscript", "template") and self.suppressed:
            self.suppressed -= 1
    def handle_data(self, data):
        if self.in_title: self.title.append(data.strip())
        if self.in_style:
            self.resources.extend(("style", "url", v) for v in re.findall(r"url\(([^)]+)\)", data, re.I))
        if self.body and not self.suppressed and data.strip(): self.text.append(data.strip())

def inspect(root, route, lang, group):
    file = path_for(root, route)
    if not file.is_file(): return {"state": "file-missing"}
    raw = file.read_bytes()
    parser = Inspect()
    try: parser.feed(raw.decode("utf-8"))
    except (ValueError, UnicodeError) as e:
        return {"state": "parse-error", "error": str(e), "sha256": hashlib.sha256(raw).hexdigest()}
    expected = {k: ORIGIN + v for k, v in group.items()}
    expected["x-default"] = ORIGIN + group["es"]
    noindex = any(re.search(r"\b(noindex|none)\b", x, re.I) for x in parser.robots)
    warnings = []
    if parser.lang != lang: warnings.append("lang")
    if parser.canonical != [ORIGIN + route]: warnings.append("canonical")
    if any(parser.alt.get(k) != v for k, v in expected.items()): warnings.append("hreflang")
    if noindex: warnings.append("noindex")
    if not "".join(parser.title).strip() or not parser.description: warnings.append("metadata")
    if not parser.text: warnings.append("empty-content")
    return {"state":"review-required", "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes":len(raw), "visible_chars":sum(map(len, parser.text)), "warnings":warnings,
            "tags":dict(parser.tags), "resource_refs":len(parser.resources), "links":len(parser.links),
            "text":parser.text, "resources":parser.resources, "hooks":parser.hooks,
            "alternates":parser.alt}

def main():
    start = time.monotonic()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--summary", action="store_true")
    p.add_argument("--counts-only", action="store_true", help="Return aggregate sample counts instead of details")
    p.add_argument("--sample", action="store_true", help="Inspect ten representative groups in all four languages")
    p.add_argument("--batch-size", type=int, default=30)
    p.add_argument("--after", help="Resume after a content ID from the same source commit")
    p.add_argument("--expected-commit", help="Abort if the baseline changed")
    p.add_argument("--hash-all", action="store_true", help="Hash every existing locale file; use on an isolated mirror")
    p.add_argument("--inspect-batch", choices=("review","recovery"), help="Inspect next priority batch instead of just listing it")
    args = p.parse_args()
    if args.batch_size < 1: p.error("--batch-size must be positive")
    root = args.root.resolve()
    manifest = json.loads((root / "locale-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("pilot"): raise ValueError("Need a non-pilot baseline manifest")
    if args.expected_commit and manifest.get("sourceCommit") != args.expected_commit:
        raise ValueError("Baseline commit changed; reconcile before resuming")
    if args.after and not args.expected_commit: p.error("--after requires --expected-commit")
    primary, french = read_sitemap(root / "sitemap.xml"), read_sitemap(root / "fr/sitemap.xml")
    groups = {}
    seen = set()
    for row in manifest["routes"]:
        if not row.get("indexable"): continue
        route = row["route"]
        if route in seen or not route_valid(route): raise ValueError("Duplicate/invalid manifest route: " + route)
        seen.add(route)
        lang, source = locale_of(route)
        if ALIASES.get(str(row["language"]).upper()) != lang: raise ValueError("Manifest language mismatch: " + route)
        group = groups.setdefault(source, {})
        if lang in group: raise ValueError("Duplicate locale: " + route)
        group[lang] = route
    if len(groups) != manifest["indexablePerLanguage"]: raise ValueError("Manifest denominator mismatch")
    if any(not {"es","pt-BR","en"}.issubset(g) for g in groups.values()): raise ValueError("Incomplete baseline group")
    site_routes = primary | french
    priority = lambda r: (0 if r == "/" else 1 if r.startswith("/experiencias/") else 2 if r.startswith("/transportes/") else 3 if r.startswith("/hospedaje/") else 4, r)
    inventory, sample, covered, existing_unlisted = [], [], 0, 0
    batch_seen = 0
    source_segments = collections.Counter()
    stats = collections.Counter()
    if args.after and args.after not in groups: raise ValueError("Unknown resume content ID: " + args.after)
    eligible_after = lambda source: args.after is None or priority(source) > priority(args.after)
    for source in sorted(groups, key=priority):
        group = dict(groups[source])
        fr = PREFIX["fr"] + source
        group["fr"] = fr
        locales = {}
        for lang, route in group.items():
            file = path_for(root, route)
            exists = file.is_file()
            listed = route in site_routes
            states = "listed-file" if listed and exists else "listed-missing" if listed else "unlisted-file" if exists else "missing"
            stats[lang + ":" + states] += 1
            locales[lang] = {"url":ORIGIN+route, "sitemap_listed":listed, "file_present":exists,
                             "state":states, "translation":"unverified", "qa":"not_run",
                             "google_indexation":"unknown"}
            if args.hash_all and exists:
                locales[lang]["sha256"] = hashlib.sha256(file.read_bytes()).hexdigest()
        covered += int(locales["fr"]["sitemap_listed"])
        existing_unlisted += int(locales["fr"]["state"] == "unlisted-file")
        item = {"content_id":source, "locales":locales, "source_commit":manifest["sourceCommit"]}
        inventory.append(item)
        in_batch = args.inspect_batch and eligible_after(source) and batch_seen < args.batch_size and ((args.inspect_batch == "review") == (locales["fr"]["state"] == "listed-file"))
        if in_batch: batch_seen += 1
        if (args.sample and source in SAMPLE) or in_batch:
            expected = group if locales["fr"]["state"] == "listed-file" else {k:v for k,v in group.items() if k != "fr"}
            details = {lang:inspect(root,route,lang,expected) for lang,route in group.items()}
            source_segments.update(norm(x) for x in details["es"].get("text",[]) if len(norm(x)) >= 45)
            source_text = set(norm(x) for x in details["es"].get("text",[]) if len(norm(x)) >= 45)
            for lang, detail in details.items():
                long = set(norm(x) for x in detail.pop("text",[]) if len(norm(x)) >= 45)
                detail["long_text_segments"] = len(long)
                detail["identical_es_long_segments"] = len(long & source_text) if lang != "es" else None
                if args.summary:
                    detail.pop("resources",None)
                    detail.pop("hooks",None)
                item["locales"][lang]["sha256"] = detail.get("sha256")
                item["locales"][lang]["qa"] = detail.get("state")
            sample.append({"content_id":source, "details":details})
    candidates = [x["content_id"] for x in inventory if x["locales"]["fr"]["state"] == "listed-file" and eligible_after(x["content_id"])]
    pending = [x["content_id"] for x in inventory if x["locales"]["fr"]["state"] != "listed-file" and eligible_after(x["content_id"])]
    result={"source_commit":manifest["sourceCommit"], "groups":len(groups), "manifest_indexable":len(seen),
            "primary_sitemap_urls":len(primary), "french_sitemap_urls":len(french),
            "french_listed_with_base_group":covered, "french_existing_unlisted":existing_unlisted,
            "french_sitemap_orphans":sorted(f for f in french if locale_of(f)[1] not in groups or locale_of(f)[0] != "fr"),
            "manifest_only_routes":len(seen-site_routes), "stats":dict(stats),
            "review_batch":candidates[:args.batch_size], "recovery_batch":pending[:args.batch_size],
            "resume_after":args.after,
            "sample":sample, "body_text_dedup":{"occurrences":sum(source_segments.values()),"unique":len(source_segments),
                "repeat_occurrences":sum(source_segments.values())-len(source_segments),
                "note":"Exact normalized long body text nodes only; candidates for context-aware memory, not approved translations."},
            "elapsed_seconds":round(time.monotonic()-start,3),
            "publication_authorized":False, "google_indexation":"unknown"}
    if not args.summary: result["inventory"]=inventory
    if args.counts_only:
        result["sample_counts"] = {
            "groups":len(sample), "parsed_files":sum(d["state"] == "review-required" for row in sample for d in row["details"].values()),
            "missing_files":sum(d["state"] == "file-missing" for row in sample for d in row["details"].values()),
            "parse_errors":sum(d["state"] == "parse-error" for row in sample for d in row["details"].values()),
            "hreflang_warnings":sum("hreflang" in d.get("warnings",[]) for row in sample for d in row["details"].values())}
        del result["sample"]
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
