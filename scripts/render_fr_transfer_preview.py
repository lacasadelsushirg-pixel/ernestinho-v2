"""Build an isolated French review page from the exact published source.
Usage: python3 scripts/render_fr_transfer_preview.py LIVE_ES_HTML OUTPUT_HTML
Requires lxml; never edits the Spanish source, live files, sitemap or guard.
"""
import hashlib, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode, quote
from lxml import html, etree

ROOT = Path(__file__).resolve().parents[1]
DICTIONARY = json.loads((ROOT / "assets/js/translations/fr/transporte-privado.json").read_text())
ORIGIN = "https://www.ernestinhocarioca.com.br"
ROUTE = "/transportes/transporte-privado/"
FR = "/fr" + ROUTE
SOURCE_SHA = "edbaf722eeed2284d1cb141b99d3f7e802c2ee69cacc0698b23041f591f4b9ff"

def tr(s):
    key = " ".join(s.split())
    if not key or not any(c.isalpha() for c in key):
        return s
    if key not in DICTIONARY:
        raise ValueError(f"Untranslated: {key!r}")
    return s[:len(s)-len(s.lstrip())] + DICTIONARY[key] + s[len(s.rstrip()):]

def replace_once(s, a, b):
    if s.count(a) != 1:
        raise ValueError(f"Expected exactly one match: {a!r}")
    return s.replace(a,b,1)

