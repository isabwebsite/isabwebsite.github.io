"""Render the home dashboard and its topic directories."""
from html import escape
from datetime import date, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
UI = json.loads((ROOT / 'theme/dashboard.json').read_text())
EVENTS = json.loads((ROOT / 'theme/monthly-events.json').read_text())
FOOTBALL = json.loads((ROOT / 'theme/football.json').read_text())
CALENDAR_FORMATS = json.loads((ROOT / 'theme/calendar-formats.json').read_text())
MARKET = 'https://www.icgov.org/government/departments-and-divisions/parks-and-recreation/farmers-market'
GROUPS = ('dining', 'groceries', 'shopping', 'cinema', 'events', 'careers', 'trips', 'transit')
EVENT_TOPICS = ('events', 'broadway', 'sports')
STORES = {'trader-joes','paradise-indian-market','new-pioneer','bread-garden'}
RESOURCES = json.loads((ROOT / 'theme/student-resources.json').read_text(encoding='utf-8'))


def link(label, address):
    return f'<a href="{escape(address,quote=True)}">{escape(label)}</a>'


def entry(title,url,detail=''):
    return f'<li><h3><bdi>{link(title,url)}</bdi></h3><p><bdi>{escape(detail)}</bdi></p></li>'


def listing(rows):
    return '<ul class="dash-list">'+''.join(rows)+'</ul>'


def resource_item(builder, lang, key, item, compact=False):
    labels = RESOURCES['translations'][lang]
    action = labels['tasks'][key]
    name = item['name']
    words = ' '.join((name, item['keywords'], labels['aliases'].get(key, ''), action,
                      RESOURCES['translations']['en']['tasks'][key]))
    attrs = (f'data-resource="{key}" data-category="{item["topic"]}" '
             f'data-search="{escape(words, quote=True)}"')
    if compact:
        target = route(lang, 'careers') + '#resource-' + key
        return (f'<li {attrs}><a href="{target}"><bdi lang="en">{escape(name)}</bdi></a>'
                f'<span>{escape(action)}</span></li>')
    if not item['url'].startswith('https://'):
        raise ValueError(f'Expected a secure resource URL for {key}')
    guide = ''
    if 'guide' in item:
        article, _, anchor = item['guide'].partition('#')
        path = builder.get(lang, article)['path']
        guide = link(labels['guide'], path + ('#' + anchor if anchor else ''))
    check = ''
    if key in RESOURCES['groups']['graduation']:
        check = (f'<input type="checkbox" data-graduation="{key}" autocomplete="off" '
                 f'aria-labelledby="task-{key}" aria-describedby="resource-{key}-description">')
    description_id = f' id="resource-{key}-description"' if check else ''
    return (f'<li id="resource-{key}" {attrs}>{check}'
            f'<h3 id="task-{key}"><bdi lang="en">{link(name, item["url"])}</bdi></h3>'
            f'<p{description_id}>{escape(action)}</p>{guide}</li>')


def resource_matches(builder, lang):
    """Search the same entries from the full notebook, without duplicating any articles."""
    cards = ''.join(resource_item(builder, lang, key, item, compact=True)
                    for entries in RESOURCES['groups'].values()
                    for key, item in entries.items())
    title = link(UI[lang]['careers'], route(lang, 'careers'))
    return (f'<aside class="resource-matches"><h2>{title}</h2>'
            f'<ul id="resource-hits" hidden>{cards}</ul></aside>')


