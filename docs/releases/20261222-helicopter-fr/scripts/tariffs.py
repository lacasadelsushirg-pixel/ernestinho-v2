import re,json,html
LANGS=['es','pt','en','fr']
DATA={
'es':dict(title='Tarifas de vuelos privados',group1='De 2 a 3 pasajeros',group2='Para 4 pasajeros',total='total',fromlabel='DESDE · VUELO PRIVADO',price='R$2.300 por vuelo',sub='Valor total del vuelo de 20 minutos para un grupo de 2 a 3 pasajeros.',badge='Desde R$2.300 por vuelo',door='Doors Off (sin puertas)',caption='Una ruta más amplia para disfrutar de Río.',oldcaption='La experiencia más completa.',wa=['Hola Ernestinho, quiero reservar un paseo en helicóptero.','Fecha: ____','Pasajeros: ____','Duración que me interesa: ____','Modalidad (con puertas / Doors Off): ____']),
'pt':dict(title='Tarifas de voos privativos',group1='De 2 a 3 passageiros',group2='Para 4 passageiros',total='total',fromlabel='A PARTIR DE · VOO PRIVATIVO',price='R$2.300 por voo',sub='Valor total do voo de 20 minutos para um grupo de 2 a 3 passageiros.',badge='A partir de R$2.300 por voo',door='Doors Off (sem portas)',caption='Um percurso mais amplo para aproveitar o Rio.',oldcaption='A experiência mais completa.',wa=['Olá Ernestinho, quero reservar um passeio de helicóptero.','Data: ____','Passageiros: ____','Duração desejada: ____','Modalidade (com portas / Doors Off): ____']),
'en':dict(title='Private flight prices',group1='2 to 3 passengers',group2='4 passengers',total='total',fromlabel='FROM · PRIVATE FLIGHT',price='R$2,300 per flight',sub='Total price of the 20-minute flight for a group of 2 to 3 passengers.',badge='From R$2,300 per flight',door='Doors Off',caption='A longer route to enjoy Rio.',oldcaption='The most complete experience.',wa=['Hi Ernestinho, I would like to book a helicopter flight.','Date: ____','Passengers: ____','Preferred duration: ____','Option (doors on / Doors Off): ____']),
'fr':dict(title='Tarifs des vols privés',group1='De 2 à 3 passagers',group2='Pour 4 passagers',total='au total',fromlabel='À PARTIR DE · VOL PRIVÉ',price='R$2.300 par vol',sub='Prix total du vol de 20 minutes pour un groupe de 2 à 3 passagers.',badge='À partir de R$2.300 par vol',door='Doors Off (sans portes)',caption='Un parcours plus long pour profiter de Rio.',oldcaption='L’expérience la plus complète.',wa=['Bonjour Ernestinho, je souhaite réserver un vol en hélicoptère.','Date : ____','Passagers : ____','Durée souhaitée : ____','Option (avec portes / Doors Off) : ____'])}
RATES_23=[(20,2300),(30,2650),(45,3775),(60,4900)]
RATES_4=[(20,3400),(30,3800),(45,5600),(60,6950)]
def fmt(n,lang):return 'R$'+format(n,',') .replace(',',',' if lang=='en' else '.')
def table(lang):
 d=DATA[lang]
 def item(label,n):return '<li>'+html.escape(label)+' — <b>'+fmt(n,lang)+' '+d['total']+'</b></li>'
 return '<section class="card dark"><h2>'+d['title']+'</h2><h3>'+d['group1']+'</h3><ul>'+''.join(item(str(t)+' min',v) for t,v in RATES_23)+item(d['door']+' · 30 min',3100)+'</ul><h3>'+d['group2']+'</h3><ul>'+''.join(item(str(t)+' min',v) for t,v in RATES_4)+'</ul></section>'
def detail_patches(s,lang):
 d=DATA[lang]
 dark=re.search(r'<section class="card dark">.*?</section>',s,re.S);price=re.search(r'<section class="card price"><div>.*?</div>(<button class="reserve">.*?</button>)</section>',s,re.S)
 assert dark and price
 new='<section class="card price"><div><small>'+d['fromlabel']+'</small><strong>'+d['price']+'</strong><p>'+d['sub']+'</p></div>'+price.group(1)+'</section>'
 script=re.search(r"(document\.querySelectorAll\('\.reserve'\).*?encodeURIComponent\()(\"(?:[^" + '"' + r"\\]|\\.)*\")(\).*?</script>)",s,re.S)
 # Match the inline payload alone, preserving the original handler and external assets.
 if not script:
  script=re.search(r'(encodeURIComponent\()("(?:[^"\\]|\\.)*")(\))',s[s.index("document.querySelectorAll('.reserve')"):],re.S)
 assert script,lang
 old=script.group(2)
 return [(dark.group(),table(lang)),(price.group(),new),(d['oldcaption'],d['caption']),(old,json.dumps('\n'.join(d['wa']),ensure_ascii=False))]
def catalog_patch(s,lang):
 m=re.search(r'<a class="exp-card" href="[^"]*/helicoptero/"[^>]*>.*?</a>',s,re.S)
 assert m
 old=m.group()
 new,n=re.subn(r'(<span class="exp-price">).*?(</span>)',lambda x:x.group(1)+DATA[lang]['badge']+x.group(2),old,flags=re.S)
 assert n==1
 if lang=='fr':new=new.replace('href="/experiencias/helicoptero/"','href="/fr/experiencias/helicoptero/"')
 return [(old,new)]
