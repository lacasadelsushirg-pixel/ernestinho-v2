"""French pages built from exact Hostinger snapshots; preserve imagery, content and layout."""
from pathlib import Path
from lxml import html, etree
from copy import deepcopy
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode,quote
import json,re,hashlib,sys,xml.etree.ElementTree as ET
REPO=Path(__file__).resolve().parents[2]
LIVE=Path(sys.argv[1]).resolve();ROOT=LIVE.parent;OUT=ROOT/'candidate'
ORIGIN='https://www.ernestinhocarioca.com.br'
HASHES={'pedra-bonita':'6e71eb9a3b195b97e91e126250a47dcc49d6468bb9d701d361f600502202232b','pequena-africa':'212dcf7421cf296561321dcaf5ac67fa7b1aa7f8463645b63ae8f9f22ee16ad0','aquario-boulevard':'8925893534a8d27cb115b7238a6a6b0f96c13e4bc1656078aa3d233c6c50f9d5','maracana-experience':'fa05f2aaa6520f801de5eb6a99faa15af510f918361a2d282daca703131e4686'}
FALLBACK='https://mediumturquoise-stinkbug-270478.hostingersite.com/FOTOS/HOME/FOTOGRAFIA/FOTOGRAFIA%20MURAL%20ETNIAS.jpg'
SKIP={'script','style','svg'}
FIELDS=('alt','title','placeholder','aria-label','data-ec-alt','data-ec-aria-label','data-ec-placeholder')
def links_available():
 ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
 return {urlsplit(x.text).path for x in ET.parse(LIVE/'fr/sitemap.xml').findall('s:url/s:loc',ns)}|{'/fr/experiencias/'+s+'/' for s in HASHES}
def add_fr_selector(doc,slug):
 route='/fr/experiencias/'+slug+'/'
 for attr in ('data-desktop-language','data-ec-language'):
  els=doc.xpath('//a[@'+attr+']')
  if not els:continue
  assert len(els)==3
  for a in els:
   a.set('class',a.get('class').replace(' is-active',''));a.set('aria-pressed','false')
  fr=deepcopy(els[-1]);fr.set(attr,'FR');fr.set('class',fr.get('class')+' is-active');fr.set('href',route);fr.set('hreflang','fr');fr.set('aria-pressed','true');fr.set('aria-label','Français');fr.set('data-ec-aria-label','Français')
  if attr=='data-ec-language':
   fr[0].text='🇫🇷';fr[1].text='FR'
  else:fr.text='FR'
  els[-1].addnext(fr)
