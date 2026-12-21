"""Path-scoped Hostinger release, authorized by owner 2026-12-21.
Run from the live domain public_html. No root build or source guard changes.
Dry run by default; --publish writes only approved route/nav/alternate changes;
--sitemap appends one FR URL only after separate HTTP verification.
Make private backups outside public_html before replacing any file.
"""
from pathlib import Path
import argparse, hashlib, os, re, shutil, tempfile, xml.etree.ElementTree as ET
from html.parser import HTMLParser

ORIGIN = "https://www.ernestinhocarioca.com.br"
ROUTE = "/transportes/transporte-privado/"
FR = "/fr" + ROUTE
NEW = "fr/transportes/transporte-privado/index.html"
PREVIEW = "fr-qa-transport-prive-20261221/index.html"
SITEMAP = "fr/sitemap.xml"
EXPECTED = {
    "transportes/transporte-privado/index.html": "edbaf722eeed2284d1cb141b99d3f7e802c2ee69cacc0698b23041f591f4b9ff",
    "pt/transportes/transporte-privado/index.html": "65ccfeb090955a9e44d55664aac7721be1deaff8ca134a8b322ef7ac13d27820",
    "en/transportes/transporte-privado/index.html": "62156e513a8c6a34001d9a110ac3b4bba574b75e2268eaeb0260331ff9724106",
    PREVIEW: "3ac3e14040aec1977833dafbe39225e49403bddeae0c5c6be75ac5581a7e28e9",
    "fr/transportes/index.html": "cc46d44c333319b23594f54fbee8cfe264cec51be34291a9faf015a7ad7e4f4b",
    "fr/fr-home.js": "ca012bab62e046144da0cd33fb2457f73b5a15277fab4befb5934069a12f1a2b",
    SITEMAP: "dcf528539fa4e84f4f522b89cccc562c5aa7354a0e596b27fadf1b2f4c950ab1",
}
SELECTOR = """<script id="ec-transfer-fr-route">(function(){const target='/fr/transportes/transporte-privado/';const fix=()=>{for(const a of document.querySelectorAll('a[data-desktop-language="FR"],a[data-ec-language="FR"]')){if(a.getAttribute('href')!==target)a.setAttribute('href',target);}};fix();new MutationObserver(fix).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['href']});document.addEventListener('DOMContentLoaded',fix);})();</script>"""
ALT = f'<link rel="alternate" hreflang="fr" href="{ORIGIN+FR}">'
def sha(b): return hashlib.sha256(b).hexdigest()
def read_exact(name):
    b=Path(name).read_bytes()
    if sha(b)!=EXPECTED[name]:raise RuntimeError("Unexpected current SHA: "+name)
    return b.decode("utf8")
def once(s,old,new):
    if s.count(old)!=1:raise RuntimeError(f"Expected precisely one {old[:90]!r}")
    return s.replace(old,new,1)
class Facts(HTMLParser):
    def __init__(self,html):
        super().__init__();self.images=[];self.inputs=[];self.options=[];self.alts={};self.robots=[];self.pricecells=[];self._td=False;self._current=[];self.fr_selectors=[];self.canonical=[];self.feed(html)
    def handle_starttag(self,t,a):
        a=dict(a)
        if t=="img":self.images.append(a.get("src"))
        if t in ("input","select","textarea"):self.inputs.append((t,a.get("name")))
        if t=="option":self.options.append(a.get("value"))
        if t=="link" and a.get("rel")=="alternate":self.alts[a.get("hreflang")]=a.get("href")
        if t=="link" and a.get("rel")=="canonical":self.canonical.append(a.get("href"))
        if t=="meta" and a.get("name") in ("robots","googlebot"):self.robots.append(a.get("content"))
        if t=="td":self._td=True;self._current=[]
        if t=="a" and (a.get("data-desktop-language")=="FR" or a.get("data-ec-language")=="FR"):self.fr_selectors.append(a.get("href"))
    def handle_data(self,s):
        if self._td:self._current.append(s)
    def handle_endtag(self,t):
        if t=="td":self.pricecells.append("".join(self._current).strip());self._td=False
def invariant(before,after):
    a,b=Facts(before),Facts(after)
    assert a.images==b.images and a.inputs==b.inputs and a.options==b.options and a.pricecells==b.pricecells
    assert re.search(r'const tariffRows=(.*?);',before)[1]==re.search(r'const tariffRows=(.*?);',after)[1]
    return b
