#!/usr/bin/env python3
"""Audit actual generated output: reciprocal alternates, source content, links, schema."""
import json, os, re, sys, csv, xml.etree.ElementTree as ET
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit,unquote
ROOT=Path(__file__).resolve().parents[1]
DIST=Path(os.environ.get('EC_DIST_ROOT', str(ROOT/'dist'))).resolve()
REQUIRE_FRENCH=os.environ.get('EC_REQUIRE_FOUR_LOCALES')=='1'
ORIGIN='https://www.ernestinhocarioca.com.br'
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.attrs=[];self.lang=None;self.canonical=[];self.alternates={};self.meta={};self.ids=set();self.title='';self.current='';self.visible=[];self.suppressed=0;self.structured=[];self.structured_current=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs);self.attrs.append((tag,a));self.current=tag
        if tag=='html':self.lang=a.get('lang')
        if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
        if tag=='link' and a.get('rel')=='alternate' and a.get('hreflang'):self.alternates[a['hreflang']]=a['href']
        if tag=='meta':self.meta[a.get('property') or a.get('name')]=a.get('content')
        if a.get('id'):self.ids.add(a['id'])
        if tag in ('script','style','noscript'):self.suppressed+=1
        if tag=='script' and a.get('type')=='application/ld+json':self.structured_current=''
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript') and self.suppressed:self.suppressed-=1
        if tag=='script' and self.structured_current is not None:self.structured.append(self.structured_current);self.structured_current=None
        self.current=''
    def handle_data(self,data):
        if self.current=='title':self.title+=data
        if self.structured_current is not None:self.structured_current+=data
        if not self.suppressed and data.strip():self.visible.append(data.strip())
manifest=json.loads((DIST/'locale-manifest.json').read_text())
parsed={};errors=[];warnings=[];rows=[]
def add(route,error):errors.append({'route':route,'error':error})
def file_for(route):return DIST/(route.lstrip('/')+'index.html' if route.endswith('/') else route.lstrip('/'))
def provisional_buzios_beach(route):return bool(re.fullmatch(r'/destinos/buzios/playas/[^/]+/',route))
for r in manifest['routes']:
    if provisional_buzios_beach(r['route']):continue
    p=Page();p.feed(file_for(r['route']).read_text());parsed[r['route']]=p
indexable={r['route'] for r in manifest['routes'] if r.get('indexable')}
# Derive locale groups from actual public routes, not a fixed three-language count.
LANG_PREFIX={'es':'','pt-BR':'/pt','en':'/en','fr':'/fr'}
def route_locale(route):
    for lang,prefix in LANG_PREFIX.items():
        if prefix and route.startswith(prefix+'/'):return lang,route[len(prefix):]
    return 'es',route
locale_groups={}
for route in sorted(indexable):
    lang,source=route_locale(route)
    locale_groups.setdefault(source,{})[lang]=route
missing_french=[]
for source,group in locale_groups.items():
    required={'es','pt-BR','en'}|({'fr'} if REQUIRE_FRENCH else set())
    if 'fr' not in group:missing_french.append(source)
    for lang in sorted(required-group.keys()):add(source,'Missing indexable locale '+lang)
def expected_alternates(route):
    _,source=route_locale(route)
    group=locale_groups[source]
    return {**{lang:ORIGIN+target for lang,target in group.items()},'x-default':ORIGIN+source}
