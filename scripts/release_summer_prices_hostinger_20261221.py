# Historical scoped release; do not run unless exact original input hashes match.
import sys
STAGE='publish' if '--publish' in sys.argv else 'check'
HASHES={"experiencias/index.html": "40b3aa9c7cf48a92103c7eb33d62d5d0e27532f3b667d2020d072bb0009002f8", "pt/experiencias/index.html": "2945e76547fdc171fe9e46473ba89f8fe1746c58d9ae0094fdcfb424a95f57aa", "en/experiencias/index.html": "3f0a45973a9e1aa6b5e15c2617b28fa0bac4a9316b245f7d1d01077a7074e6f8", "fr/experiencias/index.html": "9b94a1eddd306f09e75080571a9a4ebd47554020113665af7981dbfb59fb736f", "index.html": "e619b38f05479d0305dc27832b38968ca6394801a9783768c9876772597b5c19", "pt/index.html": "c76622c0de208182ab95a8fb3ed4b2417af5b758f71ad9f8dbd1c5ff7b5dd1e0", "en/index.html": "7d42366debf67c072c634024a354f9e2ec12550940f72749ff4f6b9c46c01255", "fr/index.html": "ba9def3d7a7c3b6c9aada9b3115f3577ab382c6acfb72a7c668cf31d8017bcc2", "assets/js/modules/home.js": "48e9c566583ff27421bd3acf355048d663a8ad5d6a185df0e2c4e2bc4414cd78", "assets/js/attraction-booking.js": "66bb79edc32a78ab67ac552c25d52b1449b53423bc4121ed6be403e6fb7fd633", "assets/js/seo-metadata.js": "e38c8225ffcb0d5043ba710421107f2ca1b18dd97093c5c67c39346ffae4827a", "assets/js/translations/chunks/encyclopedia-experiencias-maracana-experience.js": "cdc7dc3c49b42ce086a423e74252df2b32294533f4c5b966c1928dd5bb5e0ac5", "experiencias/full-day-rio/index.html": "3738d58b65c17069577c8b1c70cbd1eef050a79fa38c6ee54259914150cb5d5f", "experiencias/cristo-city-tour/index.html": "66b2684f5cd07d5d6582d983fd7aa46281590acb67df7e620d0bd86b8378ea38", "experiencias/angra-ilha-grande/index.html": "90cf6d6b0f97ac1ae58b8302c42ecc84d95a675c24aa0a416f8abf33e2a3e568", "experiencias/arraial-do-cabo/index.html": "5138bf120fad9a4a2ae9d7cffb95d257f0175ce68b70c79b8f41cb019424517f", "experiencias/buzios/index.html": "f4a68c17d0978c39c3b0788dc47746a18128d43e4ffc060a4d9c576ead9b7694", "experiencias/vuelo-en-parapente/index.html": "7169cd31b8d852e3c86f4bc48f24174dde3efc52d3db3004b9775f63854535b6", "experiencias/ala-delta/index.html": "25b60360f3c104c30ab9ad5aed1eac8015c35e20d2e6c1c1473e7f3e88547f25", "experiencias/rocinha/index.html": "ccf20666a47e1e0e714f62fdc5d6df0d5b9a4114cb1cc37891f029b243a00f0d", "experiencias/parasail/index.html": "d2d6167ab9c366f6ca9448421fb318bf85c00b4d1574d85cb1ad1157b3e5a90f", "experiencias/pedra-bonita/index.html": "30e52cfdd9a6199a6acba72787af928d001ae2a2e9a0839bcabfc11e0b9225c0", "experiencias/maracana-experience/index.html": "fd76dbcfcaf792ad2b9c5f5ee6cf862afd560428dddbd8b3b63d5ddb67f4f81e", "experiencias/aquario-boulevard/index.html": "87b6049d5bd621faf5a29483587394de1b30d982178085c27f59a49ce88a09ae", "experiencias/carnaval-experience/index.html": "bd5f1e9c15e27f16a79b73af25a728d679675f4682cb9d1cee427b8745da7da0", "experiencias/rio-samba-bus/index.html": "94d0cdf113dce3b540a58d927b0d64718fa273d6eac59057c929dfff18e01746", "pt/experiencias/full-day-rio/index.html": "b312b771be153b9e3c1f034ceb42183ebd574635a216dbf274bc6fcd915b4bef", "pt/experiencias/cristo-city-tour/index.html": "33d8aebe27fef851673dacf2fd0d21fb419459f68c8403eceb46779241ea7050", "pt/experiencias/angra-ilha-grande/index.html": "97e8bb12f70782e0fd176c080b0b72afa2122be62ab9596bbdaaa787b57f4ea0", "pt/experiencias/arraial-do-cabo/index.html": "737b342172a53aa3e59517d925f6663a1cb732f38bea3c91d966267e6e8feb0c", "pt/experiencias/buzios/index.html": "d74f8f5c5273cf5ce31f6e29f22d54885b9d7608cf6aaa13bc07453cc91a1c78", "pt/experiencias/vuelo-en-parapente/index.html": "eae4d5dd6843fa618c09290fb76dde3198c4a42717905297e8449593b6e1d958", "pt/experiencias/ala-delta/index.html": "44a515a0b214e1adbad16d64eecffdc0d96a43169ea15b5402991833ee6cc393", "pt/experiencias/rocinha/index.html": "28c7a0a17850119d5ebedf82900024dd61fb1c7d687fd81debd15c19b74005ba", "pt/experiencias/parasail/index.html": "83a5c46e4282d9312c6699352a61347848cefb627ac263559dd1123aaf2fb861", "pt/experiencias/pedra-bonita/index.html": "7f47f86779562a3de59e9308630e7c0ce92ccaba3a44b092a05a420129831888", "pt/experiencias/maracana-experience/index.html": "c9cad8ff233c57716b6e6fe3b505c1b3b9b996ab40bc3f60168318caba503bac", "pt/experiencias/aquario-boulevard/index.html": "8dfc17e1aec35142ebf0fc8f1e7713da3780616c1a1bacfe1a6dfcad9ce0f846", "pt/experiencias/carnaval-experience/index.html": "5b1045bb84795ddbca1be80a2b647ac62f89dedff7ef23e4aec82bb454c3cf87", "pt/experiencias/rio-samba-bus/index.html": "ae0eff34724448f468d9ef341d6836d74e88327bee5f52c11e26654169381b12", "en/experiencias/full-day-rio/index.html": "0f67f8d36a0a871b06b4de4eea80a8d7532c2bda09ccdba2a2b376a952ebc901", "en/experiencias/cristo-city-tour/index.html": "c73511b51b00d428e07218b889047a471574ca1e8e655b0280be5fb47177d050", "en/experiencias/angra-ilha-grande/index.html": "cbc4b317d9adbef12242a32a2abe28912f2eb330228dc1281eae7565518f8de1", "en/experiencias/arraial-do-cabo/index.html": "5a45679e2a694cddd7abad9cf750b147c89a435a48f6447fc84fce9ae637de96", "en/experiencias/buzios/index.html": "547e108bd8a7bb2ffd5100325f23e9adee2ba44a68731cd86bac1c44d46e0683", "en/experiencias/vuelo-en-parapente/index.html": "ee77eae6bafe317e20aea2c9691e69eef248a96a52095ef5540d1e1bd8634e14", "en/experiencias/ala-delta/index.html": "3f526c1210e64e18a3898d2b8c21893b82578a55711192744fef887751381f2a", "en/experiencias/rocinha/index.html": "f10e0eaaf9e3ad79d1133a9be212adf8291d9b5b2ef3b31aeb016d10e16c76a9", "en/experiencias/parasail/index.html": "f612e2a94ff91d43b86514886860e9ae3e68b2fbacc491a78e24c01a37bfdafc", "en/experiencias/pedra-bonita/index.html": "274f62f21f033140087a846605039d556e34f1e4494bde814e48e4fa69ca5d47", "en/experiencias/maracana-experience/index.html": "2d28f8adc8199fd8b7b3d9446eec27c0492b7ce8469a801bb4ac1d0be6a7a2de", "en/experiencias/aquario-boulevard/index.html": "ae4289fda5ed7731989956e66df5f1a77491dacc2caab62f5a22b5023c849af7", "en/experiencias/carnaval-experience/index.html": "66596a17bc2afb3c99bc0703f8d5a5e0f4873deebfe08e5a8cd340c8a872c135", "en/experiencias/rio-samba-bus/index.html": "16028d17cc8ebefd6b45853d5cb6787272b66884067ac5f063f58bc380e1baaf", "fr/experiencias/full-day-rio/index.html": "7963d2acfb8bbc403e07d0b1e1d55a20fc9fa39c818e1322c33e6c4234f075bf", "fr/experiencias/cristo-city-tour/index.html": "2859c748631c2084cea765793dd815dc8dbe1d458ad7fd733eca9e218c6a1423", "fr/experiencias/angra-ilha-grande/index.html": "30d454174d214217afc3e0346b8fcbb1f602b88e4656005ce9d11a14107fe33c", "fr/experiencias/arraial-do-cabo/index.html": "50b7b151931c9da1aa7b84d0364d6e859c5f7c5d99e39888882b302086f0b29e", "fr/experiencias/buzios/index.html": "3ffc5fc020a0ceb77ccca95b15abe4aa88e0eeabb797091e650887067bd31494", "fr/experiencias/vuelo-en-parapente/index.html": "6a5ed9e3008add185bcac852a27c8fa25ff82cbc6e20728598cf26d8ae22b39a", "fr/experiencias/rocinha/index.html": "a0b5168b2e15b4ed6fd1377a6a9d48a1d887d3d609d022256035ffb571d03423", "fr/experiencias/parasail/index.html": "376ec80f7a31bf7b7927dd4c86515c1888ae75256d484d7bd899f102e84d399a", "fr/experiencias/pedra-bonita/index.html": "0aaede5978037283c82395fdef2773d1ecec6faf6aab8cf3bd6ff11c76ae4b11", "fr/experiencias/maracana-experience/index.html": "3cf3583504fc173a465646cf1c64990360e166a6e0f58c1505f2409bc690172b", "fr/experiencias/aquario-boulevard/index.html": "e930366b551d73ce7b130740563478dca0ec0414e41812154e1f48d481fd1baf", "fr/experiencias/carnaval-experience/index.html": "50b5f4415269477c62bfd0028315a06353755a12720bc286fc9b70ea0e9233eb", "fr/experiencias/rio-samba-bus/index.html": "fb63dcf7dca89e51921974ece3c51a214d27dbba9c70c2a1732fe084ee509122"}
from pathlib import Path
import re, hashlib, json, os, tempfile, shutil, time, sys, difflib
def sha(b):return hashlib.sha256(b).hexdigest()
def sub(s,a,b,n=None):
 count=s.count(a)
 if count==0 or (n is not None and count!=n):raise RuntimeError('unexpected match count '+str(count)+' '+repr(a[:100]))
 return s.replace(a,b)