def main(src, output):
    raw=Path(src).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Live source changed: re-extract and review before rendering")
    doc=html.fromstring(raw.decode("utf-8"))
    symbols=("script","style","svg")
    for e in doc.iter():
        if not isinstance(e.tag,str): continue
        hidden=e.tag in symbols or any(a.tag in symbols for a in e.iterancestors())
        if not hidden:
            if e.text: e.text=tr(e.text)
            for attr in ("alt","title","placeholder","aria-label","data-ec-alt","data-ec-aria-label","data-ec-placeholder"):
                if e.get(attr): e.set(attr,tr(e.get(attr)))
            if e.tag=="meta" and (e.get("name") in ("description","twitter:title","twitter:description") or e.get("property") in ("og:title","og:description","og:image:alt")):
                e.set("content",tr(e.get("content")))
                if e.get("data-ec-content"): e.set("data-ec-content",e.get("content"))
        if e.tail and not any(a.tag in symbols for a in e.iterancestors()): e.tail=tr(e.tail)
    doc.set("lang","fr");doc.set("data-ec-fr-page","true")
    doc.attrib.pop("data-ec-locale-routes",None)
    for el in doc.xpath("//script[@data-ec-locale-bootstrap]"):
        el.text="document.documentElement.lang='fr';"
    # Keep all local paths rooted at their original destinations; in-page anchors
    # must remain within the preview. No fabricated FR routes.
    for el in doc.xpath("//base"): el.getparent().remove(el)
    fr_routes={"/","/guia/","/guia/aeropuertos/","/experiencias/","/hospedaje/","/transportes/","/transportes/uber/","/transportes/metro/","/transportes/brt/","/guia/alquiler-auto/"}
    for link in doc.xpath("//a[@href]"):
        href=link.get("href")
        if link.get("hreflang"):
            if link.get("hreflang")=="fr": link.set("href","#");link.set("aria-pressed","true"); link.set("class",link.get("class","")+" is-active")
            else: link.set("aria-pressed","false");link.set("class",link.get("class","").replace(" is-active",""))
        elif href in fr_routes: link.set("href","/fr" + href)
        elif urlsplit(href).netloc=="wa.me" and urlsplit(href).query:
            u=urlsplit(href)
            pairs=parse_qsl(u.query)
            items=[]
            for k,v in pairs:
                if k=="text":
                    if v.startswith("Hola Ernestinho"):
                        v=DICTIONARY["Hola Ernestinho, quiero conocer Río contigo."]
                    else:
                        v="Bonjour, je souhaite réserver un transfert privé ou demander un devis.\n\n🚗 Transport : privé\n📆 Date :\n👤 Nom du titulaire :\n🕛 Heure :\n✈️ Numéro de vol :\n👥 Passagers :\n🧳 Bagages :\n📍 Départ :\n🏁 Destination :\n📲 Contact :"
                items.append((k,v))
            link.set("href",urlunsplit((u.scheme,u.netloc,u.path,urlencode(items,quote_via=quote),u.fragment)))
    # Page metadata: preview cannot enter search index or sitemap.
    head=doc.find("head")
    # The live layout's mobile 1fr track otherwise expands to the table's
    # intrinsic width. Keep the existing horizontal scroll inside the table.
    style=etree.SubElement(head,"style",id="ec-fr-transfer-responsive")
    style.text="@media(max-width:780px){.guide-layout{grid-template-columns:minmax(0,1fr)}.guide-layout>*,.ec-rate-group,.ec-rate-scroll{min-width:0;max-width:100%}.ec-mobile-language-row{flex-wrap:wrap}.breadcrumbs{flex-wrap:wrap}}"

    for e in doc.xpath("//link[@rel='canonical']|//meta[@property='og:url']"):
        e.set("href" if e.tag=="link" else "content",ORIGIN+FR)
    for e in doc.xpath("//meta[@property='og:locale']"):e.set("content","fr_FR")
    for name in ("robots","googlebot"):
        for e in head.xpath(f"./meta[@name='{name}']"): head.remove(e)
        etree.SubElement(head,"meta",name=name,content="noindex,nofollow")
    etree.SubElement(head,"link",rel="alternate",hreflang="fr",href=ORIGIN+FR)
    for e in doc.xpath("//script[@type='application/ld+json']"):
        j=json.loads(e.text)
        if j.get("@type")=="Article":
            for key in ("headline","description"):j[key]=tr(j[key])
            j["inLanguage"]="fr";j["url"]=ORIGIN+FR
        if j.get("@type")=="BreadcrumbList":
            for item in j["itemListElement"]:
                item["name"]=tr(item["name"]); item["item"]=item["item"].replace(ORIGIN,ORIGIN+"/fr",1)
        e.text=json.dumps(j,ensure_ascii=False,separators=(",",":"))
    for e in doc.xpath("//script[not(@type) and not(@data-ec-locale-bootstrap)]"):
        s=e.text or ""
        if "const messages=" in s:
            # The initial CTA has already been localized in the HTML. Preserve
            # the update behavior, targeting that same French WhatsApp message.
            e.text="(function(){const a=document.getElementById('transfer-whatsapp');if(a){const href=a.getAttribute('href');const update=()=>{a.href=href;};new MutationObserver(update).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});}})();"
        elif "const tariffRows=" in s:
            # Exact translations of labels; tariff matrix and calculation code
            # are deliberately left untouched.
            label_re=r'const labels=(\[.*?\]);'
            m=re.search(label_re,s)
            if not m:raise ValueError("Missing form labels")
            labels=json.loads(m[1])
            labels=[tr(v) for v in labels]
            s=replace_once(s,m[0],"const labels="+json.dumps(labels,ensure_ascii=False,separators=(",",":"))+";")
            for key in ("Selecciona el trayecto, vehículo y fecha para ver el valor de referencia.","Consulta el valor y la disponibilidad antes de reservar.","Valor de referencia: R$ "," · sujeto a confirmación"):
                s=s.replace(json.dumps(key,ensure_ascii=False),json.dumps(DICTIONARY[key],ensure_ascii=False))
            e.text=s
        elif "const banners=" in s:
            # Existing approved Spanish artwork is preserved (no FR asset
            # available); French labels and alt text are already rendered.
            e.text="(function(){/* Approved banner artwork and localized labels are kept exactly as rendered. */})();"
        elif "Video de transportes de Ernestinho Carioca en Instagram" in s:
            e.text=replace_once(s,"Video de transportes de Ernestinho Carioca en Instagram",DICTIONARY["Video de transportes de Ernestinho Carioca en Instagram"])
    # Keep original widget markup and scripts; shared Carioc-IA FR is a
    # separate known runtime limitation, so preview is not indexable.
    candidate=html.tostring(doc,encoding="unicode",doctype="<!doctype html>")
    before=html.fromstring(raw.decode("utf-8"))
    def attrs(d,query,attr):return [e.get(attr) for e in d.xpath(query)]
    assert attrs(before,"//img","src")==attrs(doc,"//img","src")
    assert attrs(before,"//form//input|//form//select|//form//textarea","name")==attrs(doc,"//form//input|//form//select|//form//textarea","name")
    assert attrs(before,"//option","value")==attrs(doc,"//option","value")
    assert [" ".join(e.text_content().split()) for e in before.xpath("//td")]==[" ".join(e.text_content().split()) for e in doc.xpath("//td")]
    assert re.search(r'const tariffRows=(.*?);',raw.decode())[1]==re.search(r'const tariffRows=(.*?);',candidate)[1]
    assert attrs(before,"//script[@src]","src")==attrs(doc,"//script[@src]","src")
    Path(output).write_text(candidate,encoding="utf-8")
    print("PASS: source SHA; exact dictionary; image references; form fields/options; table price cells; tariff matrix; external scripts. Preview only.")

if __name__=="__main__":
    main(*sys.argv[1:])
