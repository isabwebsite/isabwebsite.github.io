"""Render the home dashboard and its topic directories."""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
UI = json.loads((ROOT / 'theme/dashboard.json').read_text())
EVENTS = json.loads((ROOT / 'theme/monthly-events.json').read_text())
MARKET = 'https://www.icgov.org/government/departments-and-divisions/parks-and-recreation/farmers-market'
GROUPS = ('dining', 'shopping', 'cinema', 'events', 'careers', 'trips', 'transit')
STORES = {'trader-joes','paradise-indian-market','new-pioneer','bread-garden'}
CAREERS = [
    ('Handshake', 'handshake', 'https://careers.uiowa.edu/handshake'),
    ('Grad Success Center', 'grad', 'https://grad.uiowa.edu/grad-success/grad-success-appointments'),
    ('Pomerantz Career Center', 'pom', 'https://careers.uiowa.edu/coaching'),
    ('Tippie Consulting Club', 'consulting', 'https://students.tippie.uiowa.edu/undergraduates/get-involved/student-organizations/tippie-consulting-club'),
    ('University Counseling Service', 'counsel', 'https://counseling.uiowa.edu/clinical-services'),
]


def link(label, address):
    return f'<a href="{escape(address,quote=True)}">{escape(label)}</a>'


def entry(title,url,detail=''):
    return f'<li><h3><bdi>{link(title,url)}</bdi></h3><p><bdi>{escape(detail)}</bdi></p></li>'


def listing(rows):
    return '<ul class="dash-list">'+''.join(rows)+'</ul>'


def route(lang, key):
    return f'/{lang}/explore/{key}/'


def home_path(lang):
    return '/' if lang == 'en' else f'/{lang}/'


def breaks(lang):
    t = UI[lang]
    cards = []
    for season in ('winter', 'summer'):
        cards.append(
            f'<a class="break-card {season}" href="{route(lang, season)}">'
            f'<div><h3>{escape(t[season])}</h3><p>{escape(t[season + "_detail"])}</p></div>'
            '<span class="break-photo" aria-hidden="true"></span></a>'
        )
    return (f'<section class="break-section"><h2>{escape(t["breaks_heading"])}</h2>'
            f'<div class="break-grid">{"".join(cards)}</div></section>')


def home(builder,lang):
    t = UI[lang]
    handbook = builder.get(lang, builder.editorial['handbook_note'])
    art = (f'<figure class="dash-image"><img src="/assets/downtown-iowa-city.jpg" '
           f'width="1195" height="596" fetchpriority="high" alt="{escape(t["street_alt"], quote=True)}">'
           f'<figcaption><a href="/{lang}/about/#sources"><bdi>Clinton Street · 2021</bdi></a></figcaption></figure>')
    tiles = []
    for key in GROUPS:
        tiles.append(
            f'<a class="dash-tile tile-{key}" href="{route(lang, key)}">'
            f'<strong>{escape(t[key])}</strong><span class="direction" aria-hidden="true">→</span>'
            f'<small>{escape(t[key + "_detail"])}</small></a>'
        )
    body = (f'<main id="main" class="dashboard"><header class="dash-heading"><div class="dash-lead">'
            '<p class="dash-place"><bdi lang="en">University of Iowa · Iowa City</bdi></p>'
            f'<h1>{escape(t["home"])}</h1><p class="dash-intro">{escape(t["intro"])}</p>'
            f'<a class="handbook-link" href="{handbook["path"]}">{escape(t["handbook"])}'
            f'<span class="direction" aria-hidden="true">→</span></a></div>{art}</header>'
            f'<section class="dash-topics"><h2 id="topics-heading">{escape(t["topics_heading"])}</h2>'
            f'<nav class="dash-tiles" aria-labelledby="topics-heading">{"".join(tiles)}</nav></section>{breaks(lang)}</main>')
    page=builder.shell(t['home_title'],body,lang,'home',description=t['intro'])
    builder.write(f'/{lang}/',page)
    if lang=='en':builder.write('/',page)


