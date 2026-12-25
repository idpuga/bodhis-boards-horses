from pathlib import Path
from lxml import html,etree
from urllib.parse import urlsplit, unquote, urljoin
import argparse
import json
root=Path(__file__).resolve().parents[1]
boards=json.loads((root/'content/boards.json').read_text())
tour=json.loads((root/'content/tour.json').read_text())
places=json.loads((root/'content/local-guide.json').read_text())
config=json.loads((root/'content/site-config.json').read_text())
parser=argparse.ArgumentParser();parser.add_argument('--preview',action='store_true');args=parser.parse_args()
production=config['indexing']=='production' and not args.preview
origin=config['origin']
if production:
 assert config['contact_confirmed']
 assert (root/'CNAME').read_text().strip()==urlsplit(origin).hostname
robots_txt=(root/'robots.txt').read_text()
assert 'Disallow: /\n' not in robots_txt
if production:assert f'Sitemap: {origin}/sitemap.xml' in robots_txt
contact_url=html.parse(str(root/'content/home-template.html.txt')).xpath('//section[@class="closing"]//a[contains(@href,"wa.me/")]/@href')[0]
paths=[root/'index.html',*sorted(root.glob('boards/*/index.html')),root/'es/index.html',*sorted(root.glob('es/boards/*/index.html')),root/'horseback-riding/index.html',root/'es/horseback-riding/index.html',root/'community/index.html',root/'community/editor.html',*[(root/lang/section/'index.html') for lang in ('','es') for section in ('surfboard-rentals','aposentillo-guide')]]
assert len(paths)==2*len(boards)+10
canonical={}; titles=set()
for f in paths:
 d=html.parse(str(f)); assert len(d.xpath('//h1'))==1, f
 assert len(d.xpath('//link[@rel="icon"]'))==2, f
 assert len(d.xpath('//link[@rel="apple-touch-icon"]'))==1, f
 assert len(d.xpath('//meta[@name="robots"]/@content'))==1,f
 t=d.xpath('//title/text()')[0];assert t not in titles,(f,t);titles.add(t)
 if 'editor.html' not in str(f):
  can=d.xpath('//link[@rel="canonical"]/@href');assert len(can)==1,f
  assert can[0]==origin+'/'+str(f.relative_to(root)).removesuffix('index.html'),(f,can)
  assert can[0] not in canonical
  assert d.xpath('//meta[@name="robots"]/@content')==['index,follow,max-image-preview:large' if production else 'noindex,nofollow'],f
  assert len(d.xpath('//meta[@name="description"]/@content'))==1,f
  assert d.xpath('//meta[@property="og:url"]/@content')==can,f
  assert all(e.get('alt') for e in d.xpath('//img')),f
  assert all(urlsplit(a.get('href')).path=='/'+config['whatsapp'].lstrip('+') for a in d.xpath('//a[contains(@href,"https://wa.me/")]')),f
  canonical[can[0]]=d
  marks=d.xpath('//a[@class="contact-emblem"]')
  assert len(marks)==1 and marks[0].get('href')==contact_url,f
  assert marks[0].xpath('./img[contains(@src,"bodhi-illustrated.webp")]'),f
  graph=json.loads(d.xpath('//script[@type="application/ld+json"]')[0].text)['@graph']
  organization=[x for x in graph if x.get('@id')==origin+'/#business']
  assert len(organization)==1 and organization[0]['telephone']==config['whatsapp'],f
  for node in graph:
   if node.get('@type')=='Service':assert node['provider']=={'@id':origin+'/#business'}
 else:assert 'noindex' in d.xpath('//meta[@name="robots"]/@content')[0]
 for e in d.xpath('//*[@href or @src]'):
  value=e.get('src') or e.get('href')
  if not value or value.startswith('#') or urlsplit(value).scheme or value.startswith('//'):continue
  path=unquote(urlsplit(value).path)
  if not path:continue
  target=(f.parent / path).resolve()
  if target.is_dir():target=target/'index.html'
  assert target.is_file(),(f,value,target)
 for e in d.xpath('//script[@type="application/ld+json"]'):json.loads(e.text)
assert 'noindex' in html.parse(str(root/'brand.html')).xpath('//meta[@name="robots"]/@content')[0]
for url,d in canonical.items():
 for a in d.xpath('//link[@rel="alternate"]'):
  assert a.get('href') in canonical,(url,a.get('href'))
  if a.get('hreflang')!='x-default': assert url in canonical[a.get('href')].xpath('//link[@rel="alternate"]/@href'),(url,a.get('href'))
 sitemap=etree.parse(str(root/'sitemap.xml'))