def rx(s,a,b,n=None):
 s,c=re.subn(a,b,s,flags=re.S)
 if not c or (n is not None and c!=n):raise RuntimeError('unexpected regex count '+str(c)+' '+a[:100])
 return s
langs=['','pt/','en/','fr/']
dates=[
 'hasta el 21/12/2026 inclusive · R$NEW desde el 22/12/2026',
 'até 21/12/2026 inclusive · R$NEW a partir de 22/12/2026',
 'through Dec 21, 2026 inclusive · R$NEW from Dec 22, 2026',
 'jusqu’au 21/12/2026 inclus · R$NEW à partir du 22/12/2026']
old_detail={'angra-ilha-grande':('180','240'),'arraial-do-cabo':('200','270'),'buzios':('230','300'),'maracana-experience':('250','300'),'aquario-boulevard':('240','350')}
full_labels=['Tarifa de verano','Tarifa de verão','Summer rate','Tarif d’été']
per=['por persona','por pessoa','per person','par personne']
tax=['tasa','taxa','fee','taxe']
par_notes=['Tarifa publicada: R$399. Confirma las condiciones de pago y las fotos y videos antes de reservar.','Tarifa publicada: R$399. Confirme as condições de pagamento e as fotos e vídeos antes de reservar.','Published rate: R$399. Confirm payment terms, photos and videos before booking.','Tarif publié : R$399. Confirmez les conditions de paiement, les photos et les vidéos avant de réserver.']
par_span=['Por persona · consulta las condiciones de pago','Por pessoa · consulte as condições de pagamento','Per person · enquire about payment terms','Par personne · conditions de paiement sur demande']
froms=['Desde','A partir de','From','À partir de']
home_labels=[{'full-day-rio':'R$470','vuelo-en-parapente':'R$399','carnaval-experience':'Desde R$75','rio-samba-bus':'Desde R$180','arraial-do-cabo':'R$270 + tasa','angra-ilha-grande':'R$240 + tasa'}, {'full-day-rio':'R$470','vuelo-en-parapente':'R$399','carnaval-experience':'A partir de R$75','rio-samba-bus':'A partir de R$180','arraial-do-cabo':'R$270 + taxa','angra-ilha-grande':'R$240 + taxa'}, {'full-day-rio':'R$470','vuelo-en-parapente':'R$399','carnaval-experience':'From R$75','rio-samba-bus':'From R$180','arraial-do-cabo':'R$270 + fee','angra-ilha-grande':'R$240 + fee'}, {'full-day-rio':'R$470','vuelo-en-parapente':'R$399','carnaval-experience':'Dès R$75','rio-samba-bus':'Dès R$180','arraial-do-cabo':'R$270 + taxe','angra-ilha-grande':'R$240 + taxe'}]
badge_style='position:absolute;right:14px;top:14px;background:#f4c542;color:#07152d;padding:9px 13px;border-radius:12px;font-weight:950;font-size:.82rem;box-shadow:0 5px 16px #0003;max-width:78%;text-align:center;margin:0;opacity:1;z-index:4;line-height:1.2'
def badge(v):return '<span class="ec-home-price" style="'+badge_style+'">'+v+'</span>'
def detail(s,slug,i):
 if slug=='full-day-rio':
  s=sub(s,'R$440 '+dates[i].replace('NEW','470'),'R$470')
  if i==3:
   s=rx(s,r"const tarif=fecha\?\(fecha<='2026-12-21'\?'R\$440 jusqu’au 21/12/2026 inclus':'R\$470 à partir du 22/12/2026'\):'R\$470';","const tarif='R$470';",1)
   s=s.replace('<small>Tarifs selon la date</small>','<small>Tarif d’été</small>')
  assert 'R$440' not in s
 elif slug=='cristo-city-tour':
  s=sub(s,'R$255 '+dates[i].replace('NEW','300'),'R$280')
  for a,b in zip(['Tarifa según fecha','Preço conforme a data','Rates by date','Tarifs selon la date'],full_labels):
   s=s.replace('<small>'+a+'</small>','<small>'+b+'</small>')
  s=rx(s,r'<div><small>[^<>]+</small><b>R\$255</b></div><div><small>[^<>]+</small><b>R\$300</b></div>','<div style="grid-column:span 2"><small>'+full_labels[i]+'</small><b>R$280</b></div>',1)
  if i==3:s=sub(s,'R$255/personne jusqu’au 21/12/2026 inclus, puis R$300 dès le 22/12/2026','R$280/personne')
  assert 'R$255' not in s and 'R$300' not in s
 elif slug in old_detail:
  a,b=old_detail[slug];s=rx(s,r'R\$\s*'+a+r'(?!\d)','R$'+b)
  if slug in ['angra-ilha-grande','arraial-do-cabo']:
   s=rx(s,r'(?:Tarifa de baja temporada|Tarifa de baixa temporada|Low-season rate|Tarif de basse saison)',full_labels[i])
  assert not re.search(r'R\$\s*'+a+r'(?!\d)',s)
 elif slug=='ala-delta':
  s=rx(s,r'R\$\s*1[.,]350(?!\d)', 'R$1,500' if i==2 else 'R$1.500')
 elif slug=='vuelo-en-parapente':
  if i!=3:
   s=rx(s,r'<strong>[^<>]*(?:R\$299)[^<>]*(?:R\$399)[^<>]*</strong>','<strong>'+par_notes[i]+'</strong>',1)
   s=rx(s,r'<div class="pp-prices"><div><strong>R\$299</strong><span>[^<>]+</span></div><div><strong>R\$399</strong><span>[^<>]+</span></div></div>','<div class="pp-prices"><div style="grid-column:1/-1"><strong>R$399</strong><span>'+par_span[i]+'</span></div></div>',1)
  else:
   s=sub(s,'Les tarifs et les prestations incluses varient selon l’opérateur et la date. Je confirme le prix final, les photos, les vidéos et le mode de paiement avant la réservation.',par_notes[i],1)
   s=rx(s,r'<div class="pp-prices"><div><strong>Prix à confirmer</strong><span>[^<>]+</span></div><div><strong>Prix à confirmer</strong><span>[^<>]+</span></div></div>','<div class="pp-prices"><div style="grid-column:1/-1"><strong>R$399</strong><span>'+par_span[i]+'</span></div></div>',1)
  assert 'R$299' not in s
 elif slug=='carnaval-experience':
  if i!=3:
   for a,b in [('R$55','R$75'),('R$850','R$1.400'),('R$2.450','R$3.050')]:
    s=sub(s,'<strong>'+a+'</strong>','<strong>'+b+'</strong>',1)
  else:
   a='<p>Tarif actuel</p><strong>À confirmer</strong>'
   if s.count(a)!=3:raise RuntimeError('FR carnaval price cards changed')
   for b in ['R$75','R$1.400','R$3.050']:s=s.replace(a,'<p>À partir de</p><strong>'+b+'</strong>',1)
 return s
