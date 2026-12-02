#!/usr/bin/env python3
"""Create an explicitly private French preview from an existing locale build."""
import argparse
import copy
from hashlib import sha1
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from lxml import html

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://www.ernestinhocarioca.com.br'
ROUTES = (
    '/', '/guia/', '/guia/apps/', '/guia/dinero/', '/guia/permanencia/',
    '/gastronomia/carretao-ipanema/', '/gastronomia/ct-boucherie/',
    '/gastronomia/belmonte-copa/', '/gastronomia/belmonte-ipanema/', '/gastronomia/polvo-marisqueria/',
    '/gastronomia/nido-ristorante/', '/gastronomia/corrientes-348/', '/gastronomia/praia-skol-copa/',
    '/gastronomia/rotisseria-sirio-libanesa/', '/gastronomia/casa-feijoada/', '/gastronomia/ocya-leblon/',
    '/gastronomia/faenza-copacabana/', '/gastronomia/nino-cucina-ipanema/', '/gastronomia/koral/',
    '/gastronomia/brota/', '/gastronomia/noa-ipanema/', '/gastronomia/bar-do-mineiro/',
    '/gastronomia/spicy-fish/', '/gastronomia/amendoeira/', '/gastronomia/dumare/',
    '/gastronomia/k08/', '/gastronomia/delirio-tropical-rio-sul/', '/gastronomia/fogo-de-chao-botafogo/',
    '/gastronomia/quartinho/', '/gastronomia/deck-buffet/', '/gastronomia/pavao-azul/',
    '/gastronomia/boa-praca-ipanema/', '/gastronomia/babbo-osteria/', '/gastronomia/bb-lanches/',
    '/gastronomia/bar-madrid/', '/gastronomia/classico-beach-club-urca/', '/gastronomia/kilograma-centro/',
    '/gastronomia/proa/', '/gastronomia/elena/', '/gastronomia/sud-passaro-verde/',
    '/gastronomia/labuta-bar/', '/gastronomia/casa-201/', '/gastronomia/angu-do-gomes/',
)
GUIDE_ROUTES = (
    '/guia/accesibilidad/', '/guia/aeropuertos/', '/guia/alquiler-auto/',
    '/guia/consulados/', '/guia/cpf/', '/guia/documentos/', '/guia/donde-alojarse/',
    '/guia/emergencias/', '/guia/internet/', '/guia/menores/',
    '/guia/pix/', '/guia/mes-a-mes/', '/guia/guarda-equipaje/',
    '/guia/seguro/', '/guia/terminales/', '/guia/vacunas/', '/guia/viajar-solo/',
)
TIPS_ROUTES = (
    '/consejos/', '/consejos/20-consejos/', '/consejos/50-preguntas/',
    '/consejos/atardeceres-inolvidables/', '/consejos/electricidad-adaptadores/',
    '/consejos/errores-rio/', '/consejos/estado-del-mar-playas/', '/consejos/lluvia/',
    '/consejos/maletas-rio/', '/consejos/mascotas-rio/', '/consejos/nadie-explica/',
    '/consejos/perfiles-viajero/', '/consejos/playa-barracas-quiosques/',
    '/consejos/que-hacer-cada-dia/', '/consejos/recorrido-zona-portuaria/',
    '/consejos/revisar-alojamiento/', '/consejos/rio-1-a-7-dias/', '/consejos/rodizio/',
    '/consejos/seguro-viaje/', '/consejos/servicios-practicos/', '/consejos/sol-calor/',
    '/consejos/souvenirs/', '/consejos/trampas-turista/',
    '/consejos/portugues/', '/consejos/supermercados/',
)
TRANSPORT_ROUTES = (
    '/transportes/bonde-santa-teresa/',
    '/transportes/terminal-gentileza/',
    '/transportes/barcas/',
    '/transportes/vlt/',
    '/transportes/alquiler-vehiculo/',
    '/transportes/onibus/',
    '/transportes/trenes/',
    '/transportes/uber/',
    '/transportes/metro/',
    '/transportes/brt/',
    '/transportes/bicicletas/',
    '/transportes/',
)
ROUTES += GUIDE_ROUTES + TIPS_ROUTES + TRANSPORT_ROUTES
FR_COPY = ROOT / 'assets/js/translations/fr'
CULTURE_ROUTES = tuple(dict.fromkeys(entry['route'] for entry in json.loads(
    (FR_COPY / 'cultura-paralelo-manifest.json').read_text())['scope']))
