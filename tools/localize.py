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


def localize_page(page, language):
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
    for i, part in enumerate(parts):
        if part.startswith('<'):
            if catalog:
                parts[i] = ATTRIBUTE.sub(attrs, part)
        elif catalog:
            parts[i] = translate(part)
    return ''.join(parts)
