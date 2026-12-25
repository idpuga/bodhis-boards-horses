#!/usr/bin/env python3
"""Generate static EN/ES catalogue pages. Run from any directory; requires lxml."""
import argparse
import json
import posixpath
import re
from copy import deepcopy
from pathlib import Path
from html import escape
from urllib.parse import quote, urlsplit
from lxml import html, etree

ROOT = Path(__file__).resolve().parents[1]
config = json.loads((ROOT/'content/site-config.json').read_text())
ORIGIN = config['origin']
BRAND = config['brand']
PHONE = config['whatsapp']
AREA = config['area_served']
BUSINESS_ID = ORIGIN+'/#business'
boards = json.loads((ROOT/'content/boards.json').read_text())
tour = json.loads((ROOT/'content/tour.json').read_text())
places = json.loads((ROOT/'content/local-guide.json').read_text())
source = (ROOT/'content/home-template.html.txt').read_text()
CONTACT_URL = html.document_fromstring(source).xpath('//section[@class="closing"]//a[contains(@href, "wa.me/")]/@href')[0]
p = argparse.ArgumentParser()
mode=p.add_mutually_exclusive_group()
mode.add_argument('--production', action='store_true', help='Explicit production build (also the default after launch).')
mode.add_argument('--preview', action='store_true', help='Explicit non-indexable development build; do not publish to main.')
args = p.parse_args()
production = args.production or (not args.preview and config['indexing']=='production')
assert not production or config['contact_confirmed'], 'Confirm contact before public indexing'
assert not production or (ROOT/'CNAME').read_text().strip()==urlsplit(ORIGIN).hostname, 'CNAME must match canonical production host'
robots = 'index,follow,max-image-preview:large' if production else 'noindex,nofollow'
def tr(lang,en,es): return en if lang=='en' else es
def esc(v): return escape(str(v), quote=True)
def rel(current,target):
    # Current and target are site-root-relative paths, all routable pages end with /.
    directory = current.rstrip('/') or '.'
    path,sep,fragment = target.partition('#')
    result = posixpath.relpath(path.rstrip('/') or '.',directory)
    if target.endswith('/') or (sep and path.endswith('/')) or not path:
        result += '/' if result != '.' else '/'
    return result+('#'+fragment if sep else '')
def route(lang,path=''): return ('' if lang=='en' else 'es/')+path
def canonical(path):return ORIGIN+'/'+path
def wa(text):return 'https://wa.me/'+PHONE.lstrip('+')+'?text='+quote(text)
def settext(e,txt):
    for child in list(e):e.remove(child)
    e.text=txt
def translated(e,lang):
    for el in e.xpath('.//*[@data-en and @data-es]'):
        settext(el,el.get('data-'+lang))
        del el.attrib['data-en'];del el.attrib['data-es']
    return e
def markup(s):return html.fragment_fromstring(s)
def replace(old,new):
    old.getparent().replace(old,new)
def img(photo,current,lang,priority=False):
    return f'<img src="{esc(rel(current,photo["src"]))}" alt="{esc(photo["alt"][lang])}" width="{photo["width"]}" height="{photo["height"]}" decoding="async" '+('fetchpriority="high"' if priority else 'loading="lazy"')+'>'
def board_title(b):return b['name']+' '+b['size']
def board_path(lang,b):return route(lang,'boards/'+b['slug']+'/')
def card(b,idx,current,lang):
    href=esc(rel(current,board_path(lang,b)))
    title=esc(b['name']);size=esc(b['size'])
    return f'<article class="board" data-size="{esc(b["category"])}" data-index="{idx}"><a class="board-photo" href="{href}" aria-label="{esc(tr(lang,"View ","Ver ")+board_title(b))}">{img(b["photos"][0],current,lang)}</a><div class="board-info"><h3><a href="{href}">{title}</a></h3><span class="size">{size}</span><a class="text-link" href="{href}">{tr(lang,"Board details","Detalles de la tabla")} →</a></div></article>'
def place_name(place,lang):
    return place.get('name_es',place['name']) if lang=='es' else place['name']
def place_card(place,lang):
    category=place['category']
    label={'stay':tr(lang,'Stay','Alojamiento'),'eat':tr(lang,'Eat','Comer'),'explore':tr(lang,'Explore','Explorar')}[category]
    name=esc(place_name(place,lang))
    maps=f'<a class="text-link" href="{esc(place["map"])}" target="_blank" rel="noopener noreferrer" aria-label="{esc(tr(lang,"Google Maps: ","Google Maps: ")+place_name(place,lang))}">Google Maps</a>'
    website=f' · <a class="text-link" href="{esc(place["website"])}" target="_blank" rel="noopener noreferrer" aria-label="{esc(tr(lang,"Website: ","Sitio web: ")+place_name(place,lang))}">{tr(lang,"Website","Sitio web")}</a>' if place.get('website') else ''
    return f'<article class="place" data-category="{esc(category)}" data-place="{esc(place["slug"])}"><div class="place-icon {esc(category)}" aria-hidden="true">{esc(place["initials"])}</div><div><p class="eyebrow">{esc(label)}</p><h3>{name}</h3><p>{esc(place["description"][lang])}</p>{maps}{website}</div></article>'