PHOTO_ROUTES = ('/fotografia/',)
SHOPPING_ROUTES = (
    '/compras/mercados-populares/',
    '/compras/ferias/',
    '/compras/shoppings/',
    '/compras/',
    '/compras/feira-saens-pena/',
    '/compras/feira-das-yabas/',
    '/compras/shopping-tijuca/',
    '/compras/feira-noturna-copacabana/',
    '/compras/rio-sul/',
    '/compras/mercadao-madureira/',
    '/compras/feira-sao-cristovao/',
    '/compras/uruguaiana/',
    '/compras/mercado-sao-pedro/',
    '/compras/norte-shopping/',
    '/compras/praca-lido/',
    '/compras/feira-organica-gloria/',
    '/compras/cadeg/',
    '/compras/feira-hippie-ipanema/',
    '/compras/praca-xv/',
    '/compras/lavradio/',
    '/compras/village-mall/',
    '/compras/nova-america/',
    '/compras/feira-nocturna-copacabana/',
    '/compras/shopping-leblon/',
    '/compras/botafogo-praia-shopping/',
    '/compras/downtown/',
    '/compras/barrashopping/',
    '/compras/fashion-mall/',
    '/compras/metropolitano-barra/',
    '/compras/parkjacarepagua/',
    '/compras/saara/',
    '/compras/feira-da-gloria/',
)
ROUTES += CULTURE_ROUTES + PHOTO_ROUTES + SHOPPING_ROUTES
RUNTIME = '/assets/js/fr-preview.js'


def preview_url(prefix, path):
    prefix = prefix.rstrip('/')
    return prefix + ('/' if path == '/' else path) if prefix else path


def mark_noindex(document):
    head = document.find('head')
    if head is None:
        raise ValueError('Preview page has no head element')
    for name in ('robots', 'googlebot'):
        nodes = document.xpath(f'//head/meta[translate(@name, "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")="{name}"]')
        if nodes:
            nodes[0].set('content', 'noindex,follow')
            for duplicate in nodes[1:]:
                duplicate.drop_tree()
        else:
            head.append(html.Element('meta', name=name, content='noindex,follow'))


def remove_preview_assistant(document):
    for element in document.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," ec-cariocia ")]'):
        element.drop_tree()


def rewrite_preview_urls(document, source_route, url_prefix):
    if not url_prefix:
        return
    prefix = url_prefix.rstrip('/')
    for element in document.iter():
        for attribute in ('href', 'src', 'poster', 'action', 'data-src', 'data-lazy-src', 'data-original'):
            raw = element.get(attribute)
            if not raw:
                continue
            parts = urlsplit(raw)
            if parts.scheme or parts.netloc or not parts.path or parts.path.startswith('//'):
                continue
            if parts.path == prefix or parts.path.startswith(prefix + '/'):
                continue
            resolved = urlsplit(urljoin('https://preview.invalid' + source_route, raw))
            path = preview_url(prefix, resolved.path)
            element.set(attribute, urlunsplit(('', '', path, resolved.query, resolved.fragment)))
        srcset = element.get('srcset')
        if srcset and not srcset.lstrip().lower().startswith('data:'):
            candidates = []
            for candidate in srcset.split(','):
                pieces = candidate.strip().split()
                if not pieces:
                    continue
                source = pieces[0]
                source_parts = urlsplit(source)
                if source_parts.scheme or source_parts.netloc or not source_parts.path:
                    candidates.append(candidate.strip())
                    continue
                resolved = urlsplit(urljoin('https://preview.invalid' + source_route, source))
                staged = urlunsplit(('', '', preview_url(prefix, resolved.path), resolved.query, resolved.fragment))
                candidates.append(' '.join((staged, *pieces[1:])))
            element.set('srcset', ', '.join(candidates))
TRANSLATABLE = (
    '//title/text()|//body//text()[not(ancestor::script or ancestor::style or ancestor::svg or ancestor::template)]'
    '|//body//@alt|//body//@aria-label|//body//@title|//body//@placeholder'
    '|//head/meta[@name="description" or @name="twitter:title" or @name="twitter:description"'
    ' or @property="og:title" or @property="og:description" or @property="og:image:alt"]/@content'
)
LANGS = (('', 'es', 'Español'), ('/pt', 'pt-BR', 'Português (Brasil)'), ('/en', 'en', 'English'))


def route_file(root, route):
    return root / route.lstrip('/') / 'index.html'


def read_page(path):
    return html.parse(str(path), parser=html.HTMLParser(encoding='utf-8')).getroot()