def catalog(s,i):
 vals={'full-day-rio':'R$470','cristo-city-tour':'R$280','angra-ilha-grande':'R$240 + '+tax[i],'arraial-do-cabo':'R$270 + '+tax[i],'buzios':['R$300 + taxa marinha','R$300 + taxa da Marinha','R$300 + maritime fee','R$300 + taxe maritime'][i],'vuelo-en-parapente':'R$399','ala-delta':['R$1.500','R$1.500','R$1,500','R$1.500'][i],'maracana-experience':['R$300 por persona · descuento grupos','R$300 por pessoa · desconto para grupos','R$300 per person · group discount','R$300 par personne · réduction groupes'][i],'aquario-boulevard':'R$350 '+per[i]}
 vals.update({'rio-samba-bus': home_labels[i]['rio-samba-bus']+' · '+['SOCIO AFILIADO','PARCEIRO AFILIADO','AFFILIATE PARTNER','PARTENAIRE AFFILIÉ'][i], 'carnaval-experience':home_labels[i]['carnaval-experience']+' · '+['5% DESCUENTO','5% DE DESCONTO','5% OFF','5 % DE RÉDUCTION'][i]})
 seen=set()
 def card(m):
  x=m.group();slug=re.search(r'href="(?:[^"]*/)?([^"/]+)/"',x).group(1)
  if slug not in vals:return x
  seen.add(slug);return rx(x,r'(<span class="exp-price"[^>]*>).*?(</span>)',lambda q:q.group(1)+vals[slug]+q.group(2),1)
 s=re.sub(r'<a class="exp-card"[^>]+>.*?</a>',card,s,flags=re.S)
 if seen!=set(vals):raise RuntimeError('Catalog missing '+str(set(vals)-seen))
 return s