assert set(sitemap.xpath('//*[local-name()="loc"]/text()'))==set(canonical)
for lang in ['', 'es/']:
 tour_page=html.parse(str(root/lang/'horseback-riding/index.html'))
 assert len(tour_page.xpath('//div[@class="detail-photos"]//img'))==len(tour['photos'])
 guest_links=tour_page.xpath('//*[@id="guest-photos"]//a')
 assert [a.get('href') for a in guest_links]==[g['url'] for g in tour['guest_galleries']]
 assert all(a.get('target')=='_blank' and 'noopener' in a.get('rel','').split() for a in guest_links)
 d=html.parse(str(root/lang/'index.html'))
 hub=html.parse(str(root/lang/'surfboard-rentals/index.html'))
 local=html.parse(str(root/lang/'aposentillo-guide/index.html'))
 assert len(hub.xpath('//article[@class="board"]'))==len(boards)
 hub_url=origin+'/'+lang+'surfboard-rentals/'
 hub_links={urljoin(hub_url,a) for a in hub.xpath('//article[@class="board"]//h3/a/@href')}
 assert hub_links=={origin+'/'+lang+'boards/'+b['slug']+'/' for b in boards}
 assert [e.get('data-place') for e in local.xpath('//article[@class="place"]')]==[p['slug'] for p in places]
 for p in ('surfboard-rentals/','aposentillo-guide/','horseback-riding/'):
  assert any(urljoin(origin+'/'+lang,a)==origin+'/'+lang+p for a in d.xpath('//header//a/@href'))
 language='es' if lang else 'en'
 guide=d.xpath('//article[@class="place"]')
 assert [e.get('data-place') for e in guide]==[p['slug'] for p in places]
 for e,p in zip(guide,places):
  assert e.get('data-category')==p['category']
  assert e.xpath('.//h3/text()')==[p.get('name_es',p['name']) if lang else p['name']]
  assert p['description'][language] in e.text_content()
  assert e.xpath('.//a/@href')==[p['map']]+([p['website']] if p.get('website') else [])
  assert all(a.get('target')=='_blank' and 'noopener' in a.get('rel','').split() for a in e.xpath('.//a'))
 assert all(name not in ' '.join(e.text_content() for e in guide) for name in ['ThunderBomb','Marina Puesta del Sol'])
 assert len(d.xpath('//article[@class="board"]'))==len(boards)
 assert len(d.xpath('//article[@class="board" and @data-size="long"]'))==sum(b['category']=='long' for b in boards)
 assert len(d.xpath('//article[@class="board" and @data-size="mid"]'))==sum(b['category']=='mid' for b in boards)
 assert len(d.xpath('//article[@class="board" and @data-size="compact"]'))==sum(b['category']=='compact' for b in boards)
 merch=d.xpath('//article[@class="merch-card"]')
 slugs=[e.get('data-merch-spot') for e in merch]
 assert len(slugs)==len(set(slugs))
 assert {'el-boom','padre-ramos','mechapa','aposentillo','jiquilillo','la-isla'}<=set(slugs)
 expected={'el-boom':'el-boom-model.webp','padre-ramos':'padre-ramos-model.webp','mechapa':'mechapa-womens-front-back.webp'}
 for e in merch:
  slug=e.get('data-merch-spot')
  assert len(e.xpath('.//a[contains(@href,"wa.me/")]'))==1
  a=e.xpath('.//a[@class="merch-photo-link"]')
  if a or slug in expected:
   assert a
   for link in a:
    assert link.get('target')=='_blank'
    images=link.xpath('./img')
    assert len(images)==1 and images[0].get('src')==link.get('href')
    assert images[0].get('alt') and images[0].get('loading')=='lazy'
   if slug in expected: assert any(link.get('href').endswith('/'+expected[slug]) for link in a)
   assert not e.xpath('.//*[@class="tee-placeholder"]')
  else:
   assert len(e.xpath('.//*[@class="tee-placeholder"]'))==1
   assert not e.xpath('.//img')
assert len({p['slug'] for p in places})==len(places)
assert all(p['category'] in {'stay','eat','explore'} for p in places)
community=root/'community/index.html'
community_text=community.read_text()
assert community_text.index('<!-- BEGIN LOCAL GUIDE LINKS -->')<community_text.index('<!-- END LOCAL GUIDE LINKS -->')<community_text.index('<!-- END COMMUNITY LINKS -->')
d=html.parse(str(community))
links=d.xpath('//li[@data-guide-place]')
assert [e.get('data-guide-place') for e in links]==[p['slug'] for p in places]
for e,p in zip(links,places):
 assert e.xpath('.//a/@href')==[p['map']]+([p['website']] if p.get('website') else [])
 assert all(desc in e.text_content() for desc in p['description'].values())
assert d.xpath('//*[@id="community-links"]//a[@href="https://www.surf-hour.com/"]')
assert all(name not in d.xpath('//*[@id="community-links"]')[0].text_content() for name in ['ThunderBomb','Marina Puesta del Sol'])
# Ensure all indexable routes are reachable from the homepage through standard HTML links.
todo=[origin+'/'];seen=set()
while todo:
 url=todo.pop()
 if url in seen:continue
 seen.add(url)
 for href in canonical[url].xpath('//a/@href'):
  dest=urljoin(url,href).split('#')[0]
  if dest in canonical and dest not in seen:todo.append(dest)
assert seen==set(canonical),set(canonical)-seen
print('PASS:',len(paths),'HTML pages ('+str(len(canonical))+' canonical), all local assets/routes, metadata, reciprocal alternate URLs, sitemap, category counts, synchronized bilingual local guide and community links, indexability and crawlable routes.')