def monthly_events(lang):
    t = UI[lang]
    digits = str.maketrans('0123456789', t['digits'])
    links, sections = [], []
    for month, shows in sorted(EVENTS.items()):
        year, number = month.split('-')
        label = t['months'][int(number)-1].format(year=year.translate(digits))
        stamp = f'<time datetime="{month}">{escape(label)}</time>'
        links.append(f'<a href="#m{month}">{stamp}</a>')
        cities = []
        for city in dict.fromkeys(show[1] for show in shows):
            items = []
            for dates, location, name, venue, url in shows:
                if location != city:
                    continue
                items.append(f'<li><h4><bdi>{link(name, url)}</bdi></h4>'
                             f'<p><bdi dir="ltr">{escape(dates.translate(digits))}</bdi>'
                             f' · <bdi>{escape(venue)}</bdi></p></li>')
            cities.append(f'<div class="city-events"><h3><bdi>{escape(city)}</bdi></h3>{listing(items)}</div>')
        sections.append(f'<section class="event-month" id="m{month}"><h2>{stamp}</h2>{"".join(cities)}</section>')
    return f'<nav class="month-nav" aria-label="{escape(t["events"], quote=True)}">{"".join(links)}</nav>{"".join(sections)}'


def articles(builder,lang,key):
    rows=builder.records(lang)
    if key=='dining':return [a for a in rows if a['kind']=='place' and a['slug'] not in STORES]
    if key=='shopping':return [a for a in rows if a['slug'] in STORES or a['slug'] in ('aldi-shopping-notes','costco-shopping-gas-notes','budget-bytes-notes')]
    if key=='trips':return sorted((a for a in rows if a['kind']=='note' and a['slug'].startswith('trip-')),key=lambda a:(a['slug']!='trip-davenport',a['title']))
    return [a for a in rows if a['category']=='move']


def explore(builder,lang):
    t=UI[lang]
    for key in ('dining','shopping','trips','transit','cinema','careers','events','winter','summer'):
        if key in ('dining','shopping','trips','transit'):
            content=listing(entry(a['title'],a['path'],a['summary']) for a in articles(builder,lang,key))
        elif key=='careers':
            content=listing(entry(name,url,t[desc]) for name,desc,url in CAREERS)
        elif key=='cinema':
            names=[('FilmScene · Chauncey / Ped Mall','https://icfilmscene.org/education/students/student-pricing/',t['film']),('Bijou Film Board','https://bijou.uiowa.edu/',t['bijou']),('Marcus Sycamore Cinema · Iowa City','https://www.marcustheatres.com/theatre-locations/sycamore-cinema',t['marcus']),('Marcus Coral Ridge Cinema · Coralville','https://www.marcustheatres.com/theatre-locations/coral-ridge-cinema',t['marcus'])]
            content=listing(entry(*item) for item in names)
            content += '<p>' + link(t['captions'], 'https://icfilmscene.org/open-captions/') + '</p>'
            content += '<p>' + link('Bijou · $4 Fridays', 'https://bijou.uiowa.edu/our-programs/4-fridays') + '</p>'
            content+='<p>'+link('Marcus · Student Thursdays','https://www.marcustheatres.com/marcus-specials/value-pricing/student-thursdays')+'</p><p>'+link(builder.get(lang,'practical/movie-nights')['title'],f'/{lang}/guides/practical/movie-nights/')+'</p>'
        elif key=='events':
            content = monthly_events(lang)
        elif key=='winter':
            content='<p>'+escape(t['wintercheck'])+'</p>'+listing([entry('Prelude to Christmas · Amana','https://amanacolonies.com/things-to-do/festivals/prelude-to-christmas/','2026-12-04 – 2026-12-20 · Amana Colonies'),entry('Iowa City Holiday Market',MARKET,'2026-12-05 · Robert A. Lee Community Recreation Center'),entry('Fire & Ice','https://northlibertyiowa.gov/winter-2027-activity-guide-now-available/','2027-01-30 · 16:00–20:00 · Centennial Park, North Liberty')])
        else:
            content='<p>'+escape(t['summercheck'])+'</p>'+listing([entry('Iowa City Farmers Market',MARKET,'Chauncey Swan · Iowa City'),entry('Summer of the Arts','https://summerofthearts.org/','Iowa Arts Festival · Iowa City Jazz Festival'),entry(builder.get(lang,'note/trip-davenport')['title'],f'/{lang}/guides/note/trip-davenport/','Freight House Farmers’ Market · Davenport')])
        body=f'<main id="main" class="dash-section"><p class="eyebrow">{link(t["home"],home_path(lang))}</p><h1>{escape(t[key])}</h1>{content}</main>'
        builder.write(route(lang,key),builder.shell(t[key],body,lang))