def home(s,i):
 found=set()
 def card(m):
  x=m.group()
  r=re.search(r'(?:href|data-route)="[^"]*/experiencias/([^"/]+)/"',x)
  if not r or r.group(1) not in home_labels[i]:return x
  slug=r.group(1);found.add(slug)
  return x.replace('</a>',badge(home_labels[i][slug])+'</a>')
 s=re.sub(r'<a class="feature"[^>]+>.*?</a>',card,s,flags=re.S)
 if i!=3 and found!=set(home_labels[i]):raise RuntimeError('home cards missing '+str(set(home_labels[i])-found))
 return s
def home_js(s):
 x='const homePriceLabels = '+json.dumps(dict(zip(['es','pt','en','fr'],home_labels)),ensure_ascii=False,separators=(',',':'))+';\n'
 x+="const homePriceBadge = route => { const lang=(document.documentElement.lang||'es').toLowerCase().split('-')[0], slug=route.split('/').filter(Boolean).pop(), value=(homePriceLabels[lang]||homePriceLabels.es)[slug]; return value ? '<span class=\"ec-home-price\" style=\""+badge_style+"\">'+value+'</span>' : ''; };\n"
 s=sub(s,'const card = (item, cls, group) => {',x+'const card = (item, cls, group) => {',1)
 s=sub(s,"EXPLORAR</small></a>';", "EXPLORAR</small>' + (group === 'experience' ? homePriceBadge(route) : '') + '</a>';",1)
 return s