def resource_directory(builder, lang):
    t = RESOURCES['translations'][lang]
    links, sections = [], []
    for group, entries in RESOURCES['groups'].items():
        title = t['groups'][group]
        links.append(link(title, '#help-' + group))
        cards = ''.join(resource_item(builder, lang, key, item)
                        for key, item in entries.items())
        progress = ''
        if group == 'graduation':
            progress = (f'<p id="graduation-progress" role="status" hidden>'
                        f'{escape(t["statusText"])} · <bdi dir="ltr"></bdi></p>')
        sections.append(f'<section id="help-{group}" class="resource-group">'
                        f'<h2>{escape(title)}</h2>{progress}<ul>{cards}</ul></section>')
    return (f'<p class="resource-intro">{escape(t["intro"])}</p>'
            '<div class="resource-search" role="search" hidden>'
            f'<p class="search-prompt"><label for="resource-query">{escape(t["label"])}</label>'
            f'<span id="resource-example">{escape(t["placeholder"])}</span></p>'
            f'<div><input id="resource-query" type="search" autocomplete="off" dir="auto" '
            f'aria-describedby="resource-example" aria-controls="resource-list">'
            f'<button type="button" id="resource-clear">{escape(t["reset"])}</button></div>'
            f'<p id="resource-count" role="status" data-label="{escape(t["results"],quote=True)}"></p></div>'
            f'<nav class="resource-nav" aria-label="{escape(t["label"],quote=True)}">{"".join(links)}</nav>'
            f'<p id="resource-empty" hidden>{escape(t["none"])}</p>'
            f'<div id="resource-list">{"".join(sections)}</div>')


def transit_steps(labels):
    guide = 'https://transportation.uiowa.edu/cambus/transit'
    image_root = 'https://transportation.uiowa.edu/sites/transportation.uiowa.edu/files/2025-10/'
    images = ['Transit-guide-graphics.png', 'Transit-guide-graphics-01.jpg', 'Transit-guide-graphics-02.jpg']
    steps = []
    for caption, filename in zip(labels['steps'], images):
        source = image_root + filename
        steps.append(f'<li><a href="{source}" aria-label="{escape(caption, quote=True)}">'
                     f'<img src="{source}" alt="{escape(caption, quote=True)}" loading="lazy"></a>'
                     f'<p>{escape(caption)}</p></li>')
    return (f'<section class="transit-walkthrough"><h2>{escape(labels["title"])}</h2>'
            '<p><bdi>Iowa City Transit · Coralville Transit · CAMBUS</bdi></p>'
            f'<ol class="trip-steps">{"".join(steps)}</ol>'
            f'<p>{link(labels["download"], guide)} · University of Iowa</p></section>')


def illustrated_entry(article):
    cover = article.get('cover')
    if not cover:
        return entry(article['title'], article['path'], article['summary'])
    alt = article.get('cover_alt') or article['title']
    return (f'<li class="illustrated-entry"><img src="/{escape(cover, quote=True)}" '
            f'alt="{escape(alt, quote=True)}" loading="lazy"><div>'
            f'<h3>{link(article["title"], article["path"])}</h3>'
            f'<p>{escape(article["summary"])}</p></div></li>')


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
    heading = escape(t['home'])
    phrases = t.get('home_phrases', [])
    if phrases and ''.join(phrases) == t['home']:
        heading = '<wbr>'.join(f'<span class="title-phrase">{escape(word)}</span>' for word in phrases)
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
    tiles.append(f'<a class="dash-tile" href="{handbook["path"]}#section-7">'
                 f'<strong>{escape(handbook["modules"])}</strong>'
                 '<span class="direction" aria-hidden="true">→</span></a>')
    gym = builder.get(lang, 'journal/campus-gym')
    tiles.append(f'<a class="dash-tile" href="{gym["path"]}"><strong>{escape(t["gym"])}</strong>'
                 '<span class="direction" aria-hidden="true">→</span><small>CRWC · Field House</small></a>')
    body = (f'<main id="main" class="dashboard"><header class="dash-heading"><div class="dash-lead">'
            '<p class="dash-place"><bdi lang="en">University of Iowa · Iowa City</bdi></p>'
            f'<h1>{heading}</h1><p class="dash-intro">{escape(t["intro"])}</p>'
            f'<a class="handbook-link" href="{handbook["path"]}">{escape(t["handbook"])}'
            f'<span class="direction" aria-hidden="true">→</span></a>{builder.handbook_feature(lang)}</div>{art}</header>'
            f'<section class="dash-topics"><h2 id="topics-heading">{escape(t["topics_heading"])}</h2>'
            f'<nav class="dash-tiles" aria-labelledby="topics-heading">{"".join(tiles)}</nav></section>{breaks(lang)}</main>')
    page=builder.shell(t['home_title'],body,lang,'home',description=t['intro'])
    builder.write(f'/{lang}/',page)
    if lang=='en':builder.write('/',page)