def community_place(place):
    name=esc(place['name'])
    if place.get('name_es') and place['name_es']!=place['name']:
        name+=' / '+esc(place['name_es'])
    website=f' · <a href="{esc(place["website"])}" target="_blank" rel="noopener noreferrer" aria-label="{esc("Website / Sitio web: "+place["name"])}">Website / Sitio web</a>' if place.get('website') else ''
    return f'<li data-guide-place="{esc(place["slug"])}"><a href="{esc(place["map"])}" target="_blank" rel="noopener noreferrer">{name}</a>{website} — {esc(place["description"]["en"])} / <span lang="es">{esc(place["description"]["es"])}</span></li>'
def contact_emblem(current,lang):
    label=tr(lang,'Chat with Bodhi on WhatsApp','Escribe a Bodhi por WhatsApp')
    return markup(f'<a class="contact-emblem" href="{esc(CONTACT_URL)}" target="_blank" rel="noopener noreferrer"><img src="{rel(current,"assets/bodhi-illustrated.webp")}" width="1340" height="1174" alt="Bodhi’s Boards &amp; Horses" loading="lazy" decoding="async"><span>{esc(label)} ↗</span></a>')
def add_head(doc,current,lang,title,description,image,altpath=None,schema=None):
    head=doc.find('head')
    for node in list(head):
        if node.tag=='title' or (node.tag=='meta' and (node.get('name') in ['description','robots','twitter:card'] or (node.get('property') or '').startswith('og:'))) or (node.tag=='link' and node.get('rel') in ['canonical','alternate','icon','apple-touch-icon']) or (node.tag=='script' and node.get('type')=='application/ld+json'):head.remove(node)
    def el(tag,**kw):head.append(etree.Element(tag,**kw))
    node=etree.SubElement(head,'title');node.text=title
    el('meta',name='description',content=description)
    el('meta',name='robots',content=robots)
    el('link',rel='canonical',href=canonical(current))
    if altpath is not None:
        en,es=(current,altpath) if lang=='en' else (altpath,current)
        for code,path in [('en',en),('es',es),('x-default',en)]:el('link',rel='alternate',hreflang=code,href=canonical(path))
    for key,val in {'type':'website','site_name':BRAND,'title':title,'description':description,'url':canonical(current),'image':canonical(image),'locale':'en_US' if lang=='en' else 'es_NI'}.items():el('meta',property='og:'+key,content=val)
    if altpath is not None:el('meta',property='og:locale:alternate',content=tr(lang,'es_NI','en_US'))
    el('meta',name='twitter:card',content='summary_large_image')
    el('link',rel='icon',href=rel(current,'assets/bodhi-favicon.ico'),type='image/x-icon',sizes='any')
    el('link',rel='icon',href=rel(current,'assets/bodhi-favicon-32.png'),type='image/png',sizes='32x32')
    el('link',rel='apple-touch-icon',href=rel(current,'assets/bodhi-apple-touch.png'),sizes='180x180')
    if schema:
        node=etree.SubElement(head,'script',type='application/ld+json');node.text=json.dumps(schema,ensure_ascii=False).replace('</','<\\/')
def get_doc(current,lang,altpath,home=False):
    d=html.document_fromstring(source)
    d.set('lang',lang)
    translated(d,lang)
    for e in d.xpath('//*[@id="locale"]'):
        a=etree.Element('a',id='locale',href=rel(current,altpath),attrib={'class':'locale','hreflang':tr(lang,'es','en'),'aria-label':tr(lang,'Versión en español','English version')})
        a.text=tr(lang,'ES','EN');replace(e,a)
    menu=d.xpath('//*[@id="menu"]')[0];menu.text=tr(lang,'Menu','Menú')
    d.xpath('//a[@class="skip"]')[0].text=tr(lang,'Skip to content','Saltar al contenido')
    d.xpath('//*[@id="nav"]')[0].set('aria-label',tr(lang,'Main navigation','Navegación principal'))
    for e in d.xpath('//header//a[@href]|//footer//a[@href]'):
        h=e.get('href')
        if h=='#main' and not home:e.set('href',rel(current,route(lang)))
        elif h in {'#boards','#horses','#explore'}:
            landing={'#boards':'surfboard-rentals/','#horses':'horseback-riding/','#explore':'aposentillo-guide/'}[h]
            e.set('href',rel(current,route(lang,landing)))
        elif h.startswith('#'):e.set('href',h if home else rel(current,route(lang)+'#'+h[1:]))
        elif h=='brand.html':e.set('href',rel(current,'brand.html'))
    # Main navigation and footer point to a single editable bilingual community directory.
    for parent in [d.xpath('//*[@id="nav"]')[0],d.xpath('//footer/div[2]')[0]]:
        a=etree.SubElement(parent,'a',href=rel(current,'community/'));a.text=tr(lang,'Community','Comunidad')
    # All WhatsApp links use the owner-confirmed contact. Preserve prefilled messages.
    for e in d.xpath('//a[contains(@href,"https://wa.me/")]'):
        e.set('href',re.sub(r'https://wa\.me/\d+', 'https://wa.me/'+PHONE.lstrip('+'),e.get('href')))
    footer_note=d.xpath('//footer/p[@class="prototype-note"]')[0]
    if config['contact_confirmed']:
        replace(footer_note,markup(f'<div class="contact-details"><p>{tr(lang,"Contact Bodhi","Contacta a Bodhi")}</p><a href="{esc(CONTACT_URL)}" target="_blank" rel="noopener noreferrer">WhatsApp {esc(PHONE)}</a><p>{tr(lang,"Confirm meeting point and availability directly.","Confirma el punto de encuentro y disponibilidad directamente.")}</p></div>'))
    for e in d.xpath('//header//img|//footer//img'):
        e.set('src',rel(current,e.get('src')))
        if e.get('src').endswith('assets/bodhi-original.png'):
            e.set('width','1280');e.set('height','287');e.set('decoding','async')
            if e.xpath('ancestor::footer'):e.set('loading','lazy')
    for e in d.xpath('//head/link[@rel="stylesheet"]'):
        e.set('href',rel(current,'style.css')+'?v=seo-1')
    for e in d.xpath('//script[@src]'):
        e.set('src',rel(current,'app.js')+'?v=seo-1');e.set('defer','defer')
    if not home:
        old_mark=d.xpath('//footer//div[@class="foot-brand"]/img')[0]
        replace(old_mark,contact_emblem(current,lang))
    return d