def booking(s):
 for a,b in [('R$430','R$470'),('R$230 sin almuerzo / R$250 con almuerzo','R$280 con almuerzo'),('R$230 sem almoço / R$250 com almoço','R$280 com almoço'),('R$230 without lunch / R$250 with lunch','R$280 with lunch'),("EN: 'Maracanã Stadium Tour', price: 'R$250'","EN: 'Maracanã Stadium Tour', price: 'R$300'"),("EN: 'AquaRio + Olympic Boulevard', price: 'R$240'","EN: 'AquaRio + Olympic Boulevard', price: 'R$350'")]:
  s=sub(s,a,b,1)
 return s
def atomic(p,b,mode):
 fd,tmp=tempfile.mkstemp(prefix='.ec-price-',dir=str(p.parent))
 try:
  with os.fdopen(fd,'wb') as f:f.write(b)
  os.chmod(tmp,mode);os.replace(tmp,str(p))
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def main():
 root=Path('.').resolve()
 assert root.name=='public_html'
 changes={}
 def add(n,fn):
  p=Path(n)
  if any(x.is_symlink() for x in [p]+list(p.parents) if x!=Path('.')):raise RuntimeError('symlink '+n)
  b=p.read_bytes()
  if sha(b)!=HASHES[n]:raise RuntimeError('Source hash changed '+n)
  x=b.decode();y=fn(x)
  if x!=y:changes[n]=(b,y.encode())
 for i,l in enumerate(langs):
  for slug in ['full-day-rio','cristo-city-tour','angra-ilha-grande','arraial-do-cabo','buzios','vuelo-en-parapente','ala-delta','maracana-experience','aquario-boulevard','carnaval-experience']:
   n=l+'experiencias/'+slug+'/index.html'
   if n not in HASHES:
    assert i==3 and slug=='ala-delta';continue
   add(n,lambda s:detail(s,slug,i))
  add(l+'experiencias/index.html',lambda s:catalog(s,i))
  add(l+'index.html',lambda s:home(s,i))
 add('assets/js/modules/home.js',home_js)
 add('assets/js/attraction-booking.js',booking)
 add('assets/js/seo-metadata.js',lambda s:s.replace('R$1.350','R$1.500').replace('R$1,350','R$1,500'))
 add('assets/js/translations/chunks/encyclopedia-experiencias-maracana-experience.js',lambda s:sub(s,'R$250','R$300',3))
 print('PREFLIGHT PASS',len(changes),'changed files')
 for n,(b,y) in changes.items():
  print(n,sha(y),len(y)-len(b))
 if STAGE=='check':
  # Print representative diffs for review, excluding long binary-like lines.
  for n in ['experiencias/index.html','experiencias/full-day-rio/index.html','experiencias/cristo-city-tour/index.html','fr/experiencias/vuelo-en-parapente/index.html','assets/js/modules/home.js','assets/js/attraction-booking.js']:
   b,y=changes[n]
   prices=lambda t: sorted(set(re.findall(r'R\$\s*[\d.,]+',t.decode())))
   print('PRICES',n,prices(b),'->',prices(y))
  return
 assert STAGE=='publish'
 backup=root.parent/'release-backups'/('summer-prices-20261221-'+str(int(time.time()*1000)))
 backup.mkdir(parents=True,exist_ok=False)
 for n,(b,y) in changes.items():
  dst=backup/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(n,str(dst))
 manifest={n:{'before':sha(b),'after':sha(y)} for n,(b,y) in changes.items()}
 (backup/'manifest.json').write_text(json.dumps(manifest,indent=2))
 done=[]
 try:
  for n,(b,y) in changes.items():
   p=Path(n)
   if sha(p.read_bytes())!=sha(b):raise RuntimeError('Concurrent change '+n)
   atomic(p,y,p.stat().st_mode&0o777);done.append(n)
  for n in done:
   if sha(Path(n).read_bytes())!=manifest[n]['after']:raise RuntimeError('Post-write mismatch '+n)
 except:
  for n in reversed(done):
   p=Path(n);atomic(p,changes[n][0],(backup/n).stat().st_mode&0o777)
  raise
 print('PUBLISHED',len(done),'files; backup',str(backup.relative_to(root.parent)))
if __name__=='__main__':main()
