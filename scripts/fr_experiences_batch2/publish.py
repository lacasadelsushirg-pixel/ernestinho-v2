"""Apply only a previously reviewed signed-by-hash release plan to Hostinger.
Python 3.6+, run from public_html. PLAN_B64 and STAGE injected on stdin.
No network, global rebuild or guard changes. Backup outside web root.
"""
from pathlib import Path
import hashlib, base64, zlib, json, os, tempfile, shutil, time, sys
def sha(b):return hashlib.sha256(b).hexdigest()
def once(s,a,b):
 if s.count(a)!=1:raise RuntimeError("Patch count mismatch: "+repr(a[:100]))
 return s.replace(a,b,1)
def load_plan():
 plan=json.loads(zlib.decompress(base64.b64decode(PLAN_B64)).decode())
 allowed={p+'experiencias/'+s+'/index.html' for p in ('','pt/','en/','fr/') for s in ('pedra-bonita','pequena-africa','aquario-boulevard','maracana-experience')}
 allowed.add('fr/experiencias/index.html')
 allowed.update(('fr/fr-home.js','fr/sitemap.xml'))
 if set(plan)!=allowed:raise RuntimeError('Unexpected output path')
 return plan
def main():
 plan=load_plan()
 root=Path('.').resolve()
 if root.name!='public_html':raise RuntimeError('Unexpected cwd '+str(root))
 stage=STAGE
 assert stage in ('check','pages','sitemap')
 if stage=='sitemap':
  for name,entry in plan.items():
   if name=='fr/sitemap.xml':continue
   if sha(Path(name).read_bytes())!=entry['after']:raise RuntimeError('Page not at reviewed target '+name)
 selected={n:v for n,v in plan.items() if (stage=='check' or (n=='fr/sitemap.xml')==(stage=='sitemap'))}
 contents={}
 for n,e in selected.items():
  path=Path(n)
  if any(p.is_symlink() for p in [path]+list(path.parents) if p!=Path('.')):raise RuntimeError('Unexpected symlink '+n)
  if e['before'] is None:
   if path.exists():raise RuntimeError('New path exists: '+n)
   b=zlib.decompress(base64.b64decode(e['new_zlib']))
  else:
   original=path.read_bytes()
   if sha(original)!=e['before']:raise RuntimeError('Source SHA changed: '+n)
   s=original.decode()
   for a,v in e['patches']:s=once(s,a,v)
   b=s.encode()
  if sha(b)!=e['after']:raise RuntimeError('Target SHA mismatch '+n)
  contents[n]=b
 print('PREFLIGHT PASS',len(contents),'files',stage)
 if stage=='check':return
 backup=root.parent/'release-backups'/('fr-experiences-batch2-20261221-'+stage+'-'+str(time.time_ns() if hasattr(time,'time_ns') else int(time.time()*1e9)))
 backup.mkdir(parents=True,exist_ok=False)
 for name,b in contents.items():
  p=Path(name)
  if p.exists():
   dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(str(p),str(dest))
 def atomic(p,b,mode=0o644):
  p.parent.mkdir(parents=True,exist_ok=True)
  fd,temp=tempfile.mkstemp(prefix='.ec-release-',dir=str(p.parent))
  try:
   with os.fdopen(fd,'wb') as f:f.write(b)
   os.chmod(temp,mode)
   os.replace(temp,str(p))
  finally:
   if os.path.exists(temp):os.unlink(temp)
 changed=[]
 try:
  for name,b in contents.items():
   p=Path(name);mode=p.stat().st_mode & 0o777 if p.exists() else 0o644
   atomic(p,b,mode);changed.append(name)
  for name,b in contents.items():
   if sha(Path(name).read_bytes())!=plan[name]['after']:raise RuntimeError('Post-write verification failed '+name)
 except Exception:
  for name in reversed(changed):
   p=Path(name);prior=backup/name
   if prior.exists():atomic(p,prior.read_bytes(),prior.stat().st_mode&0o777)
   else:
    dest=backup/'uncommitted'/name;dest.parent.mkdir(parents=True,exist_ok=True);p.rename(dest)
  raise
 print('PUBLISHED',len(changed),'files; backup',str(backup.relative_to(root.parent)))
 for name in changed:print(name,plan[name]['after'])
if __name__=='__main__':main()