def release_plan():
    assert not Path(NEW).exists(),"Final route already exists"
    preview=read_exact(PREVIEW)
    # This preview was verified in the previous task. Owner has explicitly
    # approved keeping original artwork and shared widget as-is.
    assert preview.count('content="noindex,nofollow"')==2
    fr=preview.replace('content="noindex,nofollow"','content="index,follow"')
    fr,n=re.subn(r'<a href="#" hreflang="fr"',f'<a href="{FR}" hreflang="fr"',fr)
    assert n==2
    f=invariant(preview,fr)
    assert f.canonical==[ORIGIN+FR] and f.robots==["index,follow","index,follow"]
    assert f.fr_selectors==[FR,FR] and f.alts["fr"]==ORIGIN+FR
    result={NEW:fr}
    for path in list(EXPECTED)[:3]:
        s=read_exact(path)
        assert Facts(s).fr_selectors==["/fr/","/fr/"]
        h,n=re.subn(r'<a href="/fr/" hreflang="fr"',f'<a href="{FR}" hreflang="fr"',s)
        assert n==2 and "hreflang=\"fr\" href=" not in h
        h=once(h,"</head>",ALT+"</head>")
        h=once(h,"</body>",SELECTOR+"</body>")
        f=invariant(s,h)
        assert f.alts["fr"]==ORIGIN+FR and f.fr_selectors==[FR,FR]
        # Do not alter even a single original byte other than explicit additions and hrefs.
        assert h.replace(SELECTOR,"").replace(ALT,"").replace(f'<a href="{FR}" hreflang="fr"','<a href="/fr/" hreflang="fr"')==s
        result[path]=h
    hub=read_exact("fr/transportes/index.html")
    hub=once(hub,f'href="{ORIGIN+ROUTE}">Consulter le guide complet (en espagnol) →',f'href="{ORIGIN+FR}">Consulter le guide complet →')
    hub=once(hub,'/fr/fr-home.js?v=fr-public-20261115d','/fr/fr-home.js?v=fr-transport-prive-20261221')
    result["fr/transportes/index.html"]=hub
    js=read_exact("fr/fr-home.js")
    result["fr/fr-home.js"]=once(js,'  "fr/transportes/",','  "fr/transportes/",\n  "fr/transportes/transporte-privado/",')
    # Root sitemap stays untouched; verify French sitemap before publication.
    read_exact(SITEMAP)
    print("PASS: exact live SHAs; only targeted edits; all price data/images/form preserved; four FR links/alternates.")
    for n,s in result.items():print(n,sha(s.encode()))
    return result
def persist(files,stage):
    backup=Path("..")/"release-backups"/("fr-private-transfer-20261221-"+stage)
    backup.mkdir(parents=True,exist_ok=False)
    # Backup before any write. Write alongside each target, then atomically replace.
    for n in files:
        p=Path(n)
        if p.exists():
            dest=backup/n;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
    changed=[]
    try:
        for n,s in files.items():
            p=Path(n);p.parent.mkdir(parents=True,exist_ok=True)
            fd,temp=tempfile.mkstemp(prefix=".ec-release-",dir=p.parent)
            with os.fdopen(fd,"wb") as f:f.write(s.encode("utf8"))
            os.chmod(temp,0o644)
            os.replace(temp,p);changed.append(n)
    except Exception:
        # Restore only files already replaced by this transaction; no global rollback.
        for n in reversed(changed):
            p=Path(n);old=backup/n
            if old.exists():shutil.copy2(old,p)
            elif p.exists():p.rename(backup/"uncommitted-new.html")
        raise
    print("PUBLISHED",len(changed),"files; private backups retained.")
def sitemap_plan():
    fr=Path(NEW).read_text()
    facts=Facts(fr)
    assert facts.canonical==[ORIGIN+FR] and facts.robots==["index,follow","index,follow"]
    for name in list(EXPECTED)[:3]:
        assert Facts(Path(name).read_text()).alts["fr"]==ORIGIN+FR
    s=read_exact(SITEMAP)
    elem=ET.fromstring(s); ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs=[n.text for n in elem.findall("s:url/s:loc",ns)]
    assert len(locs)==175 and len(set(locs))==175 and ORIGIN+FR not in locs
    row=f"  <url>\n    <loc>{ORIGIN+FR}</loc>\n    <lastmod>2026-12-21</lastmod>\n  </url>\n"
    result=once(s,"</urlset>",row+"</urlset>")
    new=[n.text for n in ET.fromstring(result).findall("s:url/s:loc",ns)]
    assert new==locs+[ORIGIN+FR]
    print("PASS: existing 175 entries preserved; exactly one new French URL.")
    return {SITEMAP:result}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--publish",action="store_true");p.add_argument("--sitemap",action="store_true");p.add_argument("--sitemap-check",action="store_true");a=p.parse_args()
    if a.sitemap or a.sitemap_check:
        plan=sitemap_plan()
        if a.sitemap:persist(plan,"sitemap")
    else:
        plan=release_plan()
        if a.publish:persist(plan,"pages")