def render(slug):
 path='experiencias/'+slug+'/index.html'
 raw=(LIVE/path).read_bytes()
 assert hashlib.sha256(raw).hexdigest()==HASHES[slug]
 dic=json.loads((REPO/'assets/js/translations/fr'/(slug+'.json')).read_text())
 def tr(s):
  key=' '.join(s.split())
  if not key or not any(c.isalpha() for c in key):return s
  if key not in dic:raise ValueError('Missing translation: '+key)
  return s[:len(s)-len(s.lstrip())]+dic[key]+s[len(s.rstrip()):]
 doc=html.fromstring(raw.decode())
 for e in doc.iter():
  if not isinstance(e.tag,str):continue
  ancestors=any(a.tag in SKIP for a in e.iterancestors())
  if e.tag not in SKIP and not ancestors:
   if e.text:e.text=tr(e.text)
   for a in FIELDS:
    if e.get(a):e.set(a,tr(e.get(a)))
   if e.tag=='meta' and (e.get('name') in ('description','twitter:title','twitter:description') or e.get('property') in ('og:title','og:description','og:image:alt')):
    e.set('content',tr(e.get('content')))
    if e.get('data-ec-content'):e.set('data-ec-content',e.get('content'))
  if e.tail and not ancestors:e.tail=tr(e.tail)
 doc.set('lang','fr');doc.set('data-ec-fr-page','true');doc.attrib.pop('data-ec-locale-routes',None)
 frpath='/fr/experiencias/'+slug+'/'
 for e in doc.xpath('//script[@data-ec-locale-bootstrap]'):e.text="document.documentElement.lang='fr';"
 for e in doc.xpath('//base'):e.set('href',frpath)
 for a in doc.xpath('//a[@href]'):
  href=a.get('href');u=urlsplit(href)
  if a.get('hreflang'):continue
  if href.startswith('/') and not href.startswith('//') and '/fr'+href in links_available():a.set('href','/fr'+href)
  elif u.netloc=='wa.me' and u.query:
   parts=[]
   for k,v in parse_qsl(u.query):
    if k=='text':
     if v not in dic:raise ValueError('Untranslated WA '+v)
     v=dic[v]
    parts.append((k,v))
   a.set('href',urlunsplit((u.scheme,u.netloc,u.path,urlencode(parts,quote_via=quote),u.fragment)))
 add_fr_selector(doc,slug)
 canonical=ORIGIN+frpath
 for e in doc.xpath('//link[@rel="canonical"]'):e.set('href',canonical)
 for e in doc.xpath('//meta[@property="og:url"]'):e.set('content',canonical)
 for e in doc.xpath('//meta[@property="og:locale"]'):e.set('content','fr_FR')
 head=doc.find('head')
 etree.SubElement(head,'link',rel='alternate',hreflang='fr',href=canonical)
 for e in doc.xpath('//meta[@name="robots" or @name="googlebot"]'):e.getparent().remove(e)
 etree.SubElement(head,'meta',name='robots',content='index,follow')
 for e in doc.xpath('//script[@type="application/ld+json"]'):
  j=json.loads(e.text)
  if j['@type']=='WebPage':
   j['name']=tr(j['name']);j['description']=tr(j['description']);j['url']=canonical;j['inLanguage']='fr'
  elif j['@type']=='BreadcrumbList':
   for item in j['itemListElement']:
    item['name']=tr(item['name'])
    old=urlsplit(item['item']).path
    if '/fr'+old in links_available():item['item']=ORIGIN+'/fr'+old
  else:raise ValueError(j['@type'])
  e.text=json.dumps(j,ensure_ascii=False,separators=(',',':'))
 for e in doc.xpath('//script[not(@type) and not(@data-ec-locale-bootstrap)]'):
  s=e.text or ''
  if 'getElementById("book")' in s:
   for k,v in dic.items():
    if k.startswith('Hola Ernestinho, quiero reservar ') or k.endswith(': '):
     assert k in s,k;s=s.replace(k,v)
   e.text=s
  elif "querySelectorAll('.reserve')" in s:
   # Translate only the WA payload, keeping the original CTA behavior.
   m=re.search(r'encodeURIComponent\(("(?:[^"\\]|\\.)*")\)',s)
   assert m
   old=json.loads(m[1]);parts=old.replace('\\n','\n').split('\n')
   assert all(p in dic for p in parts),parts
   new=json.dumps('\n'.join(dic[p] for p in parts),ensure_ascii=False)
   e.text=s[:m.start(1)]+new+s[m.end(1):]
  elif s:raise ValueError('Unknown script '+s[:100])
 # Owner expressly approved a fallback ONLY on error, for the existing blocked original.
 if slug=='aquario-boulevard':
  (img,)=doc.xpath('//img[contains(@src,"researchgate.net/publication/329870091/")]')
  assert not img.get('onerror')
  img.set('onerror',"this.onerror=null;this.src='"+FALLBACK+"'")
 # No modification to CSS, original image sources or commercial values.
 before=html.fromstring(raw.decode())
 assert before.xpath('//img/@src')==doc.xpath('//img/@src')
 assert before.xpath('//style/text()')==doc.xpath('//style/text()')
 assert before.xpath('//form//*[@id]/@id')==doc.xpath('//form//*[@id]/@id')
 assert before.xpath('//script[@src]/@src')==doc.xpath('//script[@src]/@src')
 out=OUT/'fr'/path;out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(html.tostring(doc,encoding='unicode',doctype='<!doctype html>'))
 print(slug,'PASS',len(dic),'translation units',len(doc.xpath('//img')),'photos')
 return out
if __name__=='__main__':
 for slug in HASHES:render(slug)
