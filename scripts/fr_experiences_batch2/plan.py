"""Scoped 4-page FR release. Original commercial conditions preserved."""
from render import ROOT,LIVE,OUT,HASHES,ORIGIN,FALLBACK,render
from pathlib import Path
from lxml import html
import hashlib,json,re,zlib,base64,xml.etree.ElementTree as ET
PRICES={'pedra-bonita':'R$ 250','aquario-boulevard':'R$240','maracana-experience':'R$250','pequena-africa':'SUR DEMANDE'}
LANGS={'':'es','pt/':'pt-BR','en/':'en','fr/':'fr'}
EXPECTED={'experiencias/'+k+'/index.html':v for k,v in HASHES.items()}
EXPECTED.update({
'pt/experiencias/pedra-bonita/index.html':'9a3e493f6c0b23f6632e2edb653b37dce7dcde67a42877bba8bc0517a3fa921a',
'pt/experiencias/pequena-africa/index.html':'21013f4ec0969227313bb792928abb5cb280954c3671856a93bfd2ad2f01f441',
'pt/experiencias/aquario-boulevard/index.html':'0b75dd31ea5432179ae3382c9f89986da90067963d43a3eb97e0ec6dd9bf4b07',
'pt/experiencias/maracana-experience/index.html':'c567bafa5c0c76b98296ab985e2ff3f7d38cdd43dc25577e8cc93d690ffea81e',
'en/experiencias/pedra-bonita/index.html':'8e7c1915bbee55d3843ca0ddfcacfb92ac5c2773182291b28b4857a42a429736',
'en/experiencias/pequena-africa/index.html':'ffb9e3cd88bd4392d2e7c4188eba867798a2bbab37f957012945b3ec73cb24bd',
'en/experiencias/aquario-boulevard/index.html':'ea548757e6164b37a89b7bf221eed0160ab0c93572d36cba8e7249d30033ff3a',
'en/experiencias/maracana-experience/index.html':'18a4f1e3b9b22b03e7153d3a6dc57cc4b42f0f9f0fa954bc30603919a1e31b32',
'fr/experiencias/index.html':'4ee1ffeda8a81ce606e3eb096ea17acbb825b58923a6acf436905f447cbbc15d',
'fr/fr-home.js':'d4552bfcc195b6be71b3ab45665852e438322b7b2618d89baad72fa7c4c4a614',
'fr/sitemap.xml':'faa78f391c798231f6240a31e930a6278316e0f8d3d4f92be5ce953ad8b820cc'})
sha=lambda b:hashlib.sha256(b).hexdigest()
plan={}
def once(s,a,b):
 assert s.count(a)==1,repr(a[:120])
 return s.replace(a,b,1)
def read(p):
 b=(LIVE/p).read_bytes();assert sha(b)==EXPECTED[p],p;return b.decode()
def apply(p,patches):
 s=read(p);h=s
 for a,b in patches:h=once(h,a,b)
 r=h
 for a,b in patches[::-1]:r=once(r,b,a)
 assert r==s
 q=OUT/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_text(h)
 plan[p]={'before':EXPECTED[p],'after':sha(h.encode()),'patches':patches}
def dom(p):return html.fromstring(p.read_text())
def selector_patches(s,slug,prefix):
 route='/fr/experiencias/'+slug+'/'
 # New link uses the existing styles and no change to the three original controls.
 p=[]
 for attr in ['data-desktop-language','data-ec-language']:
  anchors=re.findall(r'<a\b[^>]*\b'+attr+r'="EN"[^>]*>.*?</a>',s,re.S)
  assert len(anchors)==1,(slug,prefix,attr,len(anchors))
  old=anchors[0]
  d=html.fromstring(old);d.set(attr,'FR');d.set('href',route);d.set('hreflang','fr');d.set('aria-label','Français');d.set('data-ec-aria-label','Français');d.set('aria-pressed','false');d.set('class',d.get('class').replace(' is-active',''))
  if attr=='data-ec-language':
   d[0].text='🇫🇷';d[1].text='FR'
  else:d.text='FR'
  new=html.tostring(d,encoding='unicode',with_tail=False)
  p.append((old,old+new))
 script='<script id="ec-fr-route">(function(){const target='+json.dumps(route)+';const fix=()=>{for(const a of document.querySelectorAll(\'a[data-desktop-language="FR"],a[data-ec-language="FR"]\')){if(a.getAttribute("href")!==target)a.setAttribute("href",target);}};fix();new MutationObserver(fix).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:["href"]});document.addEventListener("DOMContentLoaded",fix);})();</script>'
 p.append(('</body>',script+'</body>'))
 return p