def save_page(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(html.tostring(document, encoding='utf-8', doctype='<!doctype html>'))


def french_link(route, url_prefix=''):
    link = html.Element('a', href=preview_url(url_prefix, '/fr' + route), lang='fr')
    link.set('data-fr-preview-choice', '')
    link.text = '🇫🇷 Français'
    return link


def add_selector(document, route, french=False, url_prefix=''):
    document.set('data-ec-locale-routes', 'true')
    document.set('data-fr-preview-prefix', url_prefix.rstrip('/'))
    document.set('data-fr-preview-href', preview_url(url_prefix, '/fr' + route))
    groups = (
        ('//*[@data-ec-desktop-language-group]', 'ec-desktop-language-choice'),
        ('//*[contains(concat(" ",normalize-space(@class)," ")," ec-mobile-language-row ")]', 'ec-language-choice'),
    )
    for selector, css_class in groups:
        group = document.xpath(selector)[0]
        link = french_link(route, url_prefix)
        link.set('data-desktop-language', 'FR')
        link.set('class', css_class + (' is-active' if french else ''))
        link.set('style', 'text-decoration:none;white-space:nowrap')
        if french:
            group.set('aria-label', 'Langue actuelle : français. Changer de langue')
            link.set('aria-current', 'page')
            for choice in group.xpath('./a'):
                choice.attrib.pop('aria-pressed', None)
                choice.set('class', choice.get('class', '').replace(' is-active', ''))
        group.append(link)
    style = html.Element('style')
    style.text = '@media(max-width:900px){[data-fr-preview-href] [data-ec-desktop-language-group]{display:none!important}}'
    document.find('head').append(style)
    document.find('body').append(html.Element('script', type='module', src=RUNTIME))


def translate_nodes(document, lookup, skip_ids=()):
    skip_ids = set(skip_ids)
    for value in document.xpath(TRANSLATABLE):
        parent = value.getparent()
        chain = (parent, *parent.iterancestors()) if parent is not None else ()
        if any(element.get('id') in skip_ids - {'mainText'} for element in chain):
            continue
        if 'mainText' in skip_ids and any(element.get('id') == 'mainText' for element in chain):
            paragraph = next((element for element in chain if element.getparent() is not None and element.getparent().get('id') == 'mainText'), None)
            if paragraph is not None and paragraph.tag == 'p':
                continue
        original = str(value)
        key = ' '.join(original.split())
        if not key or not any(char.isalpha() for char in key):
            continue
        replacement = original[:len(original) - len(original.lstrip())] + lookup(key)
        replacement += original[len(original.rstrip()):]
        element = value.getparent()
        if value.is_attribute:
            element.set(value.attrname, replacement)
        elif value.is_tail:
            element.tail = replacement
        else:
            element.text = replacement


def update_urls(document, route, lookup, routes, url_prefix=''):
    canonical = ORIGIN + '/fr' + route
    document.xpath('//link[@rel="canonical"]')[0].set('href', canonical)
    for link in document.xpath('//head/link[@rel="alternate"][@hreflang]'):
        link.drop_tree()
    for meta in document.xpath('//meta[@name="robots" or @name="googlebot"]'):
        meta.drop_tree()
    document.find('head').append(html.Element('meta', name='robots', content='noindex, follow'))
    for meta in document.xpath('//meta[@property="og:url" or @property="og:locale"]'):
        meta.set('content', canonical if meta.get('property') == 'og:url' else 'fr_FR')
    for script in document.xpath('//script[@type="application/ld+json"]'):
        data = json.loads(script.text)
        if data.get('@type') == 'WebPage':
            data.update(url=canonical, inLanguage='fr', name=lookup(data['name']),
                        description=lookup(data['description']))
        if data.get('@type') == 'BreadcrumbList':
            for item in data['itemListElement']:
                item['name'] = lookup(item['name'])
                target = urlsplit(item['item']).path
                if target in routes:
                    item['item'] = ORIGIN + '/fr' + target
        script.text = json.dumps(data, ensure_ascii=False).replace('<', r'\u003c')
    for link in document.xpath('//body//a[@href]'):
        if link.get('hreflang') or link.get('data-fr-preview-choice') is not None:
            continue
        raw = link.get('href')
        url = urlsplit(raw)
        if not url.scheme and not url.netloc and url.path.startswith('/'):
            if url.path in routes:
                link.set('href', preview_url(url_prefix, '/fr' + url.path))
            elif url.path.endswith('/'):
                link.set('href', urlunsplit(url._replace(path=preview_url(url_prefix, url.path))))
                link.set('title', 'Cette page est disponible en espagnol.')
        if url.netloc == 'wa.me' and dict(parse_qsl(url.query)).get('text'):
            link.set('href', urlunsplit(url._replace(query=urlencode({
                'text': 'Bonjour Ernestinho, je voudrais découvrir Rio avec vous.',
            }))))


def restore_preview_media(document, route):
    if route == '/guia/pix/':
        for figure in document.xpath('//figure[starts-with(normalize-space(text()), "img src=")]'):
            image = html.fragment_fromstring('<' + figure.text.strip())
            if image.tag != 'img':
                raise ValueError('Unexpected malformed Pix illustration')
            figure.text = None
            figure.insert(0, image)


PORTUGUESE_ROUTE = '/consejos/portugues/'
SUPERMARKETS_ROUTE = '/consejos/supermercados/'


def checked_source(path, expected):
    raw = (ROOT / path).read_bytes()
    if sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != expected:
        raise ValueError(f'{path}: source has changed since the French editorial review')
    return raw.decode()


def portuguese_preview():
    localized = json.loads((FR_COPY / 'consejos-portugues-80-frases-paralelo.json').read_text())
    original = json.loads(checked_source('assets/data/portugues-util.json', localized['source_data_sha']))
    module = checked_source('assets/js/portugues-util.js', localized['source_module_sha'])
    book = {}
    ui = localized['ui']
    for key, french in [('✨ Todas', '✨ ' + ui['all']), ('🔊 Escuchar', '🔊 ' + ui['listen']),
                        ('🐢 Lento', '🐢 ' + ui['slow']), ('Categorías de frases', ui['filtersAria'])]:
        book[key] = french
    for category, translated in zip(original['categories'], localized['categories'], strict=True):
        if category['id'] != translated['id']:
            raise ValueError('Portuguese phrase categories are out of sync')
        book[f"{category['icon']} {category['es']}"] = category['icon'] + ' ' + translated['fr']
        category['es'] = translated['fr']
    for phrase, translated in zip(original['phrases'], localized['phrases'], strict=True):
        if (phrase['id'], phrase['pt'], phrase['es']) != (
                translated['id'], translated['pt_original'], translated['es_original']):
            raise ValueError('Portuguese phrases are out of sync')
        book[phrase['pt']] = phrase['pt']
        book[phrase['es']] = translated['fr']
        phrase['es'] = translated['fr']
    for item, translated in zip(original['falseFriends'], localized['falseFriends'], strict=True):
        if item['pt'] != translated['pt']:
            raise ValueError('Portuguese false friends are out of sync')
        book[item['pt']] = item['pt']
        book['→ ' + item['es']] = '→ ' + translated['fr']
        book[item['note']] = translated['note']
        item.update(es=translated['fr'], note=translated['note'])
    # Run the original filtering and audio logic with the localized preview data.
    start = module.index('function langKey()')
    end = module.index('function cleanPhrase', start)
    module = module[module.index('const root'):start] + 'function langKey() { return "es"; }\n\n' + module[end:]
    module = module.replace('    onLanguageChange(() => {\n      stopAudio();\n      render();\n    });\n', '')
    for spanish, key in [('Todas', 'all'), ('Escuchar', 'listen'), ('Lento', 'slow'),
                         ('No encontré el audio de esta frase en Cloudinary.', 'missingAudio'),
                         ('No se pudo cargar la guía de portugués.', 'loadError')]:
        module = module.replace(json.dumps(spanish, ensure_ascii=False), json.dumps(ui[key], ensure_ascii=False))
    return book, original, module


def supermarkets_copybook():
    localized = json.loads((FR_COPY / 'consejos-supermercados-modulo-196-paralelo.json').read_text())
    source = checked_source(localized['source'], localized['source_sha'])
    entries, _ = json.JSONDecoder().raw_decode(source.removeprefix('export default ').lstrip())
    if entries['ES'].keys() != localized['keys'].keys():
        raise ValueError('Supermarket translation keys are out of sync')
    return {value: localized['keys'][key] for key, value in entries['ES'].items()}


def replace_inner_html(element, markup):
    for child in list(element):
        element.remove(child)
    element.text = None
    for fragment in html.fragments_fromstring(markup):
        if isinstance(fragment, str):
            if len(element):
                element[-1].tail = (element[-1].tail or '') + fragment
            else:
                element.text = (element.text or '') + fragment
        else:
            element.append(fragment)


def shopping_runtime_copy(document, route):
    slug = route.rstrip('/').split('/')[-1]
    data_path = FR_COPY / f'compras-{slug}-dinamico-paralelo.json'
    if not data_path.exists():
        raise ValueError(f'{route}: runtime dictionary is missing')
    data = json.loads(data_path.read_text())
    if route in ('/compras/saara/', '/compras/feira-da-gloria/') and 'runtime_D_fr' in data and 'runtime_story_fr' in data:
        runtime = data['runtime_D_fr']
        expected_keys = data['qa'].get('translated_D_keys', data['qa'].get('fr_D_keys'))
        if expected_keys is None or len(runtime) != expected_keys:
            raise ValueError(f'{route}: D translation count differs from translation QA')
        skip = []
        for key, value in runtime.items():
            targets = document.xpath(f'//*[@id="{key}"]')
            if not targets:
                continue
            target = targets[0]
            skip.append(key)
            if key in ('hours', 'cats'):
                children = list(target)
                if not isinstance(value, list) or len(children) != len(value):
                    raise ValueError(f'{route}: #{key} structure differs from translated items')
                for child, text in zip(children, value):
                    child.text = text
                    for item in list(child):
                        child.remove(item)
            else:
                target.text = value
                for child in list(target):
                    target.remove(child)
        story = document.xpath('//*[@id="story"]')
        if not story:
            raise ValueError(f'{route}: story runtime target is missing')
        story = story[0]
        paragraphs = story.xpath('./p')
        translations = data['runtime_story_fr']
        expected_story = data['qa'].get('story_fr_paragraphs', data['qa'].get('fr_story_paragraphs'))
        if expected_story is None or len(paragraphs) != expected_story or len(translations) != expected_story:
            raise ValueError(f'{route}: story paragraph count differs from translation QA/source')
        for paragraph, text in zip(paragraphs, translations):
            paragraph.text = text
            for child in list(paragraph):
                paragraph.remove(child)
        return (*skip, 'story')
    if 'runtime_T_fr' not in data or 'runtime_P_fr' not in data:
        return ()
    raw = route_file(ROOT, route).read_bytes()
    source_sha = sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    if data.get('source_path') != route.lstrip('/') + 'index.html' or data.get('source_sha') != source_sha:
        raise ValueError(f'{route}: runtime copy does not match the current source HTML')
    runtime = data['runtime_T_fr']
    expected_keys = data['qa'].get('fr_T_keys')
    if expected_keys is not None and len(runtime) != expected_keys:
        raise ValueError(f'{route}: runtime section count differs from translation QA')
    for key, markup in runtime.items():
        targets = document.xpath(f'//*[@id="{key}"]')
        if not targets:
            continue
        replace_inner_html(targets[0], markup)
    paragraphs = document.xpath('//*[@id="mainText"]')
    if not paragraphs:
        raise ValueError(f'{route}: mainText runtime target is missing')
    main = paragraphs[0]
    paragraphs = main.xpath('./p')
    translations = data['runtime_P_fr']
    expected_paragraphs = data['qa'].get('fr_P_paragraphs', data['qa'].get('original_P_paragraphs'))
    if expected_paragraphs is None or len(translations) != expected_paragraphs or len(paragraphs) != expected_paragraphs:
        raise ValueError(f'{route}: runtime paragraph count differs from translation QA or source HTML')
    for paragraph, text in zip(paragraphs, translations):
        paragraph.text = text
        for child in list(paragraph):
            paragraph.remove(child)
    return ('mainText', *runtime.keys())


SCRIPT_SOURCE_LOCALE_ROUTES = {
    '/compras/rio-sul/', '/compras/feira-sao-cristovao/', '/compras/uruguaiana/',
    '/compras/praca-lido/', '/compras/feira-organica-gloria/', '/compras/cadeg/',
    '/compras/feira-hippie-ipanema/', '/compras/praca-xv/', '/compras/lavradio/',
    '/compras/village-mall/', '/compras/saara/', '/compras/feira-da-gloria/',
    '/compras/mercadao-madureira/',
}


def prerender_dynamic_source_locale(document, route, locale):
    if route not in SCRIPT_SOURCE_LOCALE_ROUTES:
        return
    source = read_page(route_file(ROOT, route))
    scripts = [node.text or '' for node in source.xpath('//script')
               if any(f'const {name}=' in (node.text or '')
                      for name in ('D', 'T', 'story', 'S', 'A'))]
    if not scripts:
        raise ValueError(f'{route}: multilingual D/T script is missing')
    data = {}
    for script in scripts:
        result = subprocess.run(
            ['node', str(ROOT / 'scripts/extract_inline_locale_data.mjs')],
            input=script, text=True, capture_output=True, check=True)
        data.update(json.loads(result.stdout))
    dictionary = data.get('D') or data.get('T')
    localized = dictionary.get(locale)
    if localized is None:
        raise ValueError(f'{route}: D/T dictionary has no {locale} locale')
    for key, value in localized.items():
        targets = document.xpath(f'//*[@id="{key}" or @data-k="{key}" or @data-i="{key}"]')
        if not targets:
            continue
        target = targets[0]
        if isinstance(value, list):
            children = list(target)
            if len(children) != len(value):
                raise ValueError(f'{route}: #{key} item count differs in {locale}')
            for child, text in zip(children, value):
                child.text = text
                for item in list(child):
                    child.remove(item)
        else:
            target.text = value
            for child in list(target):
                target.remove(child)
    story_pair = data.get('A')
    if story_pair and locale in story_pair:
        for key, value in zip(('story2a', 'story2b'), story_pair[locale], strict=True):
            targets = document.xpath(f'//*[@data-i="{key}"]')
            if len(targets) != 1:
                raise ValueError(f'{route}: expected one [{key}] story paragraph')
            targets[0].text = value
            for child in list(targets[0]):
                targets[0].remove(child)
    story = data.get('story') or data.get('S')
    if story and locale in story:
        targets = document.xpath('//*[@id="story" or @id="story1"]')
        if targets:
            paragraphs = targets[0].xpath('./p')
            if len(paragraphs) != len(story[locale]):
                raise ValueError(f'{route}: story item count differs in {locale}')
            for paragraph, text in zip(paragraphs, story[locale]):
                paragraph.text = text
                for child in list(paragraph):
                    paragraph.remove(child)


def pin_script_locale(document, route, locale):
    if route not in SCRIPT_SOURCE_LOCALE_ROUTES or locale not in ('pt', 'en'):
        return
    localized_lang = 'pt-BR' if locale == 'pt' else 'en'
    replacements = 0
    pattern = r"setLang\((?:localStorage\.getItem\(['\"][\w-]+['\"]\)\s*\|\|\s*)?['\"]es['\"]\)"
    replacement = f"setLang('{locale}');document.documentElement.lang='{localized_lang}'"
    for script in document.xpath('//script[not(@src)]'):
        content = script.text or ''
        updated, count = re.subn(pattern, replacement, content)
        if count:
            script.text = updated
            replacements += count
    if replacements < 1:
        raise ValueError(f'{route}: expected a locale initializer, found {replacements}')


def french_page(source, route, copybook, routes=ROUTES, url_prefix=''):
    document = copy.deepcopy(source)
    document.set('lang', 'fr')
    document.set('data-ec-locale-routes', 'true')
    document.set('data-fr-preview-prefix', url_prefix.rstrip('/'))
    document.set('data-fr-preview', '')
    # The preview suspends Carioc-IA without changing source or non-assistant scripts.
    for element in document.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," ec-cariocia ")]'):
        element.drop_tree()
    remove_preview_assistant(document)
    for element in document.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," lang-switcher ")]'):
        element.drop_tree()
    missing = set()

    def lookup(value):
        if value not in copybook:
            missing.add(value)
        return copybook.get(value, value)

    restore_preview_media(document, route)
    runtime_skip_ids = ()
    if route.startswith('/compras/'):
        slug = route.rstrip('/').split('/')[-1]
        if (FR_COPY / f'compras-{slug}-dinamico-paralelo.json').is_file():
            runtime_skip_ids = shopping_runtime_copy(document, route)

    if route == '/guia/mes-a-mes/':
        data = json.loads(read_page(route_file(ROOT, route)).xpath('//script[@id="month-data"]')[0].text)
        for tab, heading in (('rain', 'Si llueve: cómo adaptar el día'),
                             ('heat', 'Cuando hace mucho calor')):
            panel = html.Element('section', id=f'fr-month-{tab}', hidden='')
            panel.append(html.Element('h2'))
            panel[-1].text = heading
            listing = html.Element('ul')
            for label, advice in data[tab]['es']:
                li = html.Element('li')
                title = html.Element('span')
                title.text = label
                title.tail = ' · '
                li.append(title)
                detail = html.Element('span')
                detail.text = advice
                listing.append(li)
                li.append(detail)
            panel.append(listing)
            document.xpath('//*[@id="month-extra"]')[0].append(panel)

    translate_nodes(document, lookup, runtime_skip_ids)
    if route == PORTUGUESE_ROUTE:
        document.xpath('//*[@data-portugues-app]')[0].set('data-data-url', '/assets/data/fr-portugues-preview.json')
        document.find('body').append(html.Element('script', type='module', src='/assets/js/fr-portugues-preview.js'))
    update_urls(document, route, lookup, routes, url_prefix)
    if missing:
        raise ValueError(f'{route}: missing French copy for {sorted(missing)!r}')
    mark_noindex(document)
    add_selector(document, route, french=True, url_prefix=url_prefix)
    if route in CULTURE_ROUTES:
        style = html.Element('style')
        style.text = '@media(max-width:760px){html[lang=fr] main h1,html[lang=fr] .culture-copy{overflow-wrap:anywhere}html[lang=fr] .culture-copy{min-width:0}}'
        document.find('head').append(style)
    return document


