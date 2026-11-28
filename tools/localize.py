"""Localize shared page controls using the site's checked-in language catalogs."""
import json
import re
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

CATALOGS = Path(__file__).resolve().parents[1] / 'theme' / 'languages'
ATTRIBUTE = re.compile(r'\b(alt|aria-label|placeholder|content)="([^"]*)"')


@lru_cache(maxsize=None)
def labels(language):
    path = CATALOGS / (language + '.json')
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}


def localize_page(page, language, path):
    catalog = labels(language)

    def translate(encoded):
        raw = unescape(encoded)
        key = raw.strip()
        if key in catalog:
            return escape(raw.replace(key, catalog[key], 1), quote=True)
        match = re.fullmatch(r'(\d+) (min read|notes)', key)
        if match and match[2] in catalog:
            return match[1] + ' ' + escape(catalog[match[2]])
        return encoded

    def attrs(match):
        return match[1] + '="' + translate(match[2]) + '"'

    parts = re.split(r'(<[^>]*>)', page)
    in_option = False
    for i, part in enumerate(parts):
        if part.startswith('<'):
            if part.startswith('<option '):
                in_option = True
            elif part.startswith('</option'):
                in_option = False
            if catalog:
                parts[i] = ATTRIBUTE.sub(attrs, part)
        elif catalog and not in_option:
            parts[i] = translate(part)
    page = ''.join(parts)
    # Preserve the current section when switching from a catalog or About page.
    if re.fullmatch(r'/[a-z]{2}/(?:about|notes|topics/[^/]+|explore/[^/]+)/', path):
        suffix = path.split('/', 2)[2]
        page = re.sub(r'<option value="/([a-z]{2})/"', lambda m: '<option value="/'+m[1]+'/'+suffix+'"', page)
    return page
