#!/usr/bin/env python3
"""Read existing translation-control memory selectively against current ES HTML.
Exact normalized node matches are unapproved candidates, never translated pages.
No files are modified; --memory - accepts an existing registry over stdin.
"""
import argparse
import collections
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys

def norm(w):
    return " ".join(w.split())

class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.content = collections.defaultdict(set)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script","style","noscript","template"):
            self.skip += 1
        if not self.skip:
            for key in ("alt","title","aria-label","placeholder"):
                if a.get(key):
                    self.content[norm(a[key])].add(tag + "@" + key)
            if tag == "meta" and (a.get("name") in ("description","twitter:title","twitter:description") or a.get("property") in ("og:title","og:description","og:image:alt")) and a.get("content"):
                self.content[norm(a["content"])].add("meta:"+(a.get("name") or a.get("property")))
    def handle_endtag(self, tag):
        if tag in ("script","style","noscript","template") and self.skip: self.skip -= 1
    def handle_data(self, text):
        if not self.skip and text.strip():
            self.content[norm(text)].add("text-node")

def row_pair(row):
    if isinstance(row,list) and len(row)==2: a,b=row
    elif isinstance(row,dict): a,b=row.get("es") or row.get("source"),row.get("fr")
    else: return None
    if isinstance(a,str) and isinstance(b,str) and norm(a) and norm(b):
        return norm(a), b
    return None

def reconcile(root, entry, emit=False):
    route=entry["route"]
    if not re.fullmatch(r"/(?:[a-zA-Z0-9_.~-]+/)*",route) or any(p in ("..",".") for p in route.split("/")) or re.match(r"^/(fr|pt|en)/",route):
        raise ValueError("Unexpected source route: " + route)
    rel=Path(route.strip("/"))/"index.html"
    file=root/rel
    if not file.is_file():
        return {"route":route,"state":"source-file-missing","approved":False}
    raw=file.read_bytes()
    sha=hashlib.sha256(raw).hexdigest()
    expected=entry.get("source_hostinger_sha256") or entry.get("source_sha256")
    parser=Extract()
    parser.feed(raw.decode("utf-8"))
    candidates=collections.defaultdict(set)
    provenance=collections.defaultdict(set)
    # Do not load whole dictionaries or conflate different page contexts.
    for field in ("draft_pairs","metadata_alt_draft_pairs","shared_ui_pairs","recovered_dictionary_pairs"):
        for row in entry.get(field,[]) or []:
            pair=row_pair(row)
            if pair:
                a,b=pair
                candidates[a].add(b)
                provenance[a].add(field)
    matches=[k for k,v in candidates.items() if k in parser.content and len(v)==1]
    conflicts=[k for k,v in candidates.items() if len(v)>1]
    result={"route":route,"status":entry.get("status"),"source_sha256":sha,
            "source_sha_matches_record":expected==sha if expected else None,
            "memory_candidate_keys":len(candidates),"exact_current_node_matches":len(matches),
            "conflicts":len(conflicts),"fr_exists":(root/"fr"/rel).is_file(),"approved":False}
    if emit:
        result["candidates"]=[{"source":k,"fr":next(iter(candidates[k])),
                               "contexts":sorted(parser.content[k]),"origin_fields":sorted(provenance[k]),
                               "state":"unapproved-exact-node-match"} for k in sorted(matches)]
        result["conflicting_source_keys"]=sorted(conflicts)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--memory",required=True,help="Path to existing TRANSLATION_MEMORY.json, or -")
    p.add_argument("--emit-candidates",action="store_true")
    a=p.parse_args()
    registry=json.load(sys.stdin) if a.memory=="-" else json.loads(Path(a.memory).read_text(encoding="utf-8"))
    entries=[e for e in registry["entries"] if e.get("language")=="fr" and e.get("draft_pairs")]
    results=[reconcile(a.root.resolve(),e,a.emit_candidates) for e in entries]
    print(json.dumps({"routes":len(results),"source_hash_matches":sum(r.get("source_sha_matches_record") is True for r in results),
        "exact_node_candidates":sum(r.get("exact_current_node_matches",0) for r in results),
        "conflicts":sum(r.get("conflicts",0) for r in results),"approved":0,"results":results},ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
