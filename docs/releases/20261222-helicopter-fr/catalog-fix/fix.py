import urllib.request,concurrent.futures,re,json,os,time,tempfile,shutil,hashlib
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urljoin
class Catalog(HTMLParser):
 def __init__(self):super().__init__();self.hrefs=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='a' and 'exp-card' in d.get('class','').split():self.hrefs.append(d['href'])
def sha(b):return hashlib.sha256(b).hexdigest()
def public(url):
 with urllib.request.urlopen(urllib.request.Request(url,headers={'Cache-Control':'no-cache','Accept-Encoding':'identity','User-Agent':'Mozilla/5.0'}),timeout=15) as r:
  assert r.status==200 and r.geturl()==url, (url,r.geturl())
  return r.read()
root=Path('.').resolve();assert root.name=='public_html'
plan=json.loads(PLAN_JSON)
assert set(plan)=={'fr/experiencias/index.html','fr/fr-home.js'}
new={}
for n,e in plan.items():
 p=Path(n);assert not any(x.is_symlink() for x in [p]+list(p.parents))
 original=p.read_bytes();assert sha(original)==e['before'],n
 s=original.decode()
 for a,b in e['patches']:
  assert s.count(a)==1,(n,a);s=s.replace(a,b,1)
 new[n]=s.encode();assert sha(new[n])==e['after']
base='https://www.ernestinhocarioca.com.br/fr/experiencias/'
d=Catalog();d.feed(new['fr/experiencias/index.html'].decode())
urls=[urljoin(base,u) for u in d.hrefs]
assert len(urls)==len(set(urls))==26 and all(u.startswith(base) for u in urls)
sitemap=Path('fr/sitemap.xml').read_text()
reg=new['fr/fr-home.js'].decode()
def check(u):
 b=public(u);t=b.decode()
 assert re.search(r'<html\b[^>]*\blang=["\']fr["\']',t,re.I),u
 assert '"'+u.split('.br/')[1]+'"' in reg,u
 assert u in sitemap,u
 return u
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
 for u in ex.map(check,urls):print('FR HTTP200 registry sitemap',u)
backup=root.parent/'release-backups'/('fr-experience-catalog-links-20261222-'+str(int(time.time()*1e9)))
for n in new:
 b=backup/n;b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(n,b)
def atomic(p,b):
 p=Path(p);mode=p.stat().st_mode&0o777
 fd,f=tempfile.mkstemp(prefix='.ec-release-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as h:h.write(b)
  os.chmod(f,mode);os.replace(f,p)
 finally:
  if os.path.exists(f):os.unlink(f)
changed=[]
try:
 for n,b in new.items():
  assert sha(Path(n).read_bytes())==plan[n]['before']
  atomic(n,b);changed.append(n)
 for n in changed:
  assert sha(Path(n).read_bytes())==plan[n]['after']
  u='https://www.ernestinhocarioca.com.br/'+(n[:-10] if n.endswith('index.html') else n)
  assert sha(public(u))==plan[n]['after'],u
  print('HTTP200 exact',n,plan[n]['after'])
except Exception:
 for n in changed:atomic(n,(backup/n).read_bytes())
 raise
print('COMPLETE 26/26 French routes; backup',backup.relative_to(root.parent))
