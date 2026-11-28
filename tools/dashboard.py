"""Render the home dashboard and its topic directories."""
from html import escape
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
UI = json.loads((ROOT / 'theme/dashboard.json').read_text())
EVENTS = json.loads((ROOT / 'theme/monthly-events.json').read_text())
MARKET = 'https://www.icgov.org/government/departments-and-divisions/parks-and-recreation/farmers-market'
GROUPS = ('dining', 'shopping', 'cinema', 'events', 'careers', 'trips', 'transit', 'handbook')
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
    return f'<li><h3>{link(title,url)}</h3><p>{escape(detail)}</p></li>'


def listing(rows):
    return '<ul class="dash-list">'+''.join(rows)+'</ul>'


def route(lang, key):
    if key=='handbook':
        return f'/{lang}/guides/handbook/fall-2026/'
    return f'/{lang}/explore/{key}/'


def home_path(lang):
    return '/' if lang == 'en' else f'/{lang}/'


def breaks(lang):
    t=UI[lang]
    return '<div class="break-grid">'+''.join(f'<a class="break-card" href="{route(lang,k)}"><h2>{escape(t[k])}</h2><span>{escape(v)}</span></a>' for k,v in [('winter','Amana · Iowa City · North Liberty'),('summer','Iowa City Farmers Market · Summer of the Arts')])+'</div>'


def home(builder,lang):
    t=UI[lang]
    art='<figure class="dash-image"><img src="/assets/downtown-iowa-city.jpg" width="1195" height="596" alt="Clinton Street, Iowa City"><figcaption>'+link('Clinton Street · 2021',f'/{lang}/about/#sources')+'</figcaption></figure>'
    tiles=''.join(f'<a class="dash-tile" href="{route(lang,k)}"><span>{escape(t[k])}</span><b aria-hidden="true">↗</b></a>' for k in GROUPS)
    body=f'<main id="main" class="dashboard"><header class="dash-heading"><div><p class="eyebrow" lang="en">ISAB Everyday Journal</p><h1>{escape(t["home"])}</h1><p class="dash-intro">{escape(t["intro"])}</p></div>{art}</header><nav class="dash-tiles" aria-label="{escape(t["home"])}">{tiles}</nav>{breaks(lang)}</main>'
    page=builder.shell(t['home'],body,lang,'home',description=t['intro'])
    builder.write(f'/{lang}/',page)
    if lang=='en':builder.write('/',page)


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
            content+='<p>'+link('Marcus · Student Thursdays','https://www.marcustheatres.com/marcus-specials/value-pricing/student-thursdays')+'</p><p>'+link(builder.get(lang,'practical/movie-nights')['title'],f'/{lang}/guides/practical/movie-nights/')+'</p>'
        elif key=='events':
            content='<nav class="month-nav">'+''.join(link(m,'#m'+m) for m in EVENTS)+'</nav>'
            for month,shows in EVENTS.items():
                content+=f'<section id="m{month}"><h2>{month}</h2>'+listing(entry(name,url,dates+' · '+city+' · '+venue) for dates,city,name,venue,url in shows)+'</section>'
        elif key=='winter':
            content='<p>'+escape(t['wintercheck'])+'</p>'+listing([entry('Prelude to Christmas · Amana','https://amanacolonies.com/things-to-do/festivals/prelude-to-christmas/','2026-12-04 – 2026-12-20 · Amana Colonies'),entry('Iowa City Holiday Market',MARKET,'2026-12-05 · Robert A. Lee Community Recreation Center'),entry('Fire & Ice','https://northlibertyiowa.gov/winter-2027-activity-guide-now-available/','2027-01-30 · 16:00–20:00 · Centennial Park, North Liberty')])
        else:
            content='<p>'+escape(t['summercheck'])+'</p>'+listing([entry('Iowa City Farmers Market',MARKET,'Chauncey Swan · Iowa City'),entry('Summer of the Arts','https://summerofthearts.org/','Iowa Arts Festival · Iowa City Jazz Festival'),entry(builder.get(lang,'note/trip-davenport')['title'],f'/{lang}/guides/note/trip-davenport/','Freight House Farmers’ Market · Davenport')])
        body=f'<main id="main" class="dash-section"><p class="eyebrow">{link(t["home"],home_path(lang))}</p><h1>{escape(t[key])}</h1>{content}</main>'
        builder.write(route(lang,key),builder.shell(t[key],body,lang))
