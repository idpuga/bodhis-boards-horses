from pathlib import Path
from lxml import html,etree
from urllib.parse import urlsplit, unquote
import json
root=Path(__file__).resolve().parents[1]
boards=json.loads((root/'content/boards.json').read_text())
tour=json.loads((root/'content/tour.json').read_text())
places=json.loads((root/'content/local-guide.json').read_text())
contact_url=html.parse(str(root/'content/home-template.html.txt')).xpath('//section[@class="closing"]//a[contains(@href,"wa.me/")]/@href')[0]
paths=[root/'index.html',*sorted(root.glob('boards/*/index.html')),root/'es/index.html',*sorted(root.glob('es/boards/*/index.html')),root/'horseback-riding/index.html',root/'es/horseback-riding/index.html',root/'community/index.html',root/'community/editor.html']
assert len(paths)==2*len(boards)+6
canonical={}; titles=set()
for f in paths:
 d=html.parse(str(f)); assert len(d.xpath('//h1'))==1, f
 assert len(d.xpath('//link[@rel="icon"]'))==2, f
 assert len(d.xpath('//link[@rel="apple-touch-icon"]'))==1, f
 assert len(d.xpath('//meta[@name="robots"]/@content'))==1,f
 t=d.xpath('//title/text()')[0];assert t not in titles,(f,t);titles.add(t)
 if 'editor.html' not in str(f):
  can=d.xpath('//link[@rel="canonical"]/@href');assert len(can)==1,f
  canonical[can[0]]=d
  marks=d.xpath('//a[@class="contact-emblem"]')
  assert len(marks)==1 and marks[0].get('href')==contact_url,f
  assert marks[0].xpath('./img[contains(@src,"bodhi-illustrated.webp")]'),f
 for e in d.xpath('//*[@href or @src]'):
  value=e.get('src') or e.get('href')
  if not value or value.startswith('#') or urlsplit(value).scheme or value.startswith('//'):continue
  path=unquote(urlsplit(value).path)
  if not path:continue
  target=(f.parent / path).resolve()
  if target.is_dir():target=target/'index.html'
  assert target.is_file(),(f,value,target)
 for e in d.xpath('//script[@type="application/ld+json"]'): json.loads(e.text)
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
print('PASS:',len(paths),'HTML pages ('+str(len(canonical))+' canonical), all local assets/routes, metadata, reciprocal alternate URLs, sitemap, category counts, synchronized bilingual local guide and community links.')
