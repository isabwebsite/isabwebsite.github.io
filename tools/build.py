#!/usr/bin/env python3
"""Dependency-free static journal builder. Markdown files are the only article source."""
from pathlib import Path
import dashboard
from localize import localize_page, labels
from datetime import datetime, date
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from html import escape
from urllib.parse import urlsplit, quote
import argparse, json, re, shutil, tempfile, math, os

ROOT=Path(__file__).resolve().parents[1]
def today_string():
    try:return datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
    except ZoneInfoNotFoundError:return date.today().isoformat()

DEFAULT_LANG='en'
LANGS={'en':'English','zh':'简体中文','es':'Español','ar':'العربية','hi':'हिन्दी','ko':'한국어','vi':'Tiếng Việt','fr':'Français','bn':'বাংলা','pt':'Português','sw':'Kiswahili'}

BOARD_NAMES = {
    'en': 'International Student Advisory Board',
    'zh': '国际学生咨询委员会',
    'es': 'Consejo Asesor de Estudiantes Internacionales',
    'ar': 'المجلس الاستشاري للطلاب الدوليين',
    'hi': 'अंतरराष्ट्रीय छात्र सलाहकार परिषद',
    'ko': '국제학생 자문위원회',
    'vi': 'Hội đồng Cố vấn Sinh viên Quốc tế',
    'fr': 'Conseil consultatif des étudiants internationaux',
    'bn': 'আন্তর্জাতিক শিক্ষার্থী পরামর্শ পরিষদ',
    'pt': 'Conselho Consultivo de Estudantes Internacionais',
    'sw': 'Baraza la Ushauri la Wanafunzi wa Kimataifa',
}

CATS={'study':('学习与科研','Study a little better'),'food':('吃饭与买菜','Food & groceries'),'home':('安顿日常','Make yourself at home'),'move':('出门与通勤','Getting around'),'weekend':('周末去哪儿','A little time off'),'care':('需要帮助时','Find support'),'events':('本地活动','Around town')}
WORDS={
'home':('首页','Home'),'all':('全部笔记','All notes'),'about':('关于这本小刊','About this journal'),'recent':('最近更新','Fresh pages'),
'read':('读这篇笔记','Read the note'),'source':('打开原网站','Visit the resource'),'contents':('这篇会讲什么','In this note'),'quick':('要点','The short version'),
'login':('需要账号吗','Do I need an account?'),'cost':('要花多少钱？','What does it cost?'),'checked':('资料核对日期','Sources checked'),'edited':('编辑日期','Edited'),
'author':('ISAB 编辑组 · 公开资料整理','ISAB editors · Based on published sources'),'more':('延伸阅读','Keep reading'),'past':('往期回顾','Past edition'),
'current':('查看这一期日程','Check this edition'),'future':('日程待公布','Dates to be announced'),'back':('回到全部笔记','Back to all notes'),
'print':('打印 / 保存 PDF','Print / save PDF'),'share':('复制链接','Copy link'),'copied':('链接已复制','Link copied'),'shareError':('暂时无法复制，可复制浏览器中的网址。','Copy the address from your browser instead.'),
'search':('想找点什么？','What would help today?'),'placeholder':('试试：做饭、论文、公交、租房…','Try groceries, papers, buses, rent…'),
'found':('篇笔记','notes'),'empty':('没有找到相关笔记。试试其他关键词，或查看全部笔记。','No match yet. Try another word or browse all notes.'),
'handbook':('新生手册','Handbook'),
'skip':('跳到正文','Skip to content'),'guide':('生活与学习笔记','Notes for everyday life'),'credits':('照片与资料来源','Photos & sources'),
'screen':('展开原网页参考截图','View the reference screenshot'),'screenshotNote':('截图是当时的页面，当前界面可能不同。','This records an earlier page; the current interface may differ.'),
'pastNote':('这一期已经结束，以下保留为往期参考。下一期日期请查看主办方，不沿用旧日程。','This edition has ended. The notes below are an archive; check the organizer for the next dates.'),
}
def tr(key,lang):
    text = WORDS[key][0 if lang=='zh' else 1]
    return labels(lang).get(text, text)
def cat(key,lang): return CATS[key][0 if lang=='zh' else 1]
def safe_url(url):
    return url.startswith(('/', '#')) and not url.startswith('//') or urlsplit(url).scheme in ('https','http')
def inline(text):
    tokens=[]
    def token(value): tokens.append(value);return '\x00'+str(len(tokens)-1)+'\x00'
    def link(m):
        label,url=m.groups()
        if not safe_url(url): raise ValueError('Unsupported link: '+url)
        ext=' target="_blank" rel="noopener noreferrer"' if url.startswith(('https:','http:')) else ''
        return token('<a href="'+escape(url,quote=True)+'"'+ext+'>'+escape(label)+'</a>')
    text=re.sub(r'\[([^\]]+)\]\(((?:[^\s()]|\([^\s()]*\))+)\)',link,text)
    text=escape(text)
    text=re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',text)
    text=re.sub(r'`([^`]+)`',r'<code>\1</code>',text)
    return re.sub(r'\x00(\d+)\x00',lambda m:tokens[int(m[1])],text)