for slug in HASHES:
 p=render(slug);path=str(p.relative_to(OUT));b=p.read_bytes()
 plan[path]={'before':None,'after':sha(b),'new_zlib':base64.b64encode(zlib.compress(b,9)).decode()}
 for prefix,lang in LANGS.items():
  if lang=='fr':continue
  path=prefix+'experiencias/'+slug+'/index.html';s=read(path)
  alt='<link rel="alternate" hreflang="fr" href="'+ORIGIN+'/fr/experiencias/'+slug+'/">'
  patches=[('</head>',alt+'</head>')]
  if slug!='pedra-bonita':patches.extend(selector_patches(s,slug,prefix))
  if slug=='aquario-boulevard':
   (img,)=re.findall(r'<img[^>]*researchgate\.net/publication/329870091/[^>]*>',s)
   assert 'onerror' not in img
   patches.append((img,img[:-1]+' onerror="this.onerror=null;this.src=\''+FALLBACK+'\'">'))
  apply(path,patches)
  orig=dom(LIVE/path);new=dom(OUT/path)
  assert orig.xpath('//img/@src')==new.xpath('//img/@src')
  assert orig.xpath('//style/text()')==new.xpath('//style/text()')
  assert orig.xpath('//form//*[@id]/@id')==new.xpath('//form//*[@id]/@id')
 for prefix,lang in LANGS.items():
  path=prefix+'experiencias/'+slug+'/index.html';d=dom(OUT/path)
  a={e.get('hreflang'):e.get('href') for e in d.xpath('//link[@rel="alternate"]')}
  assert all(a[la]==ORIGIN+'/'+pr+'experiencias/'+slug+'/' for pr,la in LANGS.items()),a
  assert d.xpath('//link[@rel="canonical"]/@href')==[ORIGIN+'/'+prefix+'experiencias/'+slug+'/']
  if slug=='aquario-boulevard':assert d.xpath('//img[contains(@src,"researchgate.net")]/@onerror')==["this.onerror=null;this.src='"+FALLBACK+"'"]
  assert not d.xpath('//meta[contains(@content,"noindex")]')
  if slug!='pedra-bonita':assert d.xpath('//a[@data-desktop-language="FR"]/@href')==['/fr/experiencias/'+slug+'/'] and d.xpath('//a[@data-ec-language="FR"]/@href')==['/fr/experiencias/'+slug+'/']
h=read('fr/experiencias/index.html')
patches=[]
for slug in HASHES:
 if slug=='pequena-africa':
  (card,)=re.findall(r'<article class="exp-card exp-soon">(?:(?!</article>).)*<h3>Petite Afrique</h3>.*?</article>',h,re.S)
  # Preserve the upcoming status, imagery and text. The published consultation-only ficha becomes accessible.
  new=card.replace('<article class="exp-card exp-soon">','<a class="exp-card exp-soon" href="/fr/experiencias/pequena-africa/">',1).replace('</article>','</a>')
  patches.append((card,new))
 else:
  old='href="/experiencias/'+slug+'/"'
  patches.append((old,'href="/fr/experiencias/'+slug+'/"'))
apply('fr/experiencias/index.html',patches)
for slug in HASHES:assert dom(OUT/'fr/experiencias/index.html').xpath('//a[@href="/fr/experiencias/'+slug+'/"]')
line='  "fr/experiencias/",'
apply('fr/fr-home.js',[(line,line+''.join('\n  "fr/experiencias/'+slug+'/",' for slug in HASHES))])
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
locs=lambda s:[n.text for n in ET.fromstring(s).findall('s:url/s:loc',ns)]
old=read('fr/sitemap.xml');prev=locs(old);assert len(prev)==178 and len(set(prev))==178
urls=[ORIGIN+'/fr/experiencias/'+slug+'/' for slug in HASHES]
assert not set(urls).intersection(prev)
rows=''.join('  <url>\n    <loc>'+u+'</loc>\n    <lastmod>2026-12-21</lastmod>\n  </url>\n' for u in urls)
apply('fr/sitemap.xml',[('</urlset>',rows+'</urlset>')])
assert locs((OUT/'fr/sitemap.xml').read_text())==prev+urls
b=json.dumps(plan,ensure_ascii=False,separators=(',',':')).encode()
(ROOT/'release-plan.json').write_bytes(b);(ROOT/'plan.b64').write_text(base64.b64encode(zlib.compress(b,9)).decode())
print('PASS',len(plan),'files, 4 new FR, 12 reciprocal alternates, FR hub, registry, sitemap 178→182, authorized AquaRio image fallback in all four languages')
print('payload bytes',(ROOT/'plan.b64').stat().st_size)
for n,s in plan.items():print(n,s['after'])
