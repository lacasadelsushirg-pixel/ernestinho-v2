"""Scoped summer tariff and French page publication, owner authorized 2026-12-21."""
from pathlib import Path
from lxml import html
import hashlib, json,re,sys,base64, zlib,xml.etree.ElementTree as ET
from render_fr_randonnees import render
ROOT=Path(sys.argv[1]).resolve()
OUT=ROOT/'candidate'
PRICES={'pedra-telegrafo':230,'pedra-gavea':350}
ORIGIN='https://www.ernestinhocarioca.com.br'
LANGS={'':'es','pt/':'pt-BR','en/':'en','fr/':'fr'}
EXPECTED={
'experiencias/pedra-telegrafo/index.html':'3258bb3d70305b60f085724ec095c0a34d1ec520c0664757b481845420db0a3c',
'experiencias/pedra-gavea/index.html':'b6b221d1cba7c2b1b0aac73a8372f1bcd12bb19e8b4c7ab474feec4951ef0bd3',
'experiencias/index.html':'4642cd11475a3ff89f9886265261829bbd2e493c8a40b81aa0df19d07fb3feee',
'pt/experiencias/pedra-telegrafo/index.html':'f88ae799284f57e0bdbbe75a0c6f08421d447da3debb70ceb550e77f8148b5b7',
'pt/experiencias/pedra-gavea/index.html':'e144ce984a3fac3866227ff7fa04693ac51cfb2b3e421a11416d1937a8a403cd',
'pt/experiencias/index.html':'97562854b9a89750b4c90034f77400b6407400c946a938e3266884ed6231f1d4',
'en/experiencias/pedra-telegrafo/index.html':'d5b3b010e1f3661d1a7edd36d746df791733d8739e8db4a4dff75dcef7f28227',
'en/experiencias/pedra-gavea/index.html':'4cdb8278b774b305043449ebab8d6414c2e61886ac27e3efcbe41dc41dda2343',
'en/experiencias/index.html':'9b2d35c375f2e31a7f72638bf02c78ba666915423ab7129a853f4d5749d9daee',
'fr/experiencias/index.html':'a3a65786ec429442054eb4dc534cbcb2117ce36aaa5ef0b2f368d0e40d9717ef',
'fr/fr-home.js':'73523eaf827e25b2278b27bb4f092c24142e126f5e50044b8eaba0e937e4c053',
'fr/sitemap.xml':'7e11cb6e9dc20ec4ea2d60d6bb8d29e7c983c4e190a408daa5a21eb10d4f15bf'}
sha=lambda b:hashlib.sha256(b).hexdigest()
plan={}
def read(path):
 b=(ROOT/path).read_bytes()
 assert sha(b)==EXPECTED[path],path
 return b.decode()
def once(s,a,b):
 assert s.count(a)==1,repr(a)
 return s.replace(a,b,1)
def apply(path,patches):
 s=read(path)
 h=s
 for a,b in patches:h=once(h,a,b)
 reverse=h
 for a,b in patches[::-1]:
  # New price values might already appear elsewhere, so verify exact localized patch at context.
  reverse=once(reverse,b,a)
 assert reverse==s
 p=OUT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(h)
 plan[path]={'before':EXPECTED[path],'after':sha(h.encode()),'patches':patches}
def dom(path):return html.fromstring(path.read_text())
for slug,price in PRICES.items():
 p=render(slug,price,False)
 path=str(p.relative_to(OUT));b=p.read_bytes()
 plan[path]={'before':None,'after':sha(b),'new_zlib':base64.b64encode(zlib.compress(b,9)).decode()}
 for prefix,lang in LANGS.items():
  if lang=='fr':continue
  path=prefix+'experiencias/'+slug+'/index.html'
  source=dom(ROOT/path)
  old=source.xpath('//div[@class="price"]/text()')
  assert len(old)==1
  alt='<link rel="alternate" hreflang="fr" href="'+ORIGIN+'/fr/experiencias/'+slug+'/">'
  apply(path,[('<div class="price">'+old[0]+'</div>','<div class="price">R$ '+str(price)+'</div>'),('</head>',alt+'</head>')])
  got=dom(OUT/path)
  assert source.xpath('//img/@src')==got.xpath('//img/@src')
  assert source.xpath('//script/text()')==got.xpath('//script/text()')
  assert source.xpath('//style/text()')==got.xpath('//style/text()')
 for prefix,lang in LANGS.items():
  path=prefix+'experiencias/'+slug+'/index.html';d=dom(OUT/path)
  assert d.xpath('//div[@class="price"]/text()')==['R$ '+str(price)]
  assert d.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/'+prefix+'experiencias/'+slug+'/']
  alt={e.get('hreflang'):e.get('href') for e in d.xpath('//link[@rel="alternate"]')}
  assert all(alt[la]==ORIGIN+'/'+pr+'experiencias/'+slug+'/' for pr,la in LANGS.items()),alt
  assert not d.xpath('//meta[contains(@content,"noindex")]')
  if lang=='fr':assert d.get('lang')=='fr'
for prefix,lang in LANGS.items():
 path=prefix+'experiencias/index.html'
 old=read(path)
 patches=[]
 for slug,price in PRICES.items():
  # Restrict the change to the one matching card, including its entire markup.
  pat=r'<a class="exp-card" href="[^"]*/'+slug+r'/">.*?</a>'
  matches=re.findall(pat,old,flags=re.S);assert len(matches)==1
  a=matches[0]
  b,n=re.subn(r'<span class="exp-price">[^<]+</span>',f'<span class="exp-price">R${price}</span>',a);assert n==1
  if lang=='fr':b=once(b,'href="/experiencias/'+slug+'/">','href="/fr/experiencias/'+slug+'/">')
  patches.append((a,b))
 apply(path,patches)
 d=dom(OUT/path)
 for slug,price in PRICES.items():
  card=d.xpath('//a[contains(@href,"/'+slug+'/")]')
  assert len(card)==1
  assert card[0].xpath('.//span[@class="exp-price"]/text()')==['R$'+str(price)]
  assert card[0].get('href')=='/'+prefix+'experiencias/'+slug+'/'
apply('fr/fr-home.js',[('  "fr/experiencias/",','  "fr/experiencias/",\n  "fr/experiencias/pedra-telegrafo/",\n  "fr/experiencias/pedra-gavea/",')])
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
s=read('fr/sitemap.xml')
locs=lambda s:[x.text for x in ET.fromstring(s).findall('s:url/s:loc',ns)]
before=locs(s)
routes=[ORIGIN+'/fr/experiencias/'+slug+'/' for slug in PRICES]
assert len(before)==176 and len(set(before))==176 and not set(routes).intersection(before)
rows=''.join('  <url>\n    <loc>'+r+'</loc>\n    <lastmod>2026-12-21</lastmod>\n  </url>\n' for r in routes)
apply('fr/sitemap.xml',[('</urlset>',rows+'</urlset>')])
assert locs((OUT/'fr/sitemap.xml').read_text())==before+routes
(ROOT.parent/'release-plan.json').write_text(json.dumps(plan,ensure_ascii=False,separators=(',',':')))
print('PASS',len(plan),'target files, 8 fiches, 4 hubs, FR registry and sitemap 176→178')
for p,v in plan.items():print(p,v['after'])