def event_intervals(values, unit, lang):
    intervals = []
    parse = date.fromisoformat if unit == 'date' else time.fromisoformat
    fmt = CALENDAR_FORMATS[lang]
    digits = str.maketrans('0123456789', UI[lang]['digits'])
    for value in values:
        edges = value.split('/')
        parsed = [parse(edge) for edge in edges]
        canonical = [item.isoformat() if unit == 'date' else item.strftime('%H:%M') for item in parsed]
        if len(edges) > 2 or edges != canonical or (unit == 'date' and parsed[-1] < parsed[0]):
            raise ValueError(f'Invalid event {unit} range: {value}')
        times = []
        for edge, item in zip(edges, parsed):
            if unit == 'date':
                label = fmt['date'].format(weekday=fmt['weekdays'][item.weekday()],
                                           month=fmt['months'][item.month - 1], day=item.day)
            else:
                periods = fmt.get('periods')
                hour = (item.hour % 12 or 12) if periods else item.hour
                label = fmt['time'].format(hour=hour, minute=f'{item.minute:02}',
                                           dayPeriod=periods[item.hour // 12] if periods else '')
            times.append(f'<time datetime="{edge}">{escape(label.translate(digits))}</time>')
        intervals.append('<span class="event-interval">' + ' – '.join(times) + '</span>')
    return ' · '.join(intervals)


def event_row(record, lang):
    t = UI[lang]
    if isinstance(record, list):
        # Committees can still append records in the original five-column format.
        schedule, city, title, venue, url = record
        record = dict(city=city, title=title, venue=venue, url=url)
        digits = str.maketrans('0123456789', t['digits'])
        schedule = f'<bdi dir="ltr">{escape(schedule.translate(digits))}</bdi>'
    else:
        if not record['sessions']:
            raise ValueError(f'Missing event date: {record["title"]}')
        slots = []
        for session in record['sessions']:
            day = event_intervals([session['date']], 'date', lang)
            times = event_intervals(session.get('times', []), 'hour', lang)
            if len(session.get('times', [])) > 1:
                times = escape(t['separate_sessions']) + ': ' + times
            slots.append('<span class="event-slot">' + ' · '.join(filter(None, [day, times])) + '</span>')
            if not times:
                notice = t[record.get('time_notice', 'event_check_time')]
                slots.append('<small class="event-slot">' + link(notice, record.get('time_url', record['url'])) + '</small>')
        schedule = ''.join(slots)
    kind = t['event_kinds'][record['kind']] if record.get('kind') else ''
    admission = t['event_admission'][record['admission']] if record.get('admission') else ''
    detail = ' · '.join(escape(label) for label in (kind, admission) if label)
    if record.get('min_age'):
        age = str(int(record['min_age'])).translate(str.maketrans('0123456789', t['digits']))
        detail = ' · '.join(filter(None, [detail, f'<bdi dir="ltr">{age}+</bdi>']))
    summary = f'<p class="event-detail">{detail}</p>' if detail else ''
    ticket = ''
    if record.get('tickets_open'):
        opening = record['tickets_open']
        day = event_intervals([opening['date']], 'date', lang)
        hour = event_intervals([opening['time']], 'hour', lang)
        ticket = f'<p class="ticket-release">{link(t["event_claim"], opening["url"])} · {day} · {hour}</p>'
    if 'student_balcony_usd' in record:
        price = str(record['student_balcony_usd']).translate(str.maketrans('0123456789', t['digits']))
        ticket += '<p>' + escape(t['student_balcony'].format(price=price)) + '</p>'
    if record.get('student_note'):
        ticket += '<p class="event-students">' + escape(t[record['student_note']]) + '</p>'
    if record.get('tickets'):
        ticket += '<p class="ticket-release">' + link(t['ticket_link'], record['tickets']) + '</p>'
    return (record['city'], f'<li>{summary}<h4><bdi lang="en">{link(record["title"], record["url"])}</bdi></h4>'
            f'<p class="event-schedule">{schedule}</p><p><bdi lang="en">{escape(record["venue"])}</bdi></p>{ticket}</li>')


def ordered_event_months():
    """Show the upcoming issue first after the monthly editorial cutoff; preserve archives."""
    try:
        today = datetime.now(ZoneInfo('America/Chicago')).date()
    except ZoneInfoNotFoundError:
        today = date.today()
    current = today.strftime('%Y-%m')
    next_month = f'{today.year + (today.month == 12):04d}-{today.month % 12 + 1:02d}'
    featured = next_month if today.day >= 25 and next_month in EVENTS else current
    upcoming = sorted(m for m in EVENTS if m >= current and m != featured)
    archive = sorted((m for m in EVENTS if m < current), reverse=True)
    return ([featured] if featured in EVENTS else []) + upcoming + archive


def event_calendar(lang, collection='events'):
    t = UI[lang]
    digits = str.maketrans('0123456789', t['digits'])
    links, sections = [], []
    for month in ordered_event_months():
        shows = EVENTS[month]
        by_city = {}
        games = {}
        for record in shows:
            collections = record.get('sections', ['events']) if isinstance(record, dict) else ['events']
            if collection in collections:
                city, row = event_row(record, lang)
                local_rows = by_city.setdefault(city, [])
                if collection == 'events' and 'sports' in collections:
                    games.setdefault(city, []).append(row)
                else:
                    local_rows.append(row)
        if not by_city:
            continue
        year, number = month.split('-')
        label = t['months'][int(number)-1].format(year=year.translate(digits))
        stamp = f'<time datetime="{month}">{escape(label)}</time>'
        links.append(f'<a href="#m{month}">{stamp}</a>')
        city_order = dict.fromkeys(('Iowa City', 'Coralville', 'North Liberty', *by_city))
        cities = []
        for city in city_order:
            if city not in by_city:
                continue
            rows = listing(by_city[city]) if by_city[city] else ''
            if city in games:
                count = str(len(games[city])).translate(digits)
                rows += (f'<details class="game-list"><summary>{escape(t["sports"])} ({count})</summary>'
                         + listing(games[city]) + '</details>')
            cities.append(f'<div class="city-events"><h3><bdi lang="en">{escape(city)}</bdi></h3><div>{rows}</div></div>')
        entries = ''.join(cities) or f'<p>{escape(t["calendar_empty"])}</p>'
        sections.append(f'<section class="event-month" id="m{month}"><h2>{stamp}</h2>{entries}</section>')
    return (f'<nav class="month-nav" aria-label="{escape(t["calendar_months"], quote=True)}">{"".join(links)}</nav>'
            f'<p class="event-zone">{escape(t["event_zone"])} <bdi dir="ltr">(America/Chicago)</bdi></p>{"".join(sections)}')


def event_directory(lang, topic):
    t = UI[lang]
    links = []
    for key in EVENT_TOPICS:
        active = ' aria-current="page"' if key == topic else ''
        links.append(f'<a href="{route(lang, key)}"{active}>{escape(t[key])}</a>')
    intro = f'<nav class="event-categories" aria-label="{escape(t["events"], quote=True)}">{"".join(links)}</nav>'
    if topic == 'sports':
        intro += ('<nav class="month-nav" aria-label="'+escape(t['sports'])+'">'
                  + link(t['indoor_sports'], '#basketball') + link(t['football'], '#football') + '</nav>')
        football = []
        for year, games in sorted(FOOTBALL.items()):
            digits = str.maketrans('0123456789', t['digits'])
            football.append(f'<h3>{year.translate(digits)}</h3>' + listing(event_row(game, lang)[1] for game in games))
            if games and games[0].get('season_info') and t.get('football_sale_' + year):
                football.append('<p>' + link(t['football_sale_' + year], games[0]['season_info']) + '</p>')
            if t.get('football_single_' + year):
                football.append('<p>' + link(t['football_single_' + year], 'https://hawkeyesports.com/tickets/football') + '</p>')
            if t.get('football_student_' + year):
                football.append('<p class="event-students">' + link(t['football_student_' + year], 'https://hawkeyesports.com/tickets/football') + '</p>')
        return (intro + f'<section id="basketball"><h2>{escape(t["indoor_sports"])}</h2>'
                + f'<p class="event-students">{escape(t["student_sports"])} '
                + link(t['student_portal'], 'https://hawkeyesports.com/hawksnest') + '</p>'
                + event_calendar(lang, topic) + '</section>'
                + f'<section id="football"><h2>{escape(t["football"])}</h2>' + ''.join(football)
                + '<p>' + link(t['student_portal'], 'https://hawkeyesports.com/hawksnest') + '</p></section>')
    return intro + event_calendar(lang, topic)


def articles(builder,lang,key):
    rows=builder.records(lang)
    if key=='dining':return [a for a in rows if a['kind']=='place' and a['slug'] not in STORES]
    if key == 'groceries':
        grocery_notes = STORES | {'aldi-shopping-notes', 'costco-shopping-gas-notes', 'iowa-city-farmers-market'}
        return [a for a in rows if a['slug'] in grocery_notes]
    if key == 'shopping':
        return [a for a in rows if a['slug'] in ('aldi-shopping-notes', 'costco-shopping-gas-notes', 'budget-bytes-notes')]
    if key=='trips':return sorted((a for a in rows if a['kind']=='note' and a['slug'].startswith('trip-')),key=lambda a:(a['slug']!='trip-davenport',a['title']))
    return [a for a in rows if a['category']=='move']


def explore(builder,lang):
    t=UI[lang]
    for key in ('dining','groceries','shopping','trips','transit','cinema','careers', *EVENT_TOPICS, 'winter','summer'):
        if key in ('dining','groceries','shopping','trips','transit'):
            content=listing(illustrated_entry(a) for a in articles(builder,lang,key))
            if key == 'shopping':
                labels = RESOURCES['translations'][lang]
                choices = ''.join(link(labels['groups'][section], route(lang, 'careers') + '#help-' + section)
                                  for section in ('reuse', 'benefits'))
                content = (f'<nav class="resource-nav" aria-label="{escape(t["careers"], quote=True)}">'
                           f'{choices}</nav>' + content)
            if key == 'groceries':
                pantry = t['pantry']
                guide = builder.get(lang, 'practical/student-support')
                content = ('<section class="cinema-group" id="food-pantry">'
                           f'<h2>{escape(pantry["title"])}</h2><p><bdi>Food Pantry at Iowa</bdi></p>'
                           f'<p>{escape(pantry["intro"])}</p><p>'
                           + ' · '.join([link(pantry['visit'], guide['path'] + '#section-3'),
                                         link(pantry['hours'], 'https://foodpantry.org.uiowa.edu/'),
                                         link(pantry['map'], 'https://imu.uiowa.edu/directory')])
                           + '</p></section>' + content)
            if key == 'transit':
                fare_guide = builder.get(lang, 'ride/coralville-fares')
                content = f'<p>{link(t["transit_detail"], fare_guide["path"])}</p>' + transit_steps(t["transit_app"]) + content
        elif key=='careers':
            content = resource_directory(builder, lang)
        elif key=='cinema':
            showcase = [
                ('FilmScene · Chauncey / Ped Mall', 'https://icfilmscene.org/education/students/student-pricing/', t['film'],
                 t['captions'], 'https://icfilmscene.org/open-captions/'),
                ('Bijou Film Board', 'https://bijou.uiowa.edu/', t['bijou'],
                 'Bijou · $4 Fridays', 'https://bijou.uiowa.edu/our-programs/4-fridays'),
            ]
            content = ''.join(f'<section class="cinema-group"><h2>{link(name, url)}</h2><p>{escape(detail)}</p>'
                              f'<p>{link(label, info)}</p></section>' for name, url, detail, label, info in showcase)
            venues = [('Sycamore Cinema · Iowa City', 'https://www.marcustheatres.com/theatre-locations/sycamore-cinema', '1602 Sycamore Street · ' + t['sycamore_program']),
                      ('Coral Ridge Cinema · Coralville', 'https://www.marcustheatres.com/theatre-locations/coral-ridge-cinema', '1451 Coral Ridge Avenue')]
            content += ('<section class="cinema-group"><h2>Marcus Theatres</h2>'
                        f'<p>{escape(t["marcus_formats"])}</p><p>{escape(t["marcus"])}</p>'
                        + listing(entry(*item) for item in venues)
                        + '<p>' + link('Marcus · Student Thursdays', 'https://www.marcustheatres.com/marcus-specials/value-pricing/student-thursdays')
                        + '</p><p>' + link(t['marcus_format_link'], 'https://movieflex.marcustheatres.com/amenities/theatre-technology/reald-3d')
                        + '</p></section>')
            movie_guide = builder.get(lang, 'practical/movie-nights')
            content += '<p>' + link(movie_guide['title'], movie_guide['path']) + '</p>'
        elif key in EVENT_TOPICS:
            content = event_directory(lang, key)
        elif key=='winter':
            content = (f'<p>{escape(t["wintercheck"])}</p>' + event_calendar(lang, 'winter')
                       + f'<section><h2>{escape(t["season_resources"])}</h2>'
                       + listing([
                           entry('Prelude to Christmas', 'https://amanacolonies.com/things-to-do/festivals/prelude-to-christmas/', 'Amana Colonies'),
                           entry('Tannenbaum Forest', 'https://amanacolonies.com/things-to-do/festivals/tannenbaum-forest/', 'Festhalle Barn · Amana'),
                           entry('Iowa City Holiday Market', MARKET, 'Robert A. Lee Community Recreation Center · Iowa City'),
                           entry('Fire & Ice', 'https://northlibertyiowa.gov/annual-event/fire-and-ice/', 'Centennial Park · North Liberty'),
                       ]) + '</section>')
        else:
            content = (event_calendar(lang, 'summer')
                       + f'<section><h2>{escape(t["season_resources"])}</h2><p>{escape(t["summercheck"])}</p>'
                       + listing([
                           entry('Iowa City Farmers Market', MARKET, 'Chauncey Swan · Iowa City'),
                           entry('Coralville Farmers Market', 'https://iowariverlanding.com/', 'Iowa River Landing · Coralville'),
                           entry('Summer of the Arts', 'https://summerofthearts.org/', 'Iowa Arts Festival · Iowa City Jazz Festival'),
                           entry(builder.get(lang,'note/trip-davenport')['title'], f'/{lang}/guides/note/trip-davenport/', 'Freight House Farmers’ Market · Davenport'),
                       ]) + '</section>')
        extra = ' resource-directory' if key == 'careers' else ''
        description = RESOURCES['translations'][lang]['intro'] if key == 'careers' else ''
        body=f'<main id="main" class="dash-section{extra}"><p class="eyebrow">{link(t["home"],home_path(lang))}</p><h1>{escape(t[key])}</h1>{content}</main>'
        builder.write(route(lang,key),builder.shell(t[key],body,lang,description=description))
