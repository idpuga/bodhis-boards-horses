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
ORIGIN = "https://www.bodhisboards.com"
BRAND = "Bodhi’s Boards & Horses"
boards = json.loads((ROOT/'content/boards.json').read_text())
tour = json.loads((ROOT/'content/tour.json').read_text())
places = json.loads((ROOT/'content/local-guide.json').read_text())
source = (ROOT/'content/home-template.html.txt').read_text()
CONTACT_URL = html.document_fromstring(source).xpath('//section[@class="closing"]//a[contains(@href, "wa.me/")]/@href')[0]
p = argparse.ArgumentParser()
p.add_argument('--production', action='store_true', help='Use only after custom domain, contact and launch approval are verified.')
args = p.parse_args()
robots = 'index,follow,max-image-preview:large' if args.production else 'noindex,nofollow'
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
def wa(text):return 'https://wa.me/17074998715?text='+quote(text)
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
        if node.tag=='title' or (node.tag=='meta' and (node.get('name') in ['description','robots','twitter:card'] or (node.get('property') or '').startswith('og:'))) or (node.tag=='link' and node.get('rel') in ['canonical','alternate','icon','apple-touch-icon']):head.remove(node)
    def el(tag,**kw):head.append(etree.Element(tag,**kw))
    node=etree.SubElement(head,'title');node.text=title
    el('meta',name='description',content=description)
    el('meta',name='robots',content=robots)
    el('link',rel='canonical',href=canonical(current))
    if altpath is not None:
        en,es=(current,altpath) if lang=='en' else (altpath,current)
        for code,path in [('en',en),('es',es),('x-default',en)]:el('link',rel='alternate',hreflang=code,href=canonical(path))
    for key,val in {'type':'website','site_name':BRAND,'title':title,'description':description,'url':canonical(current),'image':canonical(image),'locale':'en_US' if lang=='en' else 'es_NI'}.items():el('meta',property='og:'+key,content=val)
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
        if h.startswith('#'):
            if h=='#horses' and not home: e.set('href',rel(current,route(lang,'horseback-riding/')))
            else:e.set('href',h if home else rel(current,route(lang)+'#'+h[1:]))
        elif h=='brand.html': e.set('href',rel(current,'brand.html'))
    # Main navigation and footer point to a single editable bilingual community directory.
    for parent in [d.xpath('//*[@id="nav"]')[0],d.xpath('//footer/div[2]')[0]]:
        a=etree.SubElement(parent,'a',href=rel(current,'community/'));a.text=tr(lang,'Community','Comunidad')
    # Original contact links are preserved; the launch gate requires confirmation.
    for e in d.xpath('//header//img|//footer//img'):
        e.set('src',rel(current,e.get('src')))
    for e in d.xpath('//head/link[@rel="stylesheet"]'):
        e.set('href',rel(current,'style.css')+('?v=merch-4' if home else '?v=brand-3'))
    for e in d.xpath('//script[@src]'):
        e.set('src',rel(current,'app.js')+'?v=catalog-2')
    if not home:
        old_mark=d.xpath('//footer//div[@class="foot-brand"]/img')[0]
        replace(old_mark,contact_emblem(current,lang))
    return d
def write(d,path):
    f=ROOT/path/'index.html';f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text('<!doctype html>\n'+html.tostring(d,encoding='unicode',method='html')+'\n')
def crumbs(cur,lang,section,label):
    return f'<nav class="breadcrumbs" aria-label="{tr(lang,"Breadcrumb","Ruta de navegación")}"><a href="{rel(cur,route(lang))}">{tr(lang,"Home","Inicio")}</a><span aria-hidden="true">/</span><a href="{rel(cur,route(lang)+"#"+section)}">{tr(lang,"Surf rentals" if section=="boards" else "Horse tours","Tablas de surf" if section=="boards" else "Cabalgatas")}</a><span aria-hidden="true">/</span><span aria-current="page">{esc(label)}</span></nav>'
def gallery(photos,cur,lang):
    out=[]
    for i,ph in enumerate(photos):
        out.append(f'<figure><a href="{esc(rel(cur,ph["src"]))}" target="_blank" rel="noopener noreferrer" aria-label="{esc(tr(lang,"Open full photo: ","Abrir foto completa: ")+ph["alt"][lang])}">{img(ph,cur,lang,i==0)}</a><figcaption>{esc(ph["alt"][lang])} · {tr(lang,"Open full photo","Abrir foto completa")}</figcaption></figure>')
    return '<div class="detail-photos">'+''.join(out)+'</div>'
