#!/usr/bin/env python3
"""Generate sitemap.xml from the real HTML route tree for a supplied deployment origin."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from xml.etree.ElementTree import Element, SubElement, register_namespace
import os
import json
import argparse
import re

origin = os.environ.get("SITE_ORIGIN", "https://www.ernestinhocarioca.com.br").strip().rstrip("/")
parsed = urlsplit(origin)
if origin != "https://www.ernestinhocarioca.com.br":
    raise SystemExit("The public sitemap must use https://www.ernestinhocarioca.com.br")
register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
arguments = argparse.ArgumentParser()
arguments.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
arguments.add_argument('--manifest', type=Path, help='Require exactly the indexable routes from a completed locale build.')
arguments.add_argument('--require-four-locales', action='store_true', help='Reject any indexable source missing a French counterpart.')
args = arguments.parse_args()
root = args.root.resolve()
LANG_PREFIX = {'es': '', 'pt-BR': '/pt', 'en': '/en', 'fr': '/fr'}
def locale_route(route):
    for language, prefix in LANG_PREFIX.items():
        if prefix and route.startswith(prefix + '/'):
            return language, route[len(prefix):]
    return 'es', route

expected_routes = None
expected_alternates = {}
if args.require_four_locales and not args.manifest:
    raise SystemExit('--require-four-locales requires --manifest')
if args.manifest:
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    if manifest.get('pilot'):
        raise SystemExit('Cannot generate the public sitemap from a pilot build')
    indexed = [item for item in manifest['routes'] if item.get('indexable')]
    expected_routes = {item['route'] for item in indexed}
    if len(expected_routes) != len(indexed):
        raise SystemExit('Duplicate indexable routes in locale manifest')
    groups = {}
    language_alias = {'es':'es','pt':'pt-BR','pt-br':'pt-BR','en':'en','fr':'fr'}
    for item in indexed:
        route = item['route']
        language, source = locale_route(route)
        if language_alias.get(str(item.get('language','')).lower()) != language:
            raise SystemExit(f'Locale route/language mismatch: {route}')
        groups.setdefault(source, {})[language] = route
    required = {'es','pt-BR','en'} | ({'fr'} if args.require_four_locales else set())
    if len(groups) != manifest['indexablePerLanguage']:
        raise SystemExit('Source route count disagrees with the locale manifest')
    for source, group in groups.items():
        if not required.issubset(group):
            raise SystemExit(f'Incomplete locale group: {source}: missing {sorted(required-set(group))}')
        alternates = {language:origin+route for language,route in group.items()}
        alternates['x-default'] = origin + source
        for route in group.values():
            expected_alternates[route] = alternates
emitted = set()
urlset = Element("{http://www.sitemaps.org/schemas/sitemap/0.9}urlset")
count = 0
configuration = Path(__file__).resolve().parents[1] / 'vercel.json'
redirects = {item['source'].rstrip('/') or '/'
             for item in json.loads(configuration.read_text()).get('redirects', [])}

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__()
        self.excluded = False
        self.canonical = None
        self.alternates = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta':
            if attrs.get('http-equiv', '').lower() == 'refresh':
                self.excluded = True
            if attrs.get('name', '').lower() in ('robots', 'googlebot'):
                directives = attrs.get('content', '').lower().replace(',', ' ').split()
                self.excluded |= 'noindex' in directives or 'none' in directives
        if tag == 'link' and 'canonical' in attrs.get('rel', '').lower().split():
            self.canonical = attrs.get('href')
        if tag == 'link' and attrs.get('rel') == 'alternate' and attrs.get('hreflang'):
            self.alternates.append((attrs['hreflang'], attrs.get('href', '')))

for page in sorted(root.rglob("*.html")):
    relative = page.relative_to(root)
    # Ownership verification tokens are required public files, but never sitemap pages.
    # Keep them untouched in the published output; only exclude them from SEO indexing.
    if relative.parent == Path('.') and re.fullmatch(r'google[a-f0-9]+\.html', relative.name, flags=re.I):
        continue
    if relative.name == "404.html" or any(p in relative.parts for p in ('.git', 'node_modules', 'dist', '.vercel', 'docs')):
        continue
    route = "/" if relative.as_posix() == "index.html" else "/" + relative.parent.as_posix().strip(".") + "/" if relative.name == "index.html" else "/" + relative.as_posix()
    if expected_routes is not None and route not in expected_routes:
        continue
    metadata = Metadata()
    metadata.feed(page.read_text(encoding='utf-8'))
    _, source_route = locale_route(route)
    if metadata.excluded or (source_route.rstrip('/') or '/') in redirects:
        continue
    if metadata.canonical != origin + route:
        raise SystemExit(f"Canonical must match the sitemap URL: {relative}")
    if expected_routes is not None:
        actual = dict(metadata.alternates)
        if len(actual) != len(metadata.alternates) or actual != expected_alternates[route]:
            raise SystemExit(f'Incomplete, duplicate or nonreciprocal alternate set: {route}')
    url = SubElement(urlset, "{http://www.sitemaps.org/schemas/sitemap/0.9}url")
    SubElement(url, "{http://www.sitemaps.org/schemas/sitemap/0.9}loc").text = origin + route
    for language, href in metadata.alternates:
        if expected_routes is not None and (not href.startswith(origin + '/') or href[len(origin):] not in expected_routes):
            raise SystemExit(f'Alternate is outside the indexable manifest: {route} -> {href}')
        destination = (href[len(origin):] if href.startswith(origin) else href).lstrip('/')
        target = root / destination
        if target.is_dir(): target /= 'index.html'
        if not target.is_file(): raise SystemExit(f'Alternate does not exist: {href}')
        SubElement(url, '{http://www.w3.org/1999/xhtml}link', {'rel':'alternate','hreflang':language,'href':href})
    count += 1
    emitted.add(route)
if expected_routes is not None and emitted != expected_routes:
    missing = ', '.join(sorted(expected_routes - emitted)[:20])
    raise SystemExit(f'Manifest routes missing from the sitemap: {missing}')
output = root / "sitemap.xml"
register_namespace('xhtml', 'http://www.w3.org/1999/xhtml')
from xml.etree.ElementTree import tostring
output.write_bytes(b'<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(urlset, encoding='utf-8') + b'\n')
print(f"Wrote {output.name} from {count} routes at {origin}")