def section_copybooks(routes, section):
    scope = json.loads((FR_COPY / f'{section}-paralelo-manifest.json').read_text())['scope']
    supplements = json.loads((FR_COPY / f'{section}-preview-supplement.json').read_text())
    books = {}
    for entry in scope:
        route = entry['route']
        if route not in routes:
            continue
        raw = route_file(ROOT, route).read_bytes()
        blob = sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        if entry['source_sha'] != blob:
            raise ValueError(f'{route}: Spanish source has changed since the French editorial review')
        book = {}
        for file in entry.get('files') or entry.get('dictionaries') or [entry.get('file') or entry['dictionary']]:
            book.update(json.loads((ROOT / file).read_text()))
        books[route] = book | supplements.get(route, {})
    return books


def stage_site_runtime(output, url_prefix):
    router_path = output / 'assets/js/locale-routing.js'
    site_path = output / 'assets/js/site.js'
    if not router_path.is_file() or not site_path.is_file():
        raise ValueError('Staging source is missing site.js or locale-routing.js')
    router = router_path.read_text()
    old_route = """export function routeParts(pathname = location.pathname) {
  const match = pathname.match(/^\\/(pt|en)(?=\\/|$)/i);
  return { language: match ? match[1].toUpperCase() : 'ES', path: match ? pathname.slice(match[0].length) || '/' : pathname };
}
export function localizedPath(pathname, language) {
  const {path} = routeParts(pathname);
  return language === 'PT' ? '/pt' + path : language === 'EN' ? '/en' + path : path;
}
export function hasLocaleRoutes() {
  return document.documentElement.dataset.ecLocaleRoutes === 'true';
}
export function localeHref(language) {
  return localizedPath(location.pathname, language) + location.search + location.hash;
}"""
    new_route = """const PREVIEW_PREFIX = document.documentElement.dataset.frPreviewPrefix || '';
function withoutPreviewPrefix(pathname) {
  return PREVIEW_PREFIX && (pathname === PREVIEW_PREFIX || pathname.startsWith(PREVIEW_PREFIX + '/'))
    ? pathname.slice(PREVIEW_PREFIX.length) || '/' : pathname;
}
export function routeParts(pathname = location.pathname) {
  const normalized = withoutPreviewPrefix(pathname);
  const match = normalized.match(/^\\/(pt|en|fr)(?=\\/|$)/i);
  return { language: match ? match[1].toUpperCase() : 'ES', path: match ? normalized.slice(match[0].length) || '/' : normalized };
}
export function localizedPath(pathname, language) {
  const {path} = routeParts(pathname);
  const localized = language === 'PT' ? '/pt' + path : language === 'EN' ? '/en' + path : language === 'FR' ? '/fr' + path : path;
  return PREVIEW_PREFIX + localized;
}
export function hasLocaleRoutes() {
  return document.documentElement.dataset.ecLocaleRoutes === 'true';
}
export function localeHref(language) {
  return localizedPath(location.pathname, language) + location.search + location.hash;
}"""
    if router.count(old_route) != 1:
        raise ValueError('Unexpected locale-routing.js source; staging patch needs review')
    router = router.replace(old_route, new_route)
    old_current = '  const current = PUBLIC_ORIGIN + location.pathname;'
    if router.count(old_current) != 1:
        raise ValueError('Unexpected canonical sync in locale-routing.js')
    router = router.replace(old_current, '  const current = PUBLIC_ORIGIN + withoutPreviewPrefix(location.pathname);')
    router_path.write_text(router)

    site = site_path.read_text()
    site_lines = site.splitlines(keepends=True)
    kept_lines = []
    removed_imports = 0
    removed_calls = 0
    for line in site_lines:
        stripped = line.strip()
        if stripped.startswith('import { mountCariocIA } from ') and 'carioc-ia.js' in stripped:
            removed_imports += 1
            continue
        if 'mountCariocIA' in stripped and ('DOMContentLoaded' in stripped or stripped.startswith('else mountCariocIA')):
            removed_calls += 1
            continue
        kept_lines.append(line)
    if removed_imports != 1 or removed_calls != 2:
        raise ValueError('Expected one Carioc-IA import and its two mount calls in staging site.js')
    site = ''.join(kept_lines)
    site_path.write_text(site)


