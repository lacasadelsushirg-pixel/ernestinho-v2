from pathlib import Path
import re, hashlib, json
from html.parser import HTMLParser
slugs=['maletas-rio','rodizio','souvenirs']
w=Path('inputs/widget.html').read_text()
widget=re.search(r'<div class="ec-cariocia" data-widget="ernestinho-carioc-ia">.*?(?=</body>)',w,re.S).group()
boot=re.search(r'<script data-ec-locale-bootstrap="">.*?</script>',w,re.S).group()
fallback='https://mediumturquoise-stinkbug-270478.hostingersite.com/FOTOS/HOME/GUIA%20DE%20RIO/MALETA%20Y%20CLIMA/MALETA%20Y%20CLIMA%20ARREGLANDO%20LAS%20MALETAS.png'
dead='https://res.cloudinary.com/qa301cbc/image/upload/f_auto,q_auto/IMG_3135'
def sha(t):return hashlib.sha256(t.encode()).hexdigest()
plan={}
for slug in slugs:
 p=Path('inputs')/(slug+'.html'); src=p.read_text(); t=src
 t=t.replace('data-ec-fr-page=""','data-ec-fr-page="true"',1)
 t=re.sub(r'(<base[^>]*>)',lambda m:m.group()+boot,t,count=1)
 t,n=re.subn(r'<a href="/quiero/" title="Cet assistant est disponible en espagnol\.">Assistant Ernestinho en espagnol</a>','',t); assert n==1
 t=t.replace('</body>',widget+'</body>',1)
 # Preserve translated attribute fallback values instead of stale Spanish for page-specific attributes.
 def tagfix(m):
  tag=m.group()
  for a in ('alt','title','aria-label','placeholder','content'):
   live=re.search(r'(?<![\w-])'+a+r'="([^"]*)"',tag)
   if live:
    tag=re.sub(r'\bdata-ec-'+a+r'="[^"]*"',lambda _: 'data-ec-'+a+'="'+live.group(1)+'"',tag)
  return tag
 t=re.sub(r'<(?:img|a|button|input|nav|meta|section|div)\b[^>]*>',tagfix,t)
 if slug=='maletas-rio':
  assert t.count(dead)==1
  t=t.replace(dead,fallback)
 # Copy full French content; keep noindex during QA.
 assert t.count('content="noindex, follow"')==1
 assert t.count('data-widget="ernestinho-carioc-ia"')==1
 assert t.count('hreflang="fr"')>=1
 assert not 'Assistant Ernestinho en espagnol' in t
 Path('candidates',slug+'.html').write_text(t)
 plan[slug]={'preview_sha256':sha(src),'candidate_sha256':sha(t),'canonical':'https://www.ernestinhocarioca.com.br/fr/consejos/'+slug+'/'}
Path('candidates/plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(plan,ensure_ascii=False,indent=2))