def guest_galleries(lang):
    links=''.join(f'<li><a class="text-link" href="{esc(g["url"])}" target="_blank" rel="noopener noreferrer">{esc(g["label"][lang])} ↗</a></li>' for g in tour.get('guest_galleries',[]))
    if not links:return ''
    return f'<section id="guest-photos" aria-labelledby="guest-photos-title"><h2 id="guest-photos-title">{tr(lang,"More photos from guests","Más fotos de nuestros visitantes")}</h2><p>{tr(lang,"See original horseback-riding photos and experiences shared by visitors on their review platforms.","Descubre fotos originales de las cabalgatas y experiencias compartidas por visitantes en sus plataformas de reseñas.")}</p><ul>{links}</ul></section>'
def breadcrumb_schema(cur,lang,name,section):
    return {"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":tr(lang,"Home","Inicio"),"item":canonical(route(lang))},{"@type":"ListItem","position":2,"name":tr(lang,"Surf rentals" if section=="boards" else "Horse tours","Tablas de surf" if section=="boards" else "Cabalgatas"),"item":canonical(route(lang))+"#"+section},{"@type":"ListItem","position":3,"name":name,"item":canonical(cur)}]}
def service_schema(cur,lang,name,description,photos,section):
    return {"@context":"https://schema.org","@graph":[breadcrumb_schema(cur,lang,name,section),{"@type":"Service","name":name,"description":description,"url":canonical(cur),"image":[canonical(x['src']) for x in photos],"provider":{"@type":"LocalBusiness","name":BRAND,"url":ORIGIN+"/","areaServed":{"@type":"Place","name":"Aposentillo and Aserradores, Chinandega, Nicaragua"}},"areaServed":{"@type":"Place","name":"Aposentillo, Nicaragua"}}]}
