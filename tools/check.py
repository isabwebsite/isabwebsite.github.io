#!/usr/bin/env python3
"""Offline checks for manuscript integrity, generated links and maintenance behavior."""
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote, urljoin, quote
from pathlib import Path
from datetime import datetime
import json, re, tempfile
from build import ROOT, Builder, LANGS, CATS, inline, markdown, read_article
from dashboard import EVENTS, EVENT_TOPICS, RESOURCES, event_row
from xml.etree import ElementTree

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__();self.ids=set();self.duplicates=[];self.refs=[];self.h1=0;self.refresh=False;self.errors=[]
        self.canonical = None
        self.alternates = {}
        self.language_links = []
        self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if a.get('id'):
            if a['id'] in self.ids:self.duplicates.append(a['id'])
            self.ids.add(a['id'])
        if tag=='h1':self.h1+=1
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonical = a.get('href')
        if tag == 'link' and a.get('rel') == 'alternate' and 'hreflang' in a:
            self.alternates[a['hreflang']] = a.get('href')
        if tag == 'a' and 'hreflang' in a:
            self.language_links.append((a['hreflang'], a.get('href')))
        if tag=='meta' and a.get('http-equiv')=='refresh':self.refresh=True
        if tag=='img' and not a.get('alt'):self.errors.append('Image without alternative text')
        for k in ['href','src']:
            if a.get(k):self.refs.append(a[k])