def build(source, destination, routes=ROUTES, url_prefix=''):
    if url_prefix and (not re.fullmatch(r'/[A-Za-z0-9][A-Za-z0-9._/-]*', url_prefix)
                       or '//' in url_prefix or '..' in url_prefix or url_prefix.endswith('/')):
        raise ValueError('Staging URL prefix must be one safe absolute path without a trailing slash')
    if destination.exists() or destination == ROOT or ROOT in destination.parents or source in destination.parents:
        raise ValueError('Use a new preview directory outside the three-language build.')
    manifest = json.loads((source / 'locale-manifest.json').read_text())
    if (source / 'fr').exists():
        raise ValueError('Expected an ES/PT/EN build without French routes.')
    copybook = json.loads((FR_COPY / 'piloto-rio.json').read_text())
    books = {}
    for section, candidates in (('guia', GUIDE_ROUTES), ('consejos', TIPS_ROUTES),
                                ('transportes', TRANSPORT_ROUTES), ('cultura', CULTURE_ROUTES),
                                ('fotografia', PHOTO_ROUTES), ('compras', SHOPPING_ROUTES)):
        selected = set(routes).intersection(candidates)
        if selected:
            books.update(section_copybooks(selected, section))
    if PORTUGUESE_ROUTE in routes:
        phrases, phrase_data, phrase_module = portuguese_preview()
        books[PORTUGUESE_ROUTE].update(phrases)
    if SUPERMARKETS_ROUTE in routes:
        books[SUPERMARKETS_ROUTE] = supermarkets_copybook() | books[SUPERMARKETS_ROUTE]
    validated = {entry['route'] for entry in manifest['routes'] if entry['indexable']}
    if any(prefix + route not in validated for route in routes for prefix, _, _ in LANGS):
        raise ValueError('Every French preview must have three indexable source counterparts.')
    french = {route: french_page(read_page(route_file(source, route)), route,
                                 copybook | books.get(route, {}), routes, url_prefix) for route in routes}
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        output = Path(temp) / 'preview'
        shutil.copytree(source, output)
        # Keep preview copies out of search results; the stage directory mirrors production routes.
        for page_path in output.rglob('index.html'):
            page = read_page(page_path)
            remove_preview_assistant(page)
            mark_noindex(page)
            save_page(page_path, page)
        stage_site_runtime(output, url_prefix)
        for route, document in french.items():
            rewrite_preview_urls(document, route, url_prefix)
            save_page(route_file(output, '/fr' + route), document)
            for prefix, _, _ in LANGS:
                counterpart = route_file(output, prefix + route)
                translated = read_page(counterpart)
                if prefix in ('/pt', '/en'):
                    prerender_dynamic_source_locale(translated, route, prefix[1:])
                    pin_script_locale(translated, route, prefix[1:])
                remove_preview_assistant(translated)
                mark_noindex(translated)
                add_selector(translated, route, url_prefix=url_prefix)
                rewrite_preview_urls(translated, prefix + route, url_prefix)
                save_page(counterpart, translated)
        shutil.copyfile(ROOT / 'scripts/fr-preview-browser.js', output / RUNTIME.lstrip('/'))
        if PORTUGUESE_ROUTE in routes:
            (output / 'assets/data/fr-portugues-preview.json').write_text(json.dumps(phrase_data, ensure_ascii=False))
            (output / 'assets/js/fr-portugues-preview.js').write_text(phrase_module)
        (output / 'fr-preview-manifest.json').write_text(json.dumps({
            'publishable': False, 'sourceCommit': manifest['sourceCommit'],
            'routes': [{'route': '/fr' + route, 'source': route, 'language': 'FR',
                        'indexable': False} for route in routes],
        }, indent=2) + '\n')
        output.rename(destination)
    print(f'{len(french)} non-indexable French preview routes in {destination}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--dist', type=Path, required=True)
    cli.add_argument('--out', type=Path, required=True)
    cli.add_argument('--guide-only', action='store_true')
    cli.add_argument('--url-prefix', default='', help='Public path prefix of the isolated staging directory, e.g. /fr-preview')
    args = cli.parse_args()
    routes = tuple(route for route in ROUTES if route.startswith('/guia/')) if args.guide_only else ROUTES
    build(args.dist.resolve(), args.out.resolve(), routes, args.url_prefix)