def write(d,path):
    f=ROOT/path/'index.html';f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html')+'\n')
def crumbs(cur,lang,section,label):
    parent=f'<a href="{rel(cur,route(lang,"surfboard-rentals/"))}">{tr(lang,"Surfboard rentals","Alquiler de tablas")}</a><span aria-hidden="true">/</span>' if section=='boards' else ''
    return f'<nav class="breadcrumbs" aria-label="{tr(lang,"Breadcrumb","Ruta de navegación")}"><a href="{rel(cur,route(lang))}">{tr(lang,"Home","Inicio")}</a><span aria-hidden="true">/</span>{parent}<span aria-current="page">{esc(label)}</span></nav>'
def gallery(photos,cur,lang):
    out=[]
    for i,ph in enumerate(photos):
        out.append(f'<figure><a href="{esc(rel(cur,ph["src"]))}" target="_blank" rel="noopener noreferrer" aria-label="{esc(tr(lang,"Open full photo: ","Abrir foto completa: ")+ph["alt"][lang])}">{img(ph,cur,lang,i==0)}</a><figcaption>{esc(ph["alt"][lang])} · {tr(lang,"Open full photo","Abrir foto completa")}</figcaption></figure>')
    return '<div class="detail-photos">'+''.join(out)+'</div>'
def guest_galleries(lang):
    links=''.join(f'<li><a class="text-link" href="{esc(g["url"])}" target="_blank" rel="noopener noreferrer">{esc(g["label"][lang])} ↗</a></li>' for g in tour.get('guest_galleries',[]))
    if not links:return ''
    return f'<section id="guest-photos" aria-labelledby="guest-photos-title"><h2 id="guest-photos-title">{tr(lang,"More photos from guests","Más fotos de nuestros visitantes")}</h2><p>{tr(lang,"See original horseback-riding photos and experiences shared by visitors on their review platforms.","Descubre fotos originales de las cabalgatas y experiencias compartidas por visitantes en sus plataformas de reseñas.")}</p><ul>{links}</ul></section>'
def business_schema(lang):
    # No verified street address or coordinates: do not claim an address or local-business rich-result eligibility.
    data={"@type":"Organization","@id":BUSINESS_ID,"name":BRAND,"alternateName":"Bodhi's Boards and Horse Tours","url":ORIGIN+"/","logo":canonical("assets/bodhi-illustrated.webp"),"areaServed":{"@type":"Place","name":AREA},"sameAs":[config['tripadvisor']]}
    if config['contact_confirmed']:data['telephone']=PHONE
    return data