def markdown(body,lang):
    lines=body.splitlines(); out=[]; headings=[]; i=0; anchor=0
    while i<len(lines):
        s=lines[i].strip()
        if not s:i+=1;continue
        h=re.match(r'^(#{2,4}) (.+)',s)
        if h:
            anchor+=1;ident='section-'+str(anchor);level=len(h[1]);headings.append((ident,h[2],level))
            out.append(f'<h{level} id="{ident}">{inline(h[2])}</h{level}>');i+=1;continue
        im=re.fullmatch(r'!\[([^\]]*)\]\(((?:[^\s()]|\([^\s()]*\))+)\)',s)
        if im:
            alt,src=im.groups()
            if not src.startswith('/assets/'):raise ValueError('Images must use /assets/: '+src)
            fig=f'<figure><a href="{escape(src)}" target="_blank" rel="noopener"><img src="{escape(src)}" alt="{escape(alt)}" loading="lazy" width="1280" height="720"></a><figcaption>{escape(alt)}</figcaption></figure>'
            out.append(f'<details class="reference-image"><summary>{tr("screen",lang)}</summary>{fig}<p>{tr("screenshotNote",lang)}</p></details>' if '/journal/' in src else fig);i+=1;continue
        if s.startswith('|') and i+1<len(lines) and re.match(r'^\|[\s:|\-]+\|$',lines[i+1].strip()):
            split=lambda x:[c.strip() for c in x.strip().strip('|').split('|')]
            cols=split(s);i+=2;rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):rows.append(split(lines[i]));i+=1
            if any(len(row)!=len(cols) for row in rows):raise ValueError('Uneven Markdown table')
            out.append('<div class="table-wrap" role="region" tabindex="0" aria-label="'+('数据表，可横向滚动' if lang=='zh' else 'Data table, scroll horizontally')+'"><table><thead><tr>'+''.join('<th scope="col">'+inline(c)+'</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(('<th scope="row">'+inline(c)+'</th>') if j==0 else '<td>'+inline(c)+'</td>' for j,c in enumerate(row))+'</tr>' for row in rows)+'</tbody></table></div>');continue
        if s.startswith('> '):
            parts=[]
            while i<len(lines) and lines[i].strip().startswith('> '):parts.append(lines[i].strip()[2:]);i+=1
            out.append('<aside class="editor-note">'+inline(' '.join(parts))+'</aside>');continue
        if re.match(r'^(?:- |\d+\. )',s):
            ordered=bool(re.match(r'^\d+\. ',s));items=[];pattern=r'^\d+\. ' if ordered else r'^- '
            while i<len(lines) and re.match(pattern,lines[i].strip()):items.append(re.sub(pattern,'',lines[i].strip()));i+=1
            tag='ol' if ordered else 'ul';out.append('<'+tag+'>'+''.join('<li>'+inline(x)+'</li>' for x in items)+'</'+tag+'>');continue
        parts=[s];i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#{2,4} |!\[|> |\||- |\d+\. )',lines[i].strip()):parts.append(lines[i].strip());i+=1
        out.append('<p>'+inline(' '.join(parts))+'</p>')
    return '\n'.join(out),headings

def read_article(path):
    raw=path.read_text(encoding='utf-8')
    if not raw.startswith('---\n'):raise ValueError(str(path)+': missing metadata')
    metadata,body=raw[4:].split('\n---\n',1);m={}
    for line in metadata.splitlines():
        if not line.strip() or line.startswith('#'):continue
        key,value=line.split(':',1)
        if key in m:raise ValueError('Duplicate field '+key)
        m[key]=value.strip()
    for key in ['lang','kind','slug','category','title','summary','takeaway','edited','checked']:
        if not m.get(key):raise ValueError(str(path)+': missing '+key)
    if m['lang'] not in LANGS or m['category'] not in CATS:raise ValueError('Unknown language/category: '+str(path))
    if not re.fullmatch('[a-z0-9-]+',m['slug']) or not re.fullmatch('[a-z]+',m['kind']):raise ValueError('Invalid article path')
    # Day-only edits still work. A timestamp must describe the actual edit, never a rebuild.
    if 'T' in m['edited']:
        stamp = datetime.fromisoformat(m['edited'].replace('Z', '+00:00'))
        if stamp.utcoffset() is None:
            raise ValueError(f'{path}: use YYYY-MM-DD or a timestamp with a timezone')
        m['edited'] = stamp.date().isoformat()
        m['edited_at'] = stamp.isoformat()
    for k in ['edited','checked','event_end']:
        if m.get(k):date.fromisoformat(m[k])
    if m.get('url') and not m['url'].startswith('https://'):raise ValueError('Resource URL must use HTTPS')
    for k in ['cover']:
        if m.get(k) and not (ROOT/m[k].lstrip('/')).is_file():raise ValueError('Missing cover '+m[k])
    expected=ROOT/'content'/m['lang']/m['kind']/(m['slug']+'.md')
    if path.resolve()!=expected.resolve():raise ValueError('Article metadata must match file location: '+str(expected.relative_to(ROOT)))
    m['key']=m['kind']+'/'+m['slug'];m['path']='/'+m['lang']+'/guides/'+m['key']+'/'
    m['body']=body.strip();m['html'],m['headings']=markdown(body,m['lang']);m['file']=str(path.relative_to(ROOT))
    plain=re.sub(r'\]\([^)]*\)','',body);cn=len(re.findall(r'[\u4e00-\u9fff]',plain))
    m['minutes']=max(1,math.ceil(cn/400 if cn>100 else len(plain.split())/220))
    return m

class Builder:
 def __init__(self,today,public_url=''):
    self.today=today;self.public_url=public_url.rstrip('/');self.articles=[read_article(p) for p in sorted((ROOT/'content').rglob('*.md'))]
    self.by_key={(a['lang'],a['key']):a for a in self.articles}
    self.article_order = {(a['lang'], a['key']): i for i, a in enumerate(self.articles)}
    if len(self.by_key)!=len(self.articles):raise ValueError('Duplicate language/article route')
    self.aliases=json.loads((ROOT/'theme/aliases.json').read_text());self.editorial=json.loads((ROOT/'theme/editorial.json').read_text());self.routes=set();self.redirects=set();self.out=None
    # Keep old edition links readable, even with a shared #section fragment.
    self.book_paths = {}
    self.articles_at = {a['path']: a for a in self.articles}
    for code in LANGS:
        edition = self.by_key.get((code, self.editorial['handbook_note']))
        if edition:
            path = '/handbook/' if code == DEFAULT_LANG else f'/{code}/handbook/'
            self.book_paths[edition['path']] = path
            self.articles_at[path] = edition
    if '/handbook/' not in self.articles_at:
        raise ValueError('The current handbook needs an English edition')

 def canonical_path(self, path):
    if path == '/en/':
        return '/'
    if path == '/en/handbook/':
        return '/handbook/'
    return self.book_paths.get(path, path)
 def records(self,lang):
    keys=sorted({a['key'] for a in self.articles})
    return [self.get(lang,key) for key in keys]
 def get(self,lang,key):
    return (self.by_key.get((lang,key)) or self.by_key.get(('en',key))
            or self.by_key.get(('zh',key)) or next((a for a in self.articles if a['key']==key),None))
 def past(self,a):return a.get('event_status')=='past' or bool(a.get('event_end') and a['event_end']<self.today)
 def event_badge(self,a,lang):
    if a['kind']!='event':return ''
    label=tr('past' if self.past(a) else ('current' if a.get('event_end') else 'future'),lang)
    return f'<span class="status-tag" data-event-end="{a.get("event_end","")}" data-event-state="{a.get("event_status","")}">{label}</span>'
 def translations(self, path):
    if self.canonical_path(path) in self.book_paths.values():
        return {self.articles_at[url]['lang']: url for url in self.book_paths.values()}
    lang, _, section = path.strip('/').partition('/')
    if section.startswith('guides/'):
        key = section[len('guides/'):]
        return {code: self.by_key[code, key]['path'] for code in LANGS if (code, key) in self.by_key}
    if lang in LANGS and section:
        return {code: f'/{code}/{section}/' for code in LANGS}
    return {code: dashboard.home_path(code) for code in LANGS}
 def language_menu(self, lang, path):
    targets = self.translations(path)
    fallback_lang = next((code for code in ('en', 'zh', *LANGS) if code in targets), lang)
    label = '语言' if lang == 'zh' else labels(lang).get('Language', 'Language')
    links = []
    for code, name in LANGS.items():
        target_lang = code if code in targets else fallback_lang
        selected = ' aria-current="true"' if code == lang else ''
        direction = 'rtl' if code == 'ar' else 'ltr'
        fallback = f' <small><bdi lang="{target_lang}">{LANGS[target_lang]}</bdi></small>' if code != target_lang else ''
        target = targets.get(target_lang, dashboard.home_path(target_lang))
        chapter_count = ''
        if target in self.articles_at:
            record = self.articles_at[target]
            chapter_count = f' data-sections="{len(record["headings"])}"'
        links.append(f'<a href="{target}" hreflang="{target_lang}"{chapter_count}{selected}>'
                     f'<bdi lang="{code}" dir="{direction}">{escape(name)}</bdi>{fallback}</a>')
    return ('<details class="language-menu"><summary><span class="globe" aria-hidden="true"></span>'
            f'<span class="language-label">{escape(label)}</span> <bdi lang="{lang}">{LANGS[lang]}</bdi>'
            '<span class="chevron" aria-hidden="true"></span></summary>'
            f'<div class="language-panel"><p>{escape(label)}</p><div class="language-links">{"".join(links)}</div></div></details>')
 def search_metadata(self, path):
    if not self.public_url or path == '/404.html':
        return '<meta name="robots" content="noindex,nofollow">'
    canonical = self.canonical_path(path)
    url = self.public_url + canonical
    tags = [f'<link rel="canonical" href="{escape(url, quote=True)}">']
    if path == '/' and self.public_url == 'https://isabwebsite.github.io':
        tags.append('<meta name="google-site-verification" content="3jwc3NSAZX7DXhmmxSBP1uStSmd54ewcX1SRnw1BQgc" />')
    lang = path.lstrip('/').partition('/')[0]
    if path not in ('/', '/handbook/') and lang not in LANGS:
        return ''.join(tags)
    alternatives = self.translations(path)
    if DEFAULT_LANG in alternatives:
        alternatives['x-default'] = alternatives[DEFAULT_LANG]
    for code, target in alternatives.items():
        tags.append(f'<link rel="alternate" hreflang="{code}" href="{escape(self.public_url + target, quote=True)}">')
    if canonical == '/':
        website = {'@context': 'https://schema.org', '@type': 'WebSite', 'url': url,
                   'name': 'ISAB Everyday Journal', 'alternateName': ['UIowa International Student Life Guide', 'ISAB Iowa City Student Guide', 'ISAB']}
        tags.append('<script type="application/ld+json">' + json.dumps(website).replace('<', r'\u003c') + '</script>')
    article = self.articles_at.get(canonical)
    if article and article['kind'] == 'handbook':
        data = {'@context': 'https://schema.org', '@type': 'Article',
                'mainEntityOfPage': url, 'headline': article['title'], 'inLanguage': article['lang'],
                'description': article['summary'],
                'author': {'@type': 'Organization', 'name': 'International Student Advisory Board',
                           'url': self.public_url + '/' + article['lang'] + '/about/'}}
        if article.get('edited_at'):
            data['dateModified'] = article['edited_at']
        if article.get('cover'):
            data['image'] = self.public_url + '/' + quote(article['cover'].lstrip('/'))
        tags.append('<script type="application/ld+json">' + json.dumps(data).replace('<', r'\u003c') + '</script>')
    return ''.join(tags)
 def write(self,path,html):
    dest=self.out/path.strip('/')
    if path.endswith('/') or path=='/':dest=dest/'index.html'
    language = path.strip('/').split('/')[0]
    if language in LANGS:
        html = localize_page(html, language)
    if path not in self.redirects:
        html = html.replace('<!-- language menu -->', self.language_menu(language if language in LANGS else DEFAULT_LANG, path), 1)
        html = html.replace('<!-- search metadata -->', self.search_metadata(path), 1)
        # Editors can leave edition-specific links in the original Markdown.
        for old, stable in self.book_paths.items():
            html = html.replace('href="' + old, 'href="' + stable)
    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(html,encoding='utf-8');self.routes.add(path)
 def shell(self,title,body,lang=DEFAULT_LANG,active='',description=''):
    zh=lang=='zh';home=dashboard.home_path(lang)
    handbook=self.get(lang,self.editorial['handbook_note'])
    handbook_label=tr('handbook',lang) if handbook['lang']==lang else 'Handbook (EN)'
    english_name = '<small lang="en">International Student Advisory Board</small>' if lang != 'en' else ''
    seo='<!-- search metadata -->'
    return f'''<!doctype html><html lang="{lang}"{' dir="rtl"' if lang=='ar' else ''}>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · ISAB</title>
<meta name="description" content="{escape(description or tr('guide',lang))}"><meta name="theme-color" content="#f7f3eb">{seo}<link rel="icon" href="/assets/isab.svg"><link rel="stylesheet" href="/theme.css"><script defer src="/journal.js"></script></head>
<body data-lang="{lang}" data-notes="{escape(labels(lang).get('notes','notes'),quote=True)}" data-past="{escape(labels(lang).get('Past edition','Past edition'),quote=True)}" data-copied="{escape(labels(lang).get('Link copied.','Link copied.'),quote=True)}" data-copy-error="{escape(labels(lang).get('Copy the address from your browser instead.','Copy the address from your browser instead.'),quote=True)}" data-today="{self.today}"><a class="skip" href="#main">{tr('skip',lang)}</a>
<header class="site-header"><a class="brand" href="{home}" aria-label="{BOARD_NAMES[lang]} · {tr('home',lang)}"><strong>ISAB</strong><span class="brand-caption">{BOARD_NAMES[lang]}{english_name}</span></a>
<nav aria-label="{'主导航' if zh else 'Main navigation'}"><a href="{home}" {'aria-current="page"' if active=='home' else ''}>{tr('home',lang)}</a><a href="{handbook['path']}" {'aria-current="page"' if active=='handbook' else ''}>{handbook_label}</a><a href="/{lang}/notes/" {'aria-current="page"' if active=='notes' else ''}>{tr('all',lang)}</a><a href="/{lang}/about/" {'aria-current="page"' if active=='about' else ''}>{'关于' if zh else 'About'}</a></nav>
<!-- language menu --></header>
{body}
<footer class="site-footer"><div><a class="footer-logo" href="{home}">ISAB</a><p>{'把有用的经验，一届一届传下去。' if zh else 'Useful little things, passed from one group of students to the next.'}</p><small>{'学生独立整理的生活与学习笔记。' if zh else 'Independently edited notes for student life.'}</small></div><div><a href="/{lang}/notes/">{tr('all',lang)}</a><a href="/{lang}/about/#sources">{tr('credits',lang)}</a><a href="/directory/">{'其他语言' if zh else 'More languages'}</a></div><span class="footer-place">IOWA CITY<br>LIFE · LEARNING · LITTLE DISCOVERIES</span></footer></body></html>'''
 def card(self,a,lang,style=''):
    i=self.article_order[(a['lang'], a['key'])];theme=['sand','rose','plum'][i%3]
    cover=a.get('cover','');photo=cover and '/journal/' not in '/'+cover
    art=f'<img src="/{escape(cover.lstrip("/"))}" alt="{escape(a.get("cover_alt",a["title"]))}" loading="lazy" width="640" height="420">' if photo else f'<span class="cover-number">{escape(a.get("site",cat(a["category"],lang)))}</span><span class="cover-word">{escape(cat(a["category"],lang))}</span><span class="cover-arrow" aria-hidden="true">↗</span>'
    fallback='<span class="language-tag">'+LANGS[a['lang']]+'</span>' if a['lang']!=lang else ''
    return f'''<article class="note-card {style}" lang="{a["lang"]}" dir="{"rtl" if a["lang"]=="ar" else "ltr"}"><a class="card-art {theme}" href="{a["path"]}" tabindex="-1" aria-hidden="true">{art}</a><div class="card-copy"><p class="eyebrow">{escape(cat(a["category"],lang))} {fallback} {self.event_badge(a,lang)}</p><h3><a href="{a["path"]}">{escape(a["title"])}</a></h3><p>{escape(a["summary"])}</p><div class="card-meta"><span>{a["minutes"]} {'分钟' if lang=='zh' else 'min read'}</span><time datetime="{a["edited"]}">{a["edited"]}</time><span aria-hidden="true">↗</span></div></div></article>'''
 def home(self,lang):
    dashboard.home(self, lang)
 def illustrated_sections(self, a):
    images = {
        'handbook/student-health': [(2, 'practical/using-healthcare', 'student-health-visit.jpg'),
                                   (4, 'practical/counseling-support', 'counseling-start.jpg')],
        'handbook/study-funding': [(3, 'practical/study-spaces', 'study-room-booking.jpg')],
        'handbook/banking-tax': [(1, 'practical/banking-notes', 'chase-branch.jpg'),
                                 (1, 'practical/wells-fargo-notes', 'wells-fargo-branch.jpg')],
    }
    body = a['html']
    for section, source, filename in images.get(a['key'], []):
        note = self.get(a['lang'], source)
        path = '/assets/journal/' + filename
        match = re.search(r'!\[([^\]]+)\]\(' + re.escape(path) + r'\)', note['body'])
        caption = escape(match[1] if match else note['title'])
        figure = (f'<figure class="handbook-example"><a href="{path}"><img loading="lazy" '
                  f'src="{path}" alt="{caption}"></a><figcaption>{caption} '
                  f'<a href="{note["path"]}">{escape(note["title"])}</a></figcaption></figure>')
        marker = f'<h2 id="section-{section + 1}">'
        if marker in body:
            body = body.replace(marker, figure + marker, 1)
        else:
            body += figure
    return body

 def handbook_feature(self, lang):
    """Show a dated shortcut while keeping the article in the topic index."""
    key = self.editorial.get('handbook_feature')
    if not key:
        return ''
    until = date.fromisoformat(self.editorial['handbook_feature_until']).isoformat()
    article = self.by_key.get((lang, key))
    if self.today > until or not article or not article.get('spotlight'):
        return ''
    return (f'<a class="book-feature" href="{article["path"]}" data-show-until="{until}">'
            f'{escape(article["spotlight"])} <span class="direction" aria-hidden="true">→</span></a>')

 def handbook_index(self, a, cover):
    """Lift the last Markdown section above the guide without renumbering shared links."""
    headings = [(anchor, title) for anchor, title, level in a['headings'] if level == 2]
    if len(headings) < 3:
        raise ValueError(f'{a["file"]}: missing handbook chapters')
    first, chapters, topics = headings[0], headings[1:-1], headings[-1]
    if topics != ('section-7', a['modules']):
        raise ValueError(f'{a["file"]}: keep the topic index at #section-7')
    # Keep the historical introduction and credits after the practical steps.
    about, start, body = a['html'].partition(f'<h2 id="{chapters[0][0]}">')
    body, marker, index = (start + body).partition(f'<h2 id="{topics[0]}">')
    groups = re.split(r'(?=<h3 id="section-\d+">)', index)
    if not marker or len(groups) < 2:
        raise ValueError(f'{a["file"]}: group topic links under ### headings')
    title = marker + groups[0]
    # Move the first shortcut to a new line without its separator.
    for i in range(1, len(groups)):
        groups[i] = re.sub(r'(<li><a [^>]+>[^<]*</a>) · ', r'\1', groups[i])
    columns = ''.join(f'<section>{group}</section>' for group in groups[1:])
    toc = [*chapters, first]
    shortcut = self.handbook_feature(a['lang']) or (
        f'<a href="#{topics[0]}">{escape(topics[1])} <span aria-hidden="true">↓</span></a>')
    hero = (
        f'<header class="book-header"><div><p class="dash-place">{escape(a["site"])}</p>'
        f'<h1>{escape(a["title"]).replace("Iowa City", "Iowa City")}</h1><p class="book-summary">{escape(a["summary"])}</p>'
        f'<div class="book-actions"><a href="#{chapters[0][0]}">{escape(chapters[0][1])} '
        '<span class="direction" aria-hidden="true">→</span></a>'
        f'{shortcut}</div>'
        f'</div>{cover}</header>'
        f'<nav class="book-topics" aria-labelledby="{topics[0]}">{title}'
        f'<div class="book-groups">{columns}</div></nav>'
    )
    return hero, toc, body + about

 def article(self,a):
    lang=a['lang'];zh=lang=='zh';key=a['key']
    facts=''.join(f'<div><dt>{tr(k,lang)}</dt><dd>{escape(a[k])}</dd></div>' for k in ['login','cost'] if a.get(k))
    resource=f'<a class="button primary resource-button" href="{escape(a["url"])}" target="_blank" rel="noopener noreferrer">{tr("source",lang)} · {escape(a.get("site",""))} ↗</a>' if a.get('url') else ''
    event=f'<aside class="event-notice" data-event-notice data-event-end="{a.get("event_end","")}" data-event-state="{a.get("event_status","")}"'+('' if self.past(a) else ' hidden')+f'>{tr("pastNote",lang)}</aside>' if a['kind']=='event' else ''
    cover=''
    download=a.get('download')
    if download:
        file_path = ROOT / download.lstrip('/')
        if not download.startswith('/assets/') or file_path.suffix != '.pdf' or not file_path.is_file():
            raise ValueError('Missing handbook PDF: '+download)
        file_language = {'zh':'英文','es':'Inglés','ar':'الإنجليزية','hi':'अंग्रेज़ी','ko':'영어','vi':'Tiếng Anh','fr':'Anglais','bn':'ইংরেজি','pt':'Inglês','sw':'Kiingereza'}.get(lang, 'English')
        file_info = f'{file_language} · PDF · {file_path.stat().st_size / 1_000_000:.1f} MB'
        cover=f'<div class="handbook-file"><img src="/{escape(a["cover"].lstrip("/"))}" alt="{escape(a["cover_alt"],quote=True)}" width="96" height="124"><div><p>{file_info}</p><a href="{escape(download)}" download>{escape(a["download_label"])}</a></div></div>'
    elif a.get('cover') and ('(/'+a['cover'].lstrip('/')+')') not in a['body']:
        src='/'+a['cover'].lstrip('/');fig=f'<figure class="article-cover"><a href="{src}" target="_blank" rel="noopener"><img src="{src}" alt="{escape(a.get("cover_alt",a["title"]))}" width="1195" height="700" loading="lazy"></a><figcaption>{escape(a.get("cover_caption",a.get("cover_alt","")))}</figcaption></figure>'
        cover=f'<details class="reference-image"><summary>{tr("screen",lang)}</summary>{fig}<p>{tr("screenshotNote",lang)}</p></details>' if '/journal/' in src else fig
    related_keys=[k.strip() for k in a.get('related','').split(',') if k.strip()]
    related=[self.get(lang,k) for k in related_keys if self.get(lang,k)]
    related+=[r for r in self.records(lang) if r['category']==a['category'] and r['key']!=key and r not in related]
    related=related[:3]
    handbook_page = key == self.editorial['handbook_note']
    in_handbook = a['kind'] == 'handbook'
    page_title = dashboard.UI[lang]['handbook_title'] if handbook_page else a['title']
    headings = [(ident, label) for ident, label, level in a['headings'] if level == 2]
    prose = self.illustrated_sections(a)
    back_url, back_label = f'/{lang}/notes/', tr('back',lang)
    crumb = f'<a href="/{lang}/notes/?topic={a["category"]}">{cat(a["category"],lang)}</a>'
    if in_handbook:
        edition = self.get(lang, self.editorial['handbook_note'])
        back_url = ('' if handbook_page else edition['path']) + '#section-7'
        back_label = escape(edition['modules'])
        crumb = f'<a href="{back_url}">{back_label}</a>'
    if handbook_page:
        header, headings, prose = self.handbook_index(a, cover)
        cover = ''
    else:
        header = (
            f'<div class="article-breadcrumb"><a href="/{lang}/notes/">{tr("all",lang)}</a>'
            f'<span>/</span>{crumb}</div>'
            f'<header class="article-header"><p class="eyebrow">{cat(a["category"],lang)} {self.event_badge(a,lang)}</p>'
            f'<h1>{escape(a["title"])}</h1><p class="article-deck">{escape(a["summary"])}</p>'
            f'<div class="article-meta"><span>{tr("author",lang)}</span>'
            f'<span>{a["minutes"]} {"分钟阅读" if zh else "min read"}</span>'
            f'<span>{tr("edited",lang)} {a["edited"]}</span></div></header>'
        )
    toc = ''.join(f'<a href="#{ident}">{escape(label)}</a>' for ident, label in headings)
    contents = tr('contents',lang)
    navigation = f'<nav aria-label="{contents}">{toc}</nav>'
    sidebar = f'<p>{contents}</p>{navigation}' if toc else ''
    mobile = f'<details class="mobile-toc"><summary>{contents}</summary>{navigation}</details>' if toc else ''
    details = f'<dl class="resource-facts">{facts}</dl>' if facts else ''
    note = ('这篇笔记依据公开资料整理。需要预约、申请或购买时，请在资源提供方的网站确认当前条件。'
            if zh else 'Compiled from published sources. Check current terms with the provider before booking, applying or buying.')
    classes = 'article-page handbook' if in_handbook else 'article-page'
    body = (
        f'<main id="main" class="{classes}">{header}'
        f'<div class="article-layout"><aside class="article-sidebar">{sidebar}'
        f'<a class="back-link" href="{back_url}"><span class="direction" aria-hidden="true">←</span> {back_label}</a></aside>'
        f'<article class="prose"><section class="quick-take"><p class="eyebrow">{tr("quick",lang)}</p>'
        f'<p class="takeaway">{escape(a["takeaway"])}</p>{details}{resource}{cover if download else ""}'
        f'<p class="checked-date">{tr("checked",lang)} <time datetime="{a["checked"]}">{a["checked"]}</time></p></section>'
        f'{event}{mobile}{"" if download else cover}{prose}'
        f'<div class="article-end"><p>{note}</p><p>{tr("checked",lang)} {a["checked"]} · {tr("edited",lang)} {a["edited"]}</p>'
        f'<div class="article-actions"><button type="button" data-copy-url>{tr("share",lang)}</button>'
        f'<button type="button" data-print>{tr("print",lang)}</button></div><p id="copy-status" role="status"></p></div>'
        f'</article></div><section class="section related"><div class="section-head"><h2>{tr("more",lang)}</h2>'
        f'<a href="/{lang}/notes/">{tr("all",lang)} ↗</a></div>'
        f'<div class="cards-three">{"".join(self.card(r,lang) for r in related)}</div></section></main>'
    )
    page = self.shell(page_title, body, lang, 'handbook' if in_handbook else 'notes', a['summary'])
    self.write(a['path'], page)
    if handbook_page:
        self.write(self.book_paths[a['path']], page)
        if lang == DEFAULT_LANG:
            self.write('/en/handbook/', page)
 def catalog(self,lang,category='',kind='',path=None):
    zh=lang=='zh';records=[a for a in self.records(lang) if (not category or a['category']==category) and (not kind or a['kind']==kind)]
    records.sort(key=lambda a:(self.past(a),-date.fromisoformat(a['edited']).toordinal(),a['title']))
    chips='<button type="button" data-topic="all" aria-pressed="true">'+('全部' if zh else 'All')+'</button>'+''.join(f'<button type="button" data-topic="{k}" aria-pressed="false">{cat(k,lang)}</button>' for k in CATS)
    items=''
    for a in records:
        hay=' '.join([a['title'],a['summary'],a.get('tags',''),re.sub(r'\s+',' ',a['body'])]).casefold()
        items+=f'<div class="catalog-item" data-category="{a["category"]}" data-search="{escape(hay,quote=True)}">{self.card(a,lang,"compact")}</div>'
    resources = dashboard.resource_matches(self, lang) if not category and not kind else ''
    results_label = escape(dashboard.RESOURCES['translations'][lang]['results'], quote=True)
    title=cat(category,lang) if category else tr('all',lang)
    body=f'''<main id="main" class="catalog-page"><header class="catalog-head"><p class="eyebrow">THE NOTEBOOK</p><h1>{title}</h1><p>{'按主题浏览，也可以搜索店名、地点或校园服务。' if zh else 'Find a note for what you need right now. Try something useful today.'}</p></header><section class="catalog-tools" aria-label="{'查找笔记' if zh else 'Find a note'}"><form role="search" id="search-form"><p class="search-prompt"><label for="search">{tr('search',lang)}</label><span id="search-example">{escape(tr('placeholder',lang))}</span></p><div class="search-input"><input id="search" type="search" aria-describedby="search-example" autocomplete="off"><button type="submit">{'查找' if zh else 'Find'} ↗</button></div></form><div class="filter-chips" aria-label="{'主题' if zh else 'Topic'}">{chips}</div><p class="results-count" id="results-count" role="status" data-resources="{results_label}">{len(records)} {tr('found',lang)}</p></section>{resources}<div class="catalog-grid">{items}</div><p class="empty-state" id="empty-state" hidden>{tr('empty',lang)}</p></main>'''
    self.write(path or '/'+lang+'/notes/',self.shell(title,body,lang,'notes'))
 def about(self,lang):
    zh=lang=='zh';photos=json.loads((ROOT/'theme/photos.json').read_text())['photos'];credits=''.join(f'<li><a href="{escape(p["source"])}" target="_blank" rel="noopener noreferrer">{escape(p["caption"].get(lang,p["caption"]["en"]))}</a> · {escape(p["author"])} · <a href="{escape(p["licenseUrl"])}">{escape(p["license"])}</a></li>' for p in photos.values())
    text='''<p>这本小刊由 ISAB 编辑组独立整理，写给正在熟悉 Iowa City、也想把日常过得轻松一点的同学。</p><p>这里会留下值得用的网站、找到资料的小方法、一顿饭的灵感，以及周末能去走走的地方。文章可以链接学校、图书馆、商家和社区资源；介绍来自同学的整理，具体服务由对应机构提供。</p><h2>经验可以分享，来源也要说清楚。</h2><p>目前的文章以公开资料整理为主，不把网页浏览写成亲身体验。每篇分别显示编辑日期和资料核对日期；调整排版或改一句话，不代表所有价格、时间和条件重新查过。</p><h2>读者不用注册。</h2><p>阅读笔记和搜索不需要账号。文中的原网站可能有自己的登录、预约或收费条件，我们把已知范围写在笔记开头。本站没有读者账户、投稿表单或在线 AI 问答，也不要求提供个人资料。</p><h2>一起让笔记变得更好。</h2><p>如果发现失效链接或过期信息，可以把文章链接、相应段落和最新来源发给 <a href="https://international.uiowa.edu/about/outreach/opportunities-ui-students/ISAB">International Student Advisory Board（ISAB）</a>。</p><h2>关于语言</h2><p>新增笔记优先维护中英文。原有周末与四季笔记保留其他九种语言；缺少对应译文时，明确标注英文，不把英文回退当成已经翻译。</p>''' if zh else '''<p>An independent journal by ISAB editors, for students making a life in and around Iowa City.</p><p>We collect useful websites, small study habits, food ideas and places to spend a free afternoon. Links may lead to libraries, schools, businesses or community services. We write the notes; the linked providers run their own services.</p><h2>Good notes show where they come from.</h2><p>Current articles are based on published sources, not invented first-person experiences. Editing dates and source-check dates are separate. A design update does not mean every price or opening hour has been checked again.</p><h2>No account needed to read.</h2><p>You can read and search without signing in. Linked resources may have their own accounts, eligibility and prices; we explain the known conditions near the start. This site has no reader accounts, submission forms or live AI chat.</p><h2>A journal we can keep improving.</h2><p>Found an old price or a broken link? Send the article link, the passage and the updated source to the <a href="https://international.uiowa.edu/about/outreach/opportunities-ui-students/ISAB">International Student Advisory Board (ISAB)</a>.</p><h2>About the languages</h2><p>New articles are maintained in English and Chinese first. Existing weekend and seasonal notes retain nine other languages. Where a translation is unavailable, the English article is clearly marked.</p>'''
    text=re.sub(r'(<h2>(?:关于语言|About the languages)</h2>)<p>.*?</p>',lambda m:m[1]+'<p>'+escape(dashboard.UI[lang]['coverage'])+'</p>',text)
    body=f'<main id="main" class="about-page"><p class="eyebrow">ABOUT THE JOURNAL</p><h1>{"把有用的小事，<br>留给下一个人。" if zh else "Small things worth<br>passing on."}</h1><div class="prose">{text}<h2 id="sources">{tr("credits",lang)}</h2><p>{"地点照片来自 Wikimedia Commons，保留各自署名与许可，经过网页缩放和裁切。历史照片均标明年份。第三方网页截图保留原权利，仅作阅读参考，来源与采集记录随图片保存。" if zh else "Place photos come from Wikimedia Commons, with their original credits and licenses, resized and cropped for the web. Historic photos retain their dates. Third-party screenshots retain their original rights and are used as reading references."}</p><ul class="credit-list">{credits}</ul><p><a href="/assets/journal/SOURCES.json">{"网页截图来源记录" if zh else "Screenshot source records"}</a></p></div></main>'
    self.write('/'+lang+'/about/',self.shell(tr('about',lang),body,lang,'about'))
 def build(self):
    with tempfile.TemporaryDirectory(prefix='.build-',dir=ROOT) as temp:
      self.out=Path(temp);shutil.copytree(ROOT/'assets',self.out/'assets')
      for src,name in [('theme/styles.css','theme.css'),('theme/site.js','journal.js')]:shutil.copyfile(ROOT/src,self.out/name)
      for a in self.articles:self.article(a)
      for lang in LANGS:
        if (lang, self.editorial['handbook_note']) not in self.by_key:
            self.redirect(f'/{lang}/handbook/', '/handbook/', lang)
        self.home(lang);self.catalog(lang);self.about(lang);dashboard.explore(self,lang)
        for category in CATS:self.catalog(lang,category=category,path=f'/{lang}/topics/{category}/')
        for old,kind in [('journal','journal'),('practical','practical'),('transport','ride'),('life','note')]:self.catalog(lang,kind=kind,path=f'/{lang}/topics/{old}/')
        # Old untranslated pages resolve explicitly to their English article.
        for a in self.records(lang):
          if a['lang']!=lang:self.redirect(f'/{lang}/guides/{a["key"]}/',a['path'],lang)
        for old,new in self.aliases.items():
          a=self.get(lang,new)
          if a:self.redirect(f'/{lang}/guides/{old}/',a['path'],lang)
      books = self.translations('/handbook/')
      language_list = []
      for code, name in LANGS.items():
        book = (f'<a href="{books[code]}" hreflang="{code}">{escape(dashboard.UI[code]["handbook_title"])}</a>'
                if code in books else '')
        language_list.append(f'<li lang="{code}" dir="auto"><a hreflang="{code}" '
                             f'href="{dashboard.home_path(code)}">{name}</a>{book}</li>')
      directory = ('<main id="main" class="about-page"><h1>Choose your language</h1>'
                   '<p>Choose a language for the Iowa City student guide or go straight to the international student handbook.</p>'
                   f'<ul class="language-directory">{"".join(language_list)}</ul></main>')
      self.write('/directory/',self.shell('International student handbooks by language',directory,'en',
                 description='Find student-written guides to studying and living in Iowa City in your language.'))
      self.write('/404.html',self.shell('Page not found','<main id="main" class="about-page"><h1>This page may have moved.</h1><p>Find the note you need in the journal.</p><a class="button primary" href="/en/notes/">Browse all notes ↗</a></main>'))
      (self.out/'legacy-routes.json').write_text(json.dumps(self.aliases,ensure_ascii=False))
      # URL metadata is generated only for an explicitly chosen public address.
      if self.public_url:
        entries = []
        for path in sorted(self.routes - self.redirects):
            if not path.endswith('/') or path != self.canonical_path(path):
                continue
            note = self.articles_at.get(path)
            modified = f'<lastmod>{note["edited"]}</lastmod>' if note else ''
            entries.append(f'<url><loc>{escape(self.public_url + path)}</loc>{modified}</url>')
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + '\n'.join(entries) + '\n</urlset>\n')
        (self.out/'sitemap.xml').write_text(xml);(self.out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+self.public_url+'/sitemap.xml\n')
      else:(self.out/'robots.txt').write_text('User-agent: *\nDisallow: /\n')
      (self.out/'build-info.json').write_text(json.dumps({'built_for':'public' if self.public_url else 'local-preview','date':self.today,'articles':len(self.articles),'routes':len(self.routes)},indent=2))
      target=ROOT/'dist'
      if target.exists():shutil.rmtree(target)
      shutil.copytree(self.out,target)
    manifest={'date':self.today,'articles':len(self.articles),'unique_articles':len({a['key'] for a in self.articles}),'routes':len(self.routes),'languages':list(LANGS),'source_files':[{k:a[k] for k in ['file','path','lang','key','checked','edited']} for a in self.articles]}
    (ROOT/'docs/build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
    index=['# 文章索引','','此索引由文稿自动生成。同一篇可有多个语言版本；请改对应文稿，不要修改网页输出。','']
    for category,names in CATS.items():
        index+=['## '+names[0],'','| 标题 | 中文文稿 | 英文文稿 |','| --- | --- | --- |']
        for a in self.records('zh'):
            if a['category']!=category:continue
            links=[]
            for code in ['zh','en']:
                translated=self.by_key.get((code,a['key']))
                links.append('[打开](../'+translated['file']+')' if translated else '暂无')
            index.append('| '+a['title'].replace('|','／')+' | '+' | '.join(links)+' |')
        index.append('')
    (ROOT/'docs/文章索引.md').write_text('\n'.join(index),encoding='utf-8')
    print(f'Built {len(self.articles)} article files / {manifest["unique_articles"]} unique notes; {len(self.routes)} routes. '+('Public build.' if self.public_url else 'Local preview only; indexing disabled.'))
 def redirect(self,path,target,lang):
    self.redirects.add(path)
    self.write(path,'<!doctype html><html lang="'+lang+'"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="0;url='+target+'"><link rel="icon" href="/assets/isab.svg"><title>ISAB · Note moved</title><p><a href="'+target+'">继续阅读 / Continue reading</a></p></html>')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--today',default=today_string());parser.add_argument('--public-url',default='');args=parser.parse_args()
    date.fromisoformat(args.today)
    if args.public_url:
      u=urlsplit(args.public_url)
      if u.scheme!='https' or not u.netloc or u.query or u.fragment or u.path not in ('','/') or u.username:raise ValueError('--public-url must be an HTTPS site root; subpath hosting is not configured.')
    Builder(args.today,args.public_url).build()
if __name__=='__main__':main()