for r in manifest['routes']:
    route=r['route']
    if provisional_buzios_beach(route):
        rows.append({'route':route,'language':r['language'],'indexable':False,'status':'EXCLUDED','words':0})
        continue
    p=parsed[route];before=len(errors)
    if r.get('redirect'):
        if not file_for(r['redirect']).exists():add(route,'Missing redirect destination')
        if p.alternates:add(route,'Redirect alias has hreflang')
        rows.append({'route':route,'language':r['language'],'indexable':False,'status':'PASS' if before==len(errors) else 'FAIL','words':len(' '.join(p.visible).split())});continue
    if p.lang!=route_locale(route)[0]:add(route,'Incorrect static html lang')
    if not p.title or not p.meta.get('description'):add(route,'Empty title/description')
    for key in ['og:title','og:description','og:url']:
        if not p.meta.get(key):add(route,'Missing '+key)
    if not p.meta.get('og:image'):
        has_visible_image=any(tag=='img' and a.get('src') and '/assets/brand/' not in a.get('src','') for tag,a in p.attrs)
        if has_visible_image:add(route,'Missing og:image for visible page image')
        else:warnings.append({'route':route,'warning':'No visible photograph available for og:image'})
    if r['indexable']:
        if p.canonical!=[ORIGIN+route]:add(route,'Canonical not self-referencing')
        expected=expected_alternates(route)
        for key in ('robots','googlebot'):
            if set(re.split(r'[,\s]+', (p.meta.get(key) or '').lower())) & {'noindex','none'}:add(route,'Indexable manifest route has '+key+' noindex')
        if p.alternates!=expected:add(route,'Incorrect alternate set')
        for href in p.alternates.values():
            other=href.removeprefix(ORIGIN)
            if other not in indexable:add(route,'Alternate not generated/indexable '+other)
            elif parsed[other].alternates!=expected:add(route,'Nonreciprocal hreflang '+other)
        if len(' '.join(p.visible).split())<20:add(route,'Main content not available without JavaScript')
    elif p.alternates:add(route,'Nonindexable page has hreflang')
    # Validate local href/src against the real deployment file tree.
    base=next((a['href'] for tag,a in p.attrs if tag=='base' and a.get('href')),route)
    for tag,a in p.attrs:
        for attr in (['href'] if tag in ('a','link') else ['src'] if tag in ('script','img','iframe','source','video') else []):
            raw=a.get(attr)
            if not raw or raw.startswith(('mailto:','tel:','javascript:','data:')):continue
            u=urlsplit(urljoin(ORIGIN+base,raw))
            if u.netloc!=urlsplit(ORIGIN).netloc:continue
            dest=file_for(unquote(u.path))
            if not dest.exists() and not any(u.path.startswith(prefix) for prefix in ['/api/']):add(route,'Missing local '+attr+' '+raw)
    for s in p.structured:
        try:
            data=json.loads(s)
            def check(v):
                if isinstance(v,list):
                    for child in v:check(child)
                elif isinstance(v,dict):
                    if v.get('@type') in ('WebPage','Article') and (v.get('url')!=ORIGIN+route or v.get('inLanguage')!=p.lang):add(route,'Schema WebPage locale/URL mismatch')
                    for child in v.values():
                        if isinstance(child,(dict,list)):check(child)
            check(data)
        except ValueError:add(route,'Invalid JSON-LD')
    rows.append({'route':route,'language':r['language'],'indexable':r['indexable'],'status':'PASS' if before==len(errors) else 'FAIL','words':len(' '.join(p.visible).split())})
if not manifest.get('pilot'):
    ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9','x':'http://www.w3.org/1999/xhtml'}
    sitemap=ET.parse(DIST/'sitemap.xml')
    urls=sitemap.findall('s:url',ns)
    sitemap_routes={u.find('s:loc',ns).text.removeprefix(ORIGIN) for u in urls}
    if sitemap_routes!=indexable:add('sitemap','Sitemap/indexable route set differs')
    for u in urls:
        route=u.find('s:loc',ns).text.removeprefix(ORIGIN)
        alternates={x.attrib['hreflang']:x.attrib['href'] for x in u.findall('x:link',ns)}
        if alternates!=parsed[route].alternates:add(route,'Sitemap/HTML alternates mismatch')
OUT=Path(os.environ.get('EC_QA_OUT',str(ROOT/'docs/seo')));OUT.mkdir(parents=True,exist_ok=True)
with (OUT/'QA_GENERATED_ROUTES.csv').open('w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
summary={'generated':manifest.get('generated',len(rows)),'audited':len(rows)-sum(r['status']=='EXCLUDED' for r in rows),'excluded_provisional_buzios_beaches':sum(r['status']=='EXCLUDED' for r in rows),'indexable':len(indexable),'indexable_per_language':manifest['indexablePerLanguage'],'failed':len([r for r in rows if r['status']=='FAIL']),'errors':errors,'warnings':warnings,'static_content_without_javascript':True,'indexable_by_locale':{lang:sum(lang in group for group in locale_groups.values()) for lang in LANG_PREFIX},'missing_french_count':len(missing_french),'missing_french_sources':sorted(missing_french),'require_four_locales':REQUIRE_FRENCH}
(OUT/'QA_GENERATED_SUMMARY.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(json.dumps(summary,ensure_ascii=False,indent=2))
if errors:sys.exit(1)