def main():
    dist=ROOT/'dist'
    if not dist.exists():raise SystemExit('先运行 python3 tools/build.py / Build first.')
    b=Builder('2026-11-06');errors=[];warnings=[]
    pages={p:Page(p.read_text(encoding='utf-8')) for p in dist.rglob('*.html')}
    links=0
    for p,page in pages.items():
        route='/'+str(p.relative_to(dist))
        if route.endswith('index.html'):route=route[:-10]
        if page.duplicates:errors.append(f'{route}: duplicate ids {page.duplicates}')
        if not page.refresh and page.h1!=1:errors.append(f'{route}: expected one h1, found {page.h1}')
        errors.extend(f'{route}: {e}' for e in page.errors)
        for ref in page.refs:
            u=urlsplit(urljoin('https://local.invalid'+route,ref))
            if u.hostname!='local.invalid':continue
            links+=1;target=dist/unquote(u.path).lstrip('/')
            if target.is_dir():target=target/'index.html'
            if not target.is_file():errors.append(f'{route}: missing {ref}');continue
            if u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:errors.append(f'{route}: missing anchor {ref}')
    for a in b.articles:
        for key in [x.strip() for x in a.get('related','').split(',') if x.strip()]:
            if not b.get(a['lang'],key):errors.append(f'{a["file"]}: missing related {key}')
    for key in b.editorial['starting_notes']+b.editorial['season_notes']:
        if not b.get('en',key):errors.append('Missing editorial selection '+key)
    for old,new in b.aliases.items():
        if not b.get('en',new):errors.append('Missing redirect target '+new)

    # Every originally imported file remains represented by a current source route.
    imported=json.loads((ROOT/'docs/import-record.json').read_text())
    if len(b.articles)<imported['markdown_files']:errors.append('Fewer source files than original import')
    baseline=ROOT/'docs/original-routes.json'
    if baseline.exists():
        for route in json.loads(baseline.read_text()):
            if not (dist/route.lstrip('/')/'index.html').is_file():errors.append('Missing original route '+route)

    # A single-language contribution must show up in the catalog without requiring a translation.
    fake=dict(b.articles[0],lang='zh',kind='resource',slug='maintenance-smoke',key='resource/maintenance-smoke')
    b.articles.append(fake);b.by_key[('zh',fake['key'])]=fake
    if not any(a['key']==fake['key'] for a in b.records('en')):errors.append('Single-language article omitted')
    # A time range, separate performances and the ticket release are three different things.
    sample = dict(title='Example', venue='Venue', city='Iowa City', url='https://example.org/',
                  sessions=[dict(date='2027-02-21', times=['13:00', '16:00'])],
                  tickets_open=dict(date='2027-02-17', time='12:00', url='https://example.org/tickets'))
    for code in LANGS:
        _, row = event_row(sample, code)
        expected_times = ('2027-02-21', '13:00', '16:00', '2027-02-17', '12:00')
        if any(f'<time datetime="{value}">' not in row for value in expected_times) or row.count('event-interval') != 5:
            errors.append(f'Event lost a performance or a ticket release in {code}')
    split_shows = event_row(sample, 'en')[1]
    sample['sessions'][0]['times'] = ['13:00/16:00']
    if event_row(sample, 'en')[1].count('event-interval') != 4 or '1:00' not in split_shows:
        errors.append('A continuous time range and two showtimes must display differently')
    legacy = ['2027-02-21', 'Iowa City', 'Example', 'Venue', 'https://example.org/']
    if '2027-02-21' not in event_row(legacy, 'en')[1]:
        errors.append('Could not read the previous monthly event format')
    # A ticket must lead to the same performance or game in every language.
    tickets = {key: set() for key in EVENT_TOPICS}
    for shows in EVENTS.values():
        for show in shows:
            if isinstance(show, dict) and show.get('tickets'):
                for key in show.get('sections', ['events']):
                    if key in tickets:
                        tickets[key].add(show['tickets'])
    all_tickets = set().union(*tickets.values())
    for code in LANGS:
        for key, expected in tickets.items():
            path = dist / code / 'explore' / key / 'index.html'
            if path not in pages or set(pages[path].refs) & all_tickets != expected:
                errors.append(f'Calendar ticket links differ from the source on /{code}/explore/{key}/')
    # The resource directory and notebook search must lead to the same offices.
    resource_items = {key: item for group in RESOURCES['groups'].values() for key, item in group.items()}
    if len(resource_items) != sum(len(entries) for entries in RESOURCES['groups'].values()):
        errors.append('Duplicate resource key in the directory')
    for code in LANGS:
        strings = RESOURCES['translations'][code]
        if set(strings['tasks']) != set(resource_items) or set(strings['groups']) != set(RESOURCES['groups']):
            errors.append('Resource translation keys differ: ' + code)
        directory = f'/{code}/explore/careers/'
        hub = pages[dist / code / 'explore/careers/index.html']
        notes = pages[dist / code / 'notes/index.html']
        if directory not in pages[dist / code / 'index.html'].refs or directory not in notes.refs:
            errors.append('Missing resource directory link: ' + code)
        shopping = pages[dist / code / 'explore/shopping/index.html']
        for group in ('reuse', 'benefits'):
            if directory + '#help-' + group not in shopping.refs:
                errors.append(f'Shopping shortcut missing: {code}/{group}')
        for key in RESOURCES['groups']['graduation']:
            if not {f'task-{key}', f'resource-{key}-description', 'graduation-progress'} <= hub.ids:
                errors.append(f'Missing graduation checklist labels: {code}/{key}')
        for key, item in resource_items.items():
            fragment = 'resource-' + key
            if fragment not in hub.ids or item['url'] not in hub.refs or directory + '#' + fragment not in notes.refs:
                errors.append(f'Resource not reachable from search: {code}/{key}')
            if not strings['tasks'].get(key, '').strip() or item['topic'] not in CATS:
                errors.append(f'Missing resource task or invalid topic: {code}/{key}')
    # A visible language link must lead to the translation of the current page.
    handbook = b.editorial['handbook_note']
    for code in LANGS:
        for section in ('', 'notes/', 'explore/careers/', 'explore/events/', 'explore/broadway/', 'explore/sports/', 'explore/winter/', 'explore/summer/', 'topics/food/', 'guides/'+handbook+'/'):
            page_path = dist/code/section/'index.html'
            if section.startswith('guides/') and (code, handbook) not in b.by_key:
                continue
            expected = []
            for chosen in LANGS:
                if section.startswith('guides/'):
                    record = b.get(chosen, handbook)
                    expected.append((record['lang'], b.canonical_path(record['path'])))
                else:
                    target = '/' if chosen == 'en' and not section else f'/{chosen}/{section}'
                    expected.append((chosen, target))
            if pages[page_path].language_links != expected:
                errors.append(f'Language menu loses its destination: /{code}/{section}')
    # A shared address should open the current edition, with the same topic
    # destinations in each available language, even after the articles are edited.
    def topic_links(article):
        html = (dist / article['path'].strip('/') / 'index.html').read_text(encoding='utf-8')
        intro = html.partition('<article class="prose">')[0]
        topic_nav = intro.partition('<nav class="book-topics"')[2].partition('</nav>')[0]
        if not topic_nav:
            errors.append('Handbook topics must precede the article: ' + article['path'])
        return [ref.removeprefix('/' + article['lang']) for ref in Page('<nav' + topic_nav).refs]

    reference = topic_links(b.get('en', handbook))
    for code in LANGS:
        edition = b.get(code, handbook)
        stable = b.canonical_path(edition['path'])
        if edition['lang'] != code:
            if stable not in pages[dist / code / 'handbook/index.html'].refs:
                errors.append('Missing handbook fallback: ' + code)
            continue
        if stable not in pages[dist / code / 'index.html'].refs or stable not in pages[dist / 'directory/index.html'].refs:
            errors.append('Homepage or language directory misses handbook: ' + code)
        for address in {stable, edition['path'], f'/{code}/handbook/'}:
            book = pages[dist / address.strip('/') / 'index.html']
            if book.refresh or 'section-7' not in book.ids or book.language_links != pages[dist / edition['path'].strip('/') / 'index.html'].language_links:
                errors.append('Handbook must open with its topic list and language links: ' + address)
        first = pages[dist / code / 'guides/handbook/arrival-checklist/index.html']
        travel = f'/{code}/guides/handbook/f-1-travel/'
        if 'section-3' not in first.ids or travel not in first.refs or travel.removeprefix('/'+code) not in reference:
            errors.append('Missing travel guide or original first-week bookmark: ' + code)
        destinations = topic_links(edition)
        for target in reference:
            route = target.partition('#')[0]
            if not route.startswith('/guides/handbook/'):
                continue
            article = b.by_key.get((code, route.removeprefix('/guides/').strip('/')))
            if not article:
                continue  # Partial translations can use the existing fallback.
            if target not in destinations:
                errors.append('Missing handbook destination: ' + code + target)
            path = dist / article['path'].strip('/') / 'index.html'
            if path in pages and stable + '#section-7' not in pages[path].refs:
                errors.append('Missing link back to handbook topics: ' + article['path'])
    adjacent = inline('[超市](/zh/explore/groceries/)，再查[公交](/zh/explore/transit/)。')
    if adjacent.count('<a href=') != 2 or 'href="/zh/explore/groceries/"' not in adjacent:
        errors.append('Adjacent links in prose must keep their separate destinations')
    # Markdown input never becomes executable HTML or JavaScript links.
    if '<script>' in inline('<script>alert(1)</script>'):errors.append('Raw HTML not escaped')
    try:inline('[bad](javascript:alert)');errors.append('Unsafe link accepted')
    except ValueError:pass
    for invalid in ['//external.example/x','javascript:alert(1)','data:text/plain,x']:
        try:inline('[bad]('+invalid+')');errors.append('Unsafe URL accepted: '+invalid)
        except ValueError:pass
    html,toc=markdown('## Title\n\n| Name | Value |\n| --- | --- |\n| A | B |\n\n- One\n- Two\n','en')
    if len(toc)!=1 or '<table>' not in html or html.count('<li>')!=2:errors.append('Markdown structures failed')
    # Canonical addresses follow the actual page route, including non-article pages.
    with tempfile.TemporaryDirectory() as folder:
        probe=Builder('2026-11-06','https://preview.example');probe.out=Path(folder)
        for article in probe.articles:
            if article['kind'] != 'handbook':
                continue
            url = probe.canonical_path(article['path'])
            metadata = probe.search_metadata(url)
            data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', metadata)[1])
            if data.get('image') != (probe.public_url + '/' + quote(article['cover'].lstrip('/')) if article.get('cover') else None):
                errors.append('Wrong handbook image: ' + url)
            if data.get('dateModified') != article.get('edited_at'):
                errors.append('Wrong edit time: ' + url)
            if 'dateModified' in data:
                stamp = datetime.fromisoformat(data['dateModified'])
                if stamp.utcoffset() is None or stamp.date().isoformat() != article['edited']:
                    errors.append('Incorrect timezone or date: ' + url)
        probe.write('/zh/notes/',probe.shell('Notes','<main id="main"><h1>Notes</h1></main>'))
        if 'href="https://preview.example/zh/notes/"' not in (probe.out/'zh/notes/index.html').read_text():errors.append('Canonical route mismatch')
        for path in ('/', '/en/', '/zh/'):
            metadata = Page(probe.search_metadata(path))
            alternates = metadata.alternates
            if metadata.canonical != probe.public_url + ('/zh/' if path == '/zh/' else '/'):
                errors.append('Incorrect homepage canonical: ' + path)
            if set(alternates) != set(LANGS) | {'x-default'} or alternates['en'] != alternates['x-default'] or alternates['en'] != probe.public_url + '/':
                errors.append('Incorrect homepage language links: ' + path)
    sitemap = dist / 'sitemap.xml'
    if sitemap.exists():
        entries = ElementTree.parse(sitemap).findall('{*}url')
        urls = [node.findtext('{*}loc') for node in entries]
        dates = {node.findtext('{*}loc'): node.findtext('{*}lastmod') for node in entries}
        base = pages[dist / 'index.html'].canonical.rstrip('/')
        if any(b.canonical_path(urlsplit(url).path) != urlsplit(url).path for url in urls) or len(urls) != len(set(urls)):
            errors.append('Sitemap should contain each canonical URL once')
        for path, article in b.articles_at.items():
            address = base + b.canonical_path(path)
            page = pages[dist / path.strip('/') / 'index.html']
            if page.canonical != address or dates.get(address) != article['edited']:
                errors.append('Incorrect canonical URL or edit date: ' + path)
            alternates = {lang: base + value for lang, value in b.translations(path).items()}
            if 'en' in alternates:
                alternates['x-default'] = alternates['en']
            if page.alternates != alternates or not set(alternates.values()).issubset(dates.keys()):
                errors.append('Missing article language links in page or sitemap: ' + path)
    # Never publish local paths, personal account IDs or secrets with the website.
    patterns=[r'/Users/',r'(?i)[A-Za-z0-9._%+-]+@(?:gmail|outlook|hotmail|icloud|yahoo)\.com',r'(?i)NETLIFY_AUTH_TOKEN',r'(?i)sk-proj-[A-Za-z0-9_-]{10,}']
    leaks=[]
    for p in dist.rglob('*'):
        if p.suffix in ['.html','.js','.json','.css','.txt','.xml','.md'] and p.is_file():
            text=p.read_text(encoding='utf-8',errors='replace')
            if any(re.search(pattern,text) for pattern in patterns):leaks.append(str(p.relative_to(dist)))
    if leaks:errors.append('Personal/config data found in public output: '+', '.join(leaks[:10]))
    report={'article_files':len(b.articles)-1,'unique_notes':len({a['key'] for a in b.articles})-1,'html_pages':len(pages),'internal_references_checked':links,'errors':errors,'warnings':warnings,'external_links':'Not live-checked by this offline test','source_review':'Imported dates retained; only new resources rechecked in this revision'}
    (ROOT/'docs/check-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
