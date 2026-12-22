"""Render French experience fiches from exact production HTML and complete reviewed dictionaries."""
from pathlib import Path
from lxml import html,etree
import hashlib,json,re,sys
REPO=Path(__file__).resolve().parents[1]
ROOT=Path(sys.argv[1]).resolve()
URL='https://www.ernestinhocarioca.com.br'
HASHES={'pedra-telegrafo':'3258bb3d70305b60f085724ec095c0a34d1ec520c0664757b481845420db0a3c','pedra-gavea':'b6b221d1cba7c2b1b0aac73a8372f1bcd12bb19e8b4c7ab474feec4951ef0bd3'}
SKIP={'script','style','svg'}
FIELDS=('alt','title','placeholder','aria-label','data-ec-alt','data-ec-aria-label','data-ec-placeholder')
def render(slug,price=None,remove_deposit=False):
 source=ROOT/'experiencias'/slug/'index.html'
 raw=source.read_bytes()
 assert hashlib.sha256(raw).hexdigest()==HASHES[slug]
 mapping=json.loads((REPO/'assets/js/translations/fr'/(slug+'.json')).read_text())
 def tr(s):
  key=' '.join(s.split())
  if not key or not any(c.isalpha() for c in key):return s
  if key not in mapping:raise ValueError('Missing translation: '+key)
  return s[:len(s)-len(s.lstrip())]+mapping[key]+s[len(s.rstrip()):]
 doc=html.fromstring(raw.decode())
 for e in doc.iter():
  if not isinstance(e.tag,str):continue
  ancestor=any(a.tag in SKIP for a in e.iterancestors())
  if e.tag not in SKIP and not ancestor:
   if e.text:e.text=tr(e.text)
   for a in FIELDS:
    if e.get(a):e.set(a,tr(e.get(a)))
   if e.tag=='meta' and (e.get('name') in ('description','twitter:title','twitter:description') or e.get('property') in ('og:title','og:description','og:image:alt')):
    e.set('content',tr(e.get('content')))
  if e.tail and not ancestor:e.tail=tr(e.tail)
 doc.set('lang','fr');doc.set('data-ec-fr-page','true');doc.attrib.pop('data-ec-locale-routes',None)
 for e in doc.xpath('//script[@data-ec-locale-bootstrap]'):e.text="document.documentElement.lang='fr';"
 for e in doc.xpath('//base'): e.set('href','/fr/experiencias/'+slug+'/')
 for e in doc.xpath('//a[@href]'):
  if e.get('href') in {'/','/experiencias/','/guia/','/transportes/'}:e.set('href','/fr'+e.get('href'))
 path='/fr/experiencias/'+slug+'/'
 canonical=URL+path
 for e in doc.xpath('//link[@rel="canonical"]'):e.set('href',canonical)
 for e in doc.xpath('//meta[@property="og:url"]'):e.set('content',canonical)
 for e in doc.xpath('//meta[@property="og:locale"]'):e.set('content','fr_FR')
 head=doc.find('head')
 etree.SubElement(head,'link',rel='alternate',hreflang='fr',href=canonical)
 etree.SubElement(head,'meta',name='robots',content='index,follow')
 for e in doc.xpath('//script[@type="application/ld+json"]'):
  j=json.loads(e.text)
  for item in j['itemListElement']:
   item['name']=tr(item['name']);item['item']=item['item'].replace(URL,URL+'/fr',1)
  e.text=json.dumps(j,ensure_ascii=False,separators=(',',':'))
 for e in doc.xpath('//script[not(@type) and not(@data-ec-locale-bootstrap)]'):
  s=e.text or ''
  if 'getElementById("book")' in s:
   for k,v in mapping.items():
    if k.startswith('Hola Ernestinho, quiero reservar ') or k.endswith(': '):
     if k not in s:raise Exception(k)
     s=s.replace(k,v)
   e.text=s
 if price is not None:
  (e,)=doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," price ")]');e.text='R$ '+str(price)
 if remove_deposit:
  (e,)=doc.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," fine ") and contains(text(),"L’acompte habituel")]')
  e.text=e.text.replace('L’acompte habituel de 50 % est soumis à confirmation ; un supplément de 5 % peut s’appliquer au paiement par carte.','Un supplément de 5 % peut s’appliquer au paiement par carte.')
 # Assertions: styling, images, all fields/IDs, recipient remain untouched.
 before=html.fromstring(raw.decode())
 assert before.xpath('//img/@src')==doc.xpath('//img/@src')
 assert before.xpath('//style/text()')==doc.xpath('//style/text()')
 assert before.xpath('//form//*[@id]/@id')==doc.xpath('//form//*[@id]/@id')
 assert before.xpath('//form//input/@type')==doc.xpath('//form//input/@type')
 assert before.xpath('//form//input/@value')==doc.xpath('//form//input/@value')
 assert 'https://wa.me/5521969946938?text=' in html.tostring(doc,encoding='unicode')
 out=ROOT/'candidate'/path.strip('/')/'index.html';out.parent.mkdir(parents=True,exist_ok=True)
 out.write_text(html.tostring(doc,encoding='unicode',doctype='<!doctype html>'))
 print(slug,'PASS',len(mapping),'units',len(doc.xpath('//img')),'images',out)
 return out
if __name__=='__main__':
 for s in HASHES:render(s)