def breadcrumb_schema(cur,lang,name,section=None):
    items=[(tr(lang,'Home','Inicio'),canonical(route(lang)))]
    if section=='boards':items.append((tr(lang,'Surfboard rentals','Alquiler de tablas'),canonical(route(lang,'surfboard-rentals/'))))
    items.append((name,canonical(cur)))
    return {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":i,"name":label,"item":url} for i,(label,url) in enumerate(items,1)]}
def service_schema(cur,lang,name,description,photos,section):
    kind=tr(lang,'Surfboard rental','Alquiler de tablas de surf') if section in {'boards','rental-hub'} else tr(lang,'Horseback riding tours','Cabalgatas')
    return {"@context":"https://schema.org","@graph":[business_schema(lang),breadcrumb_schema(cur,lang,name,section),{"@type":"Service","@id":canonical(cur)+'#service',"name":name,"serviceType":kind,"description":description,"url":canonical(cur),"image":[canonical(x['src']) for x in photos],"provider":{"@id":BUSINESS_ID},"areaServed":{"@type":"Place","name":AREA}}]}
paths=[]
for lang in ('en','es'):
    other=tr(lang,'es','en')
    cur=route(lang);alternate=route(other)
    d=get_doc(cur,lang,alternate,home=True)
    settext(d.xpath('//p[@class="hero-sub"]')[0],tr(lang,'Rent a surfboard or explore the beach on horseback in Aposentillo and Aserradores, on Nicaragua’s northern Pacific coast.','Alquila una tabla de surf o explora la playa a caballo en Aposentillo y Aserradores, en la costa norte del Pacífico de Nicaragua.'))
    # Homepage links to original asset paths and language-specific detail routes.
    for e in d.xpath('//main//img[@src]'):
        e.set('src',rel(cur,e.get('src')))
        if e.get('data-alt-'+lang) is not None:
            e.set('alt',e.get('data-alt-'+lang))
            del e.attrib['data-alt-en'];del e.attrib['data-alt-es']
    for e in d.xpath('//main//a[@class="merch-photo-link"]'):
        e.set('href',rel(cur,e.get('href')))
    closing=d.xpath('//section[@class="closing"]')[0]
    copy=etree.Element('div',attrib={'class':'closing-copy'})
    for child in list(closing):
        closing.remove(child);copy.append(child)
    closing.append(contact_emblem(cur,lang));closing.append(copy)
    grid=d.xpath('//*[@id="board-grid"]')[0]
    for x in list(grid):grid.remove(x)
    for idx,b in enumerate(boards):grid.append(markup(card(b,idx,cur,lang)))
    lead=d.xpath('//*[@id="boards"]//p[@class="lead"]')[0]
    settext(lead,tr(lang,"From compact shortboards to 9-foot longboards. Explore the quiver, view each board and ask Bodhi what’s available.","Desde tablas cortas hasta longboards de nueve pies. Explora el quiver, conoce cada tabla y consulta disponibilidad con Bodhi."))
    settext(d.xpath('//*[@id="boards"]//h2')[0],tr(lang,'SURFBOARD RENTALS.','ALQUILER DE TABLAS.'))
    lead.addnext(markup(f'<a class="detail-more" href="{rel(cur,route(lang,"surfboard-rentals/"))}">{tr(lang,"View the complete surfboard rental catalogue","Ver el catálogo completo de tablas de alquiler")} →</a>'))
    settext(d.xpath('//*[@id="boards"]//p[@class="note"]')[0],tr(lang,'Browse the rental catalogue; ask Bodhi to confirm rates and availability.','Explora el catálogo de alquiler y consulta con Bodhi las tarifas y disponibilidad.'))
    f=d.xpath('//*[@id="boards"]//div[@class="filters"]')[0]
    f.set('aria-label',tr(lang,'Filter boards','Filtrar tablas'))
    f.xpath('.//button[@data-board-filter="long"]')[0].set('data-board-filter','mid')
    count=f.xpath('.//*[@id="board-count"]')[0];count.text=str(len(boards))+tr(lang," boards"," tablas")
    count.addprevious(markup('<button data-board-filter="long" class="chip" aria-pressed="false">9′+</button>'))
    m=d.xpath('//*[@id="more-boards"]')[0];settext(m,tr(lang,f'Show all {len(boards)} boards',f'Ver las {len(boards)} tablas'));m.set('hidden','hidden')
    h=d.xpath('//*[@id="horses"]')[0]
    settext(h.xpath('.//h2')[0],tr(lang,'HORSEBACK RIDING.','CABALGATAS.'))
    for photo in h.xpath('.//div[@class="horse-photos"]/img'):
        anchor=etree.Element('a',href=rel(cur,route(lang,'horseback-riding/')),attrib={'class':'horse-tour-link','aria-label':tr(lang,'Explore horseback riding','Explorar cabalgatas')})
        photo.addprevious(anchor);anchor.append(photo)
    btn=h.xpath('.//a[contains(@class,"button")]')[0]
    wrapper=markup('<div class="horse-actions"></div>');btn.addprevious(wrapper)
    wrapper.append(markup(f'<a class="button outline" href="{rel(cur,route(lang,"horseback-riding/"))}">{tr(lang,"Explore horse tours","Explorar cabalgatas")} →</a>'));wrapper.append(btn)
    frame=d.xpath('//*[@id="surf-hour-forecast"]')[0];frame.set('src',frame.get('src').replace('lang=en','lang='+lang));frame.set('title',tr(lang,'El Boom surf forecast — Surf Hour','Pronóstico de surf de El Boom — Surf Hour'))
    explore=d.xpath('//*[@id="explore"]')[0]
    settext(explore.xpath('.//h2')[0],tr(lang,'APOSENTILLO LOCAL GUIDE.','GUÍA LOCAL DE APOSENTILLO.'))
    explore.xpath('.//p[@class="lead"]')[0].addnext(markup(f'<a class="detail-more" href="{rel(cur,route(lang,"aposentillo-guide/"))}">{tr(lang,"Read the full local travel guide","Lee la guía local completa")} →</a>'))
    place_grid=explore.xpath('.//div[@class="places"]')[0]
    for child in list(place_grid):place_grid.remove(child)
    for place in places:place_grid.append(markup(place_card(place,lang)))
    explore.append(markup(f'<div class="community-teaser"><div><h3>{tr(lang,"Community & useful links","Comunidad y enlaces útiles")}</h3><p>{tr(lang,"Explore surf resources and connect with people on the coast.","Explora recursos de surf y conecta con la comunidad de la costa.")}</p></div><a class="button outline" href="{rel(cur,"community/")}">{tr(lang,"Explore links","Explorar enlaces")} →</a></div>'))
    title=tr(lang,"Surfboard Rentals & Horse Tours in Aposentillo, Nicaragua | Bodhi’s Boards","Alquiler de tablas y cabalgatas en Aposentillo, Nicaragua | Bodhi’s Boards")
    desc=tr(lang,f"Explore {len(boards)} rental surfboards, beach horseback tours, El Boom surf forecasts and local travel tips in Aposentillo, Chinandega, Nicaragua.",f"Explora {len(boards)} tablas de surf de alquiler, cabalgatas, pronósticos de El Boom y consejos locales en Aposentillo, Chinandega, Nicaragua.")
    home_schema={"@context":"https://schema.org","@graph":[business_schema(lang),{"@type":"WebSite","@id":ORIGIN+'/#website',"url":ORIGIN+'/',"name":BRAND,"inLanguage":["en","es"],"publisher":{"@id":BUSINESS_ID}},{"@type":"WebPage","@id":canonical(cur)+'#page',"url":canonical(cur),"name":title,"description":desc,"inLanguage":lang,"isPartOf":{"@id":ORIGIN+'/#website'},"about":{"@id":BUSINESS_ID}}]}
    add_head(d,cur,lang,title,desc,'assets/original-wave.jpg',alternate,home_schema);write(d,cur);paths.append(cur)

    # A crawlable catalogue hub targets service-level queries rather than relying on a homepage fragment.
    cur=route(lang,'surfboard-rentals/');alt=route(other,'surfboard-rentals/')
    d=get_doc(cur,lang,alt);main=d.xpath('//main')[0];main.clear();main.set('id','main')
    name=tr(lang,'Surfboard rentals in Aposentillo','Alquiler de tablas de surf en Aposentillo')
    desc=tr(lang,f'Explore {len(boards)} surfboards for rent near El Boom and Aserradores, Nicaragua: shortboards, midlengths and longboards. View photos and ask Bodhi about availability.',f'Explora {len(boards)} tablas de surf de alquiler cerca de El Boom y Aserradores, Nicaragua: shortboards, midlengths y longboards. Consulta fotos y disponibilidad.')
    groups=[]
    for cat,label,description in [('compact',tr(lang,'Shortboards','Tablas cortas'),tr(lang,'Compact boards for surfers who prefer a shorter outline. Compare shapes and ask about volume and fin setup.','Tablas compactas para quienes prefieren un perfil corto. Compara las formas y consulta volumen y quillas.')),('mid',tr(lang,'Midlengths & funboards','Midlengths y funboards'),tr(lang,'Intermediate lengths, including soft-tops and versatile shapes. Ask which board fits your experience and the surf conditions.','Longitudes intermedias, incluyendo tablas blandas y formas versátiles. Consulta qué tabla se adapta a tu experiencia y a las condiciones.')),('long',tr(lang,'Longboards','Longboards'),tr(lang,'Explore the nine-foot options if you enjoy glide and longer lines. Confirm the specific board and fin setup before renting.','Explora las opciones de nueve pies si disfrutas el deslizamiento y las líneas largas. Confirma la tabla y las quillas antes de alquilar.'))]:
        cards=''.join(card(b,i,cur,lang) for i,b in enumerate(x for x in boards if x['category']==cat))
        groups.append(f'<section class="landing-content" id="{cat}"><h2>{esc(label)}</h2><p>{esc(description)}</p><div class="boards">{cards}</div></section>')
    main.append(markup(f'''<section class="section detail-section landing-section">{crumbs(cur,lang,None,name)}<p class="eyebrow redtext">EL BOOM · ASERRADORES · NICARAGUA</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><div class="actions"><a class="button red" href="{esc(wa(tr(lang,'Hi Bodhi! Can you help me choose a rental surfboard for my dates?','Hola Bodhi! ¿Me ayudas a elegir una tabla de alquiler para mis fechas?')))}" target="_blank" rel="noopener noreferrer">{tr(lang,'Ask about rentals','Consultar alquiler')}</a><a class="button outline" href="{rel(cur,route(lang)+'#forecast')}">{tr(lang,'Check the El Boom forecast','Ver pronóstico de El Boom')}</a></div>{''.join(groups)}<section class="landing-content"><h2>{tr(lang,'How to rent a surfboard','Cómo alquilar una tabla de surf')}</h2><p>{tr(lang,'Send Bodhi your arrival and departure dates, height, weight, surfing experience and preferred board style. Ask about the rental price, availability, pickup or meeting point and any equipment included. Choose for the actual swell and your ability rather than length alone.','Envía a Bodhi tus fechas de llegada y salida, estatura, peso, experiencia y tipo de tabla preferido. Consulta precio, disponibilidad, punto de retiro y equipo incluido. Elige según el oleaje real y tu experiencia, no solo por longitud.')}</p><div class="link-list"><a class="text-link" href="{rel(cur,route(lang,'horseback-riding/'))}">{tr(lang,'Explore horseback riding','Explora cabalgatas')}</a><a class="text-link" href="{rel(cur,route(lang,'aposentillo-guide/'))}">{tr(lang,'Plan your trip to Aposentillo','Planifica tu viaje a Aposentillo')}</a></div></section></section>'''))
    schema=service_schema(cur,lang,name,desc,[boards[0]['photos'][0]],'rental-hub')
    schema['@graph'][-1]['serviceType']=tr(lang,'Surfboard rental','Alquiler de tablas de surf')
    schema['@graph'].append({'@type':'ItemList','name':tr(lang,'Surfboard rental catalogue','Catálogo de tablas de alquiler'),'itemListElement':[{'@type':'ListItem','position':i,'name':board_title(b),'url':canonical(board_path(lang,b))} for i,b in enumerate(boards,1)]})
    title=tr(lang,'Surfboard Rental in Aposentillo & El Boom, Nicaragua | Bodhi’s Boards','Alquiler de tablas de surf en Aposentillo y El Boom | Bodhi’s Boards')
    add_head(d,cur,lang,title,desc,boards[0]['photos'][0]['src'],alt,schema);write(d,cur);paths.append(cur)

    cur=route(lang,'aposentillo-guide/');alt=route(other,'aposentillo-guide/')
    d=get_doc(cur,lang,alt);main=d.xpath('//main')[0];main.clear();main.set('id','main')
    name=tr(lang,'Aposentillo & Aserradores local guide','Guía local de Aposentillo y Aserradores')
    desc=tr(lang,'Plan your northern Nicaragua surf trip: places to stay, local restaurants, nature and things to do around Aposentillo, Aserradores and El Boom.','Planifica tu viaje al norte de Nicaragua: alojamiento, restaurantes, naturaleza y actividades en Aposentillo, Aserradores y El Boom.')
    categories=[]
    for cat,label in [('stay',tr(lang,'Where to stay','Dónde alojarse')),('eat',tr(lang,'Where to eat','Dónde comer')),('explore',tr(lang,'Nature and places to explore','Naturaleza y lugares para explorar'))]:
        categories.append(f'<section class="landing-content"><h2>{esc(label)}</h2><div class="places">'+''.join(place_card(p,lang) for p in places if p['category']==cat)+'</div></section>')
    main.append(markup(f'''<section class="section detail-section landing-section">{crumbs(cur,lang,None,name)}<p class="eyebrow redtext">CHINANDEGA · NICARAGUA</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><section class="landing-content"><h2>{tr(lang,'Things to do near El Boom','Qué hacer cerca de El Boom')}</h2><p>{tr(lang,'Base your trip around the coast, check the surf forecast before heading out and leave time to explore inland and coastal nature. Ask Bodhi about board rentals and beach horseback riding; confirm conditions, availability and meeting points in advance.','Organiza tu viaje por la costa, consulta el pronóstico antes de surfear y reserva tiempo para conocer la naturaleza. Pregunta a Bodhi por alquiler de tablas y cabalgatas; confirma condiciones, disponibilidad y puntos de encuentro.')}</p><div class="link-list"><a class="text-link" href="{rel(cur,route(lang,'surfboard-rentals/'))}">{tr(lang,'Surfboard rentals','Alquiler de tablas')}</a><a class="text-link" href="{rel(cur,route(lang,'horseback-riding/'))}">{tr(lang,'Horseback riding','Cabalgatas')}</a><a class="text-link" href="{rel(cur,route(lang)+'#forecast')}">{tr(lang,'El Boom surf forecast','Pronóstico de El Boom')}</a></div></section>{''.join(categories)}<p class="note">{tr(lang,'Independent local listings; check details directly. No commercial partnerships are implied.','Directorio local independiente; confirma los datos directamente. No implica colaboraciones comerciales.')}</p><div class="community-teaser"><div><h3>{tr(lang,'Community & useful links','Comunidad y enlaces útiles')}</h3><p>{tr(lang,'Discover local resources or suggest a link to Bodhi.','Descubre recursos locales o sugiere un enlace a Bodhi.')}</p></div><a class="button outline" href="{rel(cur,'community/')}">{tr(lang,'Explore links','Explorar enlaces')} →</a></div></section>'''))
    title=tr(lang,'Things to Do in Aposentillo & Aserradores, Nicaragua | Local Guide','Qué hacer en Aposentillo y Aserradores, Nicaragua | Guía local')
    schema={'@context':'https://schema.org','@graph':[business_schema(lang),breadcrumb_schema(cur,lang,name),{'@type':'CollectionPage','@id':canonical(cur)+'#page','url':canonical(cur),'name':name,'description':desc,'inLanguage':lang,'publisher':{'@id':BUSINESS_ID}}]}
    add_head(d,cur,lang,title,desc,'assets/original-wave.jpg',alt,schema);write(d,cur);paths.append(cur)
    for idx,b in enumerate(boards):
        cur=board_path(lang,b);alt=board_path(other,b);name=board_title(b)
        d=get_doc(cur,lang,alt)
        main=d.xpath('//main')[0];main.clear();main.set('id','main')
        desc=b['description'][lang]
        category={'compact':tr(lang,'Compact / 5–6 ft','Compacta / 5–6 pies'),'mid':tr(lang,'Midlength / 7–8 ft','Intermedia / 7–8 pies'),'long':tr(lang,'Longboard / 9 ft+','Longboard / 9 pies+')}[b['category']]
        action=wa(tr(lang,f"Hi Bodhi! Is the {name} available to rent? What are the rates and fin setup?",f"Hola Bodhi! ¿Está disponible la {name} para alquilar? ¿Cuál es el precio y la configuración de quillas?"))
        similar=[x for x in boards if x['slug']!=b['slug'] and x['category']==b['category']][:3]
        related=''.join(card(x,i,cur,lang) for i,x in enumerate(similar))
        main.append(markup(f'''<section class="section detail-section">{crumbs(cur,lang,"boards",name)}<div class="detail-grid board-detail">{gallery(b["photos"],cur,lang)}<div class="detail-copy"><p class="eyebrow redtext">{tr(lang,"SURFBOARD RENTAL · NORTHERN NICARAGUA","ALQUILER DE TABLAS · NORTE DE NICARAGUA")}</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><dl class="detail-facts"><div><dt>{tr(lang,"Length","Longitud")}</dt><dd>{esc(b["size"])}</dd></div><div><dt>{tr(lang,"Size range","Rango de tamaño")}</dt><dd>{esc(category)}</dd></div></dl><a class="button red" href="{esc(action)}" target="_blank" rel="noopener noreferrer">{tr(lang,"Ask about this board","Consultar esta tabla")}</a><p class="detail-note">{tr(lang,"Confirm availability, rental rates, volume, condition and fin setup with Bodhi before booking.","Confirma disponibilidad, precio, volumen, estado y quillas con Bodhi antes de reservar.")}</p><h2>{tr(lang,"Planning your surf?","¿Planeas surfear?")}</h2><p>{tr(lang,"Check the El Boom forecast and ask for a board suited to your experience and the day's waves.","Consulta el pronóstico de El Boom y pregunta por una tabla adecuada a tu experiencia y las olas del día.")}</p><a class="detail-more" href="{rel(cur,route(lang)+"#forecast")}">{tr(lang,"View surf report","Ver pronóstico")} →</a><p><a class="detail-more" href="{rel(cur,route(lang,"surfboard-rentals/"))}">← {tr(lang,"Back to the full quiver","Volver al quiver completo")}</a></p></div></div><section class="related"><h2>{tr(lang,"More boards to explore","Más tablas para explorar")}</h2><div class="boards">{related}</div></section></section>'''))
        title=tr(lang,f'{name} Surfboard Rental in Aposentillo | Bodhi’s Boards',f'Alquiler de tabla {name} en Aposentillo | Bodhi’s Boards')
        md=tr(lang,f'Rent {name} in Aposentillo, Nicaragua. {desc.split(". ")[0].rstrip(".")}.',f'Alquila {name} en Aposentillo, Nicaragua. {desc.split(". ")[0].rstrip(".")}.')
        if len(md)>165:md=tr(lang,f'Rent the {name} surfboard near El Boom, Nicaragua. View photos and ask Bodhi about availability.',f'Alquila la tabla {name} cerca de El Boom, Nicaragua. Mira las fotos y consulta disponibilidad.')
        add_head(d,cur,lang,title,md,b['photos'][0]['src'],alt,service_schema(cur,lang,name,desc,b['photos'],'boards'));write(d,cur);paths.append(cur)
    cur=route(lang,'horseback-riding/');alt=route(other,'horseback-riding/')
    d=get_doc(cur,lang,alt);main=d.xpath('//main')[0];main.clear();main.set('id','main')
    name=tour['title'][lang];desc=tour['description'][lang];action=wa(tr(lang,"Hi Bodhi! I'd like to ask about horseback riding. What routes, times, duration and rates are available?","Hola Bodhi! Me gustaría consultar por las cabalgatas. ¿Qué rutas, horarios, duración y precios hay disponibles?"))
    asks=[tr(lang,"Route and meeting point","Ruta y punto de encuentro"),tr(lang,"Tour duration and departure times","Duración y horas de salida"),tr(lang,"Rider experience, group size and appropriate horses","Experiencia, tamaño del grupo y caballos adecuados"),tr(lang,"Riding equipment, weather conditions and rates","Equipo, clima y precios")]
    main.append(markup(f'''<section class="section detail-section">{crumbs(cur,lang,"horses",name)}<div class="detail-grid tour-detail">{gallery(tour["photos"],cur,lang)}<div class="detail-copy"><p class="eyebrow redtext">{tr(lang,"HORSE TOURS · NORTHERN NICARAGUA","CABALGATAS · NORTE DE NICARAGUA")}</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><h2>{tr(lang,"Plan your ride","Planifica tu cabalgata")}</h2><p>{tr(lang,"Tell Bodhi when you're visiting and ask about:","Cuéntale a Bodhi cuándo nos visitas y consulta:")}</p><ul>{''.join('<li>'+esc(x)+'</li>' for x in asks)}</ul><a class="button red" target="_blank" rel="noopener noreferrer" href="{esc(action)}">{tr(lang,"Plan a horse tour","Planifica una cabalgata")}</a><p class="detail-note">{tr(lang,"Routes, pricing, riding requirements and availability are confirmed directly with Bodhi.","Confirma rutas, precios, requisitos y disponibilidad directamente con Bodhi.")}</p>{guest_galleries(lang)}<a class="detail-more" href="{rel(cur,route(lang,"aposentillo-guide/"))}">{tr(lang,"Explore the local guide","Explora la guía local")} →</a></div></div></section>'''))
    title=tr(lang,"Horseback Riding & Beach Horse Tours in Aposentillo | Bodhi’s Boards & Horses","Cabalgatas y paseos a caballo en Aposentillo | Bodhi’s Boards & Horses")
    md=tr(lang,'Explore beach horseback riding in Aposentillo and Aserradores, Nicaragua. View real tour photos and ask Bodhi about routes, times and availability.','Descubre cabalgatas por la costa de Aposentillo y Aserradores, Nicaragua. Mira fotos reales y consulta rutas, horarios y disponibilidad.')
    add_head(d,cur,lang,title,md,tour['photos'][0]['src'],alt,service_schema(cur,lang,name,desc,tour['photos'],'horses'));write(d,cur);paths.append(cur)
# Community keeps manual suggestions intact; only the marked guide block is generated.
community=ROOT/'community/index.html'
if not community.exists():
    cur='community/';d=get_doc(cur,'en','',False);main=d.xpath('//main')[0];main.clear();main.set('id','main')
    # The directory is one shared bilingual URL rather than separate copies to update.
    d.xpath('//*[@id="locale"]')[0].set('href','../es/')
    d.xpath('//*[@id="locale"]')[0].set('aria-label','Inicio en español')
    main.append(markup('''<section class="section detail-section"><nav class="breadcrumbs" aria-label="Breadcrumb"><a href="../">Home / Inicio</a><span aria-hidden="true">/</span><span aria-current="page">Community / Comunidad</span></nav><p class="eyebrow redtext">APOSENTILLO · ASERRADORES</p><h1>Community & useful links</h1><p class="lead">Discover helpful surf and travel resources. Connect with the people who make the north coast special.</p><p class="lead" lang="es">Descubre recursos útiles de surf y turismo y conecta con la comunidad de la costa norte.</p><h2>Links of interest / Enlaces útiles</h2><ul class="community-list" id="community-links">
<!-- ADD NEW LINKS BELOW: duplicate an li; see README or community/editor.html -->
<li><a href="https://www.surf-hour.com/" target="_blank" rel="noopener noreferrer">Surf Hour</a> — Surf forecasts and wave conditions / Pronóstico y condiciones de olas.</li>
<!-- BEGIN LOCAL GUIDE LINKS -->
<!-- END LOCAL GUIDE LINKS -->
<!-- END COMMUNITY LINKS -->
</ul><p class="detail-note">These are useful resources, not necessarily formal partners. / Son recursos útiles, no necesariamente colaboradores comerciales.</p><div class="community-teaser"><div><h3>Let’s collaborate / Colaboremos</h3><p>Have a local resource to share? Get in touch with Bodhi. / ¿Tienes un recurso local para compartir? Contacta a Bodhi.</p></div><a class="button red" href="https://wa.me/17074998715?text=Hi%20Bodhi%21%20I%27d%20like%20to%20suggest%20a%20community%20link." target="_blank" rel="noopener noreferrer">Suggest a link / Sugerir enlace</a></div><p><a class="detail-more" href="../#explore">← Local guide / Guía local</a></p></section>'''))
    add_head(d,cur,'en','Community & Useful Surf Links in Aposentillo | Bodhi’s Boards & Horses','Surf forecasts, local resources and community collaborations around Aposentillo and Aserradores, Nicaragua.','assets/original-wave.jpg');write(d,cur)
txt=community.read_text()
txt=re.sub(r'(<meta name="robots" content=")[^"]+',r'\g<1>'+robots,txt)
start='<!-- BEGIN LOCAL GUIDE LINKS -->'
end='<!-- END LOCAL GUIDE LINKS -->'
assert txt.count(start)==txt.count(end)==1, 'Missing or duplicated community guide block markers'
begin=txt.index(start)+len(start);finish=txt.index(end)
assert begin<=finish
txt=txt[:begin]+'\n'+'\n'.join(community_place(place) for place in places)+'\n'+txt[finish:]
# Refresh the shared site shell and metadata without changing manual collaboration entries.
d=html.document_fromstring(txt)
shell=get_doc('community/','en','es/',False)
replace(d.xpath('//header')[0],deepcopy(shell.xpath('//header')[0]))
replace(d.xpath('//footer')[0],deepcopy(shell.xpath('//footer')[0]))
for e in d.xpath('//main//a[@href="../#explore"]'):e.set('href','../aposentillo-guide/')
for e in d.xpath('//head/link[@rel="stylesheet"]'):e.set('href','../style.css?v=seo-1')
for e in d.xpath('//script[@src]'):e.set('src','../app.js?v=seo-1');e.set('defer','defer')
d.xpath('//*[@id="locale"]')[0].set('aria-label','Inicio en español')
title='Community & Useful Links in Aposentillo | Bodhi’s Boards & Horses'
desc='Discover local places, surf resources and collaboration opportunities in Aposentillo and Aserradores, Chinandega, Nicaragua.'
add_head(d,'community/','en',title,desc,'assets/original-wave.jpg',schema={'@context':'https://schema.org','@graph':[business_schema('en'),breadcrumb_schema('community/','en','Community & useful links'),{'@type':'CollectionPage','@id':canonical('community/')+'#page','url':canonical('community/'),'name':title,'description':desc,'inLanguage':['en','es'],'publisher':{'@id':BUSINESS_ID}}]})
write(d,'community/')
paths.append('community/')
xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{esc(canonical(x))}</loc></url>\n' for x in paths)+'</urlset>\n'
(ROOT/'sitemap.xml').write_text(xml)
# Browsers and crawlers may load non-indexable preview pages to read their noindex tags.
(ROOT/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\nSitemap: '+ORIGIN+'/sitemap.xml\n' if production else 'User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\n')
print(f'Generated {len(paths)} canonical public routes ({len(boards)} boards, EN/ES). Production indexing: {production}.')