paths=[]
for lang in ('en','es'):
    other=tr(lang,'es','en')
    cur=route(lang);alternate=route(other)
    d=get_doc(cur,lang,alternate,home=True)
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
    f=d.xpath('//*[@id="boards"]//div[@class="filters"]')[0]
    f.set('aria-label',tr(lang,'Filter boards','Filtrar tablas'))
    f.xpath('.//button[@data-board-filter="long"]')[0].set('data-board-filter','mid')
    count=f.xpath('.//*[@id="board-count"]')[0];count.text=str(len(boards))+tr(lang," boards"," tablas")
    count.addprevious(markup('<button data-board-filter="long" class="chip" aria-pressed="false">9′+</button>'))
    m=d.xpath('//*[@id="more-boards"]')[0];settext(m,tr(lang,f'Show all {len(boards)} boards',f'Ver las {len(boards)} tablas'));m.set('hidden','hidden')
    h=d.xpath('//*[@id="horses"]')[0]
    for photo in h.xpath('.//div[@class="horse-photos"]/img'):
        anchor=etree.Element('a',href=rel(cur,route(lang,'horseback-riding/')),attrib={'class':'horse-tour-link','aria-label':tr(lang,'Explore horseback riding','Explorar cabalgatas')})
        photo.addprevious(anchor);anchor.append(photo)
    btn=h.xpath('.//a[contains(@class,"button")]')[0]
    wrapper=markup('<div class="horse-actions"></div>');btn.addprevious(wrapper)
    wrapper.append(markup(f'<a class="button outline" href="{rel(cur,route(lang,"horseback-riding/"))}">{tr(lang,"Explore horse tours","Explorar cabalgatas")} →</a>'));wrapper.append(btn)
    frame=d.xpath('//*[@id="surf-hour-forecast"]')[0];frame.set('src',frame.get('src').replace('lang=en','lang='+lang));frame.set('title',tr(lang,'El Boom surf forecast — Surf Hour','Pronóstico de surf de El Boom — Surf Hour'))
    explore=d.xpath('//*[@id="explore"]')[0]
    place_grid=explore.xpath('.//div[@class="places"]')[0]
    for child in list(place_grid):place_grid.remove(child)
    for place in places:place_grid.append(markup(place_card(place,lang)))
    explore.append(markup(f'<div class="community-teaser"><div><h3>{tr(lang,"Community & useful links","Comunidad y enlaces útiles")}</h3><p>{tr(lang,"Explore surf resources and connect with people on the coast.","Explora recursos de surf y conecta con la comunidad de la costa.")}</p></div><a class="button outline" href="{rel(cur,"community/")}">{tr(lang,"Explore links","Explorar enlaces")} →</a></div>'))
    title=tr(lang,"Bodhi’s Boards & Horses | Surfboard Rentals & Horse Tours in Aposentillo, Nicaragua","Bodhi’s Boards & Horses | Alquiler de tablas de surf y cabalgatas en Aposentillo, Nicaragua")
    desc=tr(lang,"Rent from a 21-board quiver, explore horse tours and shop beach T-shirt designs in Aposentillo and Aserradores, Nicaragua. El Boom surf forecast and local guide.","Alquila una de 21 tablas, explora cabalgatas y diseños de poleras de playa en Aposentillo y Aserradores, Nicaragua. Pronóstico de El Boom y guía local.").replace('21',str(len(boards)))
    business={"@context":"https://schema.org","@type":"LocalBusiness","name":BRAND,"url":ORIGIN+"/","image":canonical("assets/bodhi-original.png"),"description":desc,"areaServed":{"@type":"Place","name":"Aposentillo and Aserradores, Chinandega, Nicaragua"}}
    add_head(d,cur,lang,title,desc,'assets/original-wave.jpg',alternate,business);write(d,cur);paths.append(cur)
    for idx,b in enumerate(boards):
        cur=board_path(lang,b);alt=board_path(other,b);name=board_title(b)
        d=get_doc(cur,lang,alt)
        main=d.xpath('//main')[0];main.clear();main.set('id','main')
        desc=b['description'][lang]
        category={'compact':tr(lang,'Compact / 5–6 ft','Compacta / 5–6 pies'),'mid':tr(lang,'Midlength / 7–8 ft','Intermedia / 7–8 pies'),'long':tr(lang,'Longboard / 9 ft+','Longboard / 9 pies+')}[b['category']]
        action=wa(tr(lang,f"Hi Bodhi! Is the {name} available to rent? What are the rates and fin setup?",f"Hola Bodhi! ¿Está disponible la {name} para alquilar? ¿Cuál es el precio y la configuración de quillas?"))
        similar=[x for x in boards if x['slug']!=b['slug'] and x['category']==b['category']][:3]
        related=''.join(card(x,i,cur,lang) for i,x in enumerate(similar))
        main.append(markup(f'''<section class="section detail-section">{crumbs(cur,lang,"boards",name)}<div class="detail-grid board-detail">{gallery(b["photos"],cur,lang)}<div class="detail-copy"><p class="eyebrow redtext">{tr(lang,"SURFBOARD RENTAL · NORTHERN NICARAGUA","ALQUILER DE TABLAS · NORTE DE NICARAGUA")}</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><dl class="detail-facts"><div><dt>{tr(lang,"Length","Longitud")}</dt><dd>{esc(b["size"])}</dd></div><div><dt>{tr(lang,"Size range","Rango de tamaño")}</dt><dd>{esc(category)}</dd></div></dl><a class="button red" href="{esc(action)}" target="_blank" rel="noopener noreferrer">{tr(lang,"Ask about this board","Consultar esta tabla")}</a><p class="detail-note">{tr(lang,"Confirm availability, rental rates, volume, condition and fin setup with Bodhi before booking.","Confirma disponibilidad, precio, volumen, estado y quillas con Bodhi antes de reservar.")}</p><h2>{tr(lang,"Planning your surf?","¿Planeas surfear?")}</h2><p>{tr(lang,"Check the El Boom forecast and ask for a board suited to your experience and the day's waves.","Consulta el pronóstico de El Boom y pregunta por una tabla adecuada a tu experiencia y las olas del día.")}</p><a class="detail-more" href="{rel(cur,route(lang)+"#forecast")}">{tr(lang,"View surf report","Ver pronóstico")} →</a><p><a class="detail-more" href="{rel(cur,route(lang)+"#boards")}">← {tr(lang,"Back to the full quiver","Volver al quiver completo")}</a></p></div></div><section class="related"><h2>{tr(lang,"More boards to explore","Más tablas para explorar")}</h2><div class="boards">{related}</div></section></section>'''))
        title=tr(lang,f'{name} Surfboard Rental in Aposentillo | Bodhi’s Boards',f'Alquiler de tabla {name} en Aposentillo | Bodhi’s Boards')
        md=tr(lang,f'Explore the {name} surfboard at Bodhi’s Boards in Aposentillo, Nicaragua. View photos and ask about rental availability.',f'Conoce la tabla {name} de Bodhi’s Boards en Aposentillo, Nicaragua. Mira las fotos y consulta disponibilidad de alquiler.')
        add_head(d,cur,lang,title,md,b['photos'][0]['src'],alt,service_schema(cur,lang,name,desc,b['photos'],'boards'));write(d,cur);paths.append(cur)
    cur=route(lang,'horseback-riding/');alt=route(other,'horseback-riding/')
    d=get_doc(cur,lang,alt);main=d.xpath('//main')[0];main.clear();main.set('id','main')
    name=tour['title'][lang];desc=tour['description'][lang];action=wa(tr(lang,"Hi Bodhi! I'd like to ask about horseback riding. What routes, times, duration and rates are available?","Hola Bodhi! Me gustaría consultar por las cabalgatas. ¿Qué rutas, horarios, duración y precios hay disponibles?"))
    asks=[tr(lang,"Route and meeting point","Ruta y punto de encuentro"),tr(lang,"Tour duration and departure times","Duración y horas de salida"),tr(lang,"Rider experience, group size and appropriate horses","Experiencia, tamaño del grupo y caballos adecuados"),tr(lang,"Riding equipment, weather conditions and rates","Equipo, clima y precios")]
    main.append(markup(f'''<section class="section detail-section">{crumbs(cur,lang,"horses",name)}<div class="detail-grid tour-detail">{gallery(tour["photos"],cur,lang)}<div class="detail-copy"><p class="eyebrow redtext">{tr(lang,"HORSE TOURS · NORTHERN NICARAGUA","CABALGATAS · NORTE DE NICARAGUA")}</p><h1>{esc(name)}</h1><p class="lead">{esc(desc)}</p><h2>{tr(lang,"Plan your ride","Planifica tu cabalgata")}</h2><p>{tr(lang,"Tell Bodhi when you're visiting and ask about:","Cuéntale a Bodhi cuándo nos visitas y consulta:")}</p><ul>{''.join('<li>'+esc(x)+'</li>' for x in asks)}</ul><a class="button red" target="_blank" rel="noopener noreferrer" href="{esc(action)}">{tr(lang,"Plan a horse tour","Planifica una cabalgata")}</a><p class="detail-note">{tr(lang,"Routes, pricing, riding requirements and availability are confirmed directly with Bodhi.","Confirma rutas, precios, requisitos y disponibilidad directamente con Bodhi.")}</p>{guest_galleries(lang)}<a class="detail-more" href="{rel(cur,route(lang)+"#explore")}">{tr(lang,"Explore the local guide","Explora la guía local")} →</a></div></div></section>'''))
    title=tr(lang,"Horseback Riding & Beach Horse Tours in Aposentillo | Bodhi’s Boards & Horses","Cabalgatas y paseos a caballo en Aposentillo | Bodhi’s Boards & Horses")
    add_head(d,cur,lang,title,desc,tour['photos'][0]['src'],alt,service_schema(cur,lang,name,desc,tour['photos'],'horses'));write(d,cur);paths.append(cur)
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
community.write_text(txt)
paths.append('community/')
xml='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{esc(canonical(x))}</loc></url>\n' for x in paths)+'</urlset>\n'
(ROOT/'sitemap.xml').write_text(xml)
# Preview robots stays as before; only launch option allows indexing.
(ROOT/'robots.txt').write_text('User-agent: *\nAllow: /\nDisallow: /content/\nDisallow: /scripts/\nSitemap: '+ORIGIN+'/sitemap.xml\n' if args.production else 'User-agent: *\nDisallow: /\n')
print(f'Generated {len(paths)} canonical public routes ({len(boards)} boards, EN/ES). Preview indexing: {not args.production}.')
