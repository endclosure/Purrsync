from typing import List, Optional, Tuple
from urllib.parse import quote

from purrsync import CACHE_PATH

import os
import re
import requests

SEARCH_URL = 'https://www.google.com/search?q='
HEADER = {
    'User-Agent': 'User-Agent: Lynx/2.8.5rel.1 libwww-FM/2.14 SSL-MM/1.4.1 GNUTLS/0.8.12'
}
RESULT_CLASS = r'\w{5,7} \w{4,5} \w{5,7}'
TIMEOUT = 10


def query(track_name):
    track_name = re.sub(r'(\[.*\].*)|(\(.*\).*)', '', track_name).strip()
    return quote(track_name + ' lyrics')


def get_html(link, header=None):
    try:
        response = requests.get(link, headers=header or HEADER, timeout=TIMEOUT)
        response.raise_for_status()
    except Exception as error:
        return None, error
    return response.text, None


def _find_link(pattern, html):
    match = re.search(pattern, html)
    return match.group(1) if match else None


def get_az_html(html):
    link = _find_link(r'(http[s]?://www\.azlyrics\.com/lyrics(?:.*?))&amp', html)
    if link is None:
        return None
    page, error = get_html(link, {'User-Agent': 'Mozilla/5.0 Firefox/70.0'})
    return None if error else page


def get_genius_html(html):
    link = _find_link(r'(http[s]?://genius\.com/(?!albums)(?:.*?))&amp', html)
    if link is None:
        return None
    page, error = get_html(link, {})
    return None if error else page


def parse_genius(html):
    if html is None:
        return None
    sections = re.findall(
        r'<div data-lyrics-container="true" (?:.*?)(>.*?<)/div>', html, re.S)
    if not sections:
        return None
    text = ''
    for section in sections:
        section = section.replace('&#x27;', "'")
        text += '\n'.join(re.findall(r'>([^<]+?)<', section, re.S))
    text = re.sub(r'\n{2,}', '\n', text)
    text = text.replace('\n[', '\n\n[').replace('&quot;', '"')
    return text.split('\n')


def parse_azlyrics(html):
    if html is None:
        return None
    found = re.search(
        r'Sorry about that. -->(.*)(?:<script>(.*))<!-- MxM banner -->', html, re.S)
    if found is None:
        return None
    lines = re.sub(r'<[/]?\w*?>', '', found.group(1)).strip()
    replace = {'&quot;': '"', '&amp;': '&', '\r': ''}
    pattern = '|'.join(replace)
    lines = re.sub(pattern, lambda match: replace[match.group(0)], lines)
    return lines.split('\n')


def parse_google(html):
    entries = re.findall(
        r'<div class="{}">([^>]*?)</div>'.format(RESULT_CLASS), html, re.S)
    if len(entries) < 2:
        return None
    lines = []
    for entry in entries[1:]:
        if entry.count('\n') > 2:
            lines += entry.split('\n')
    if len(lines) < 5:
        return None
    return lines


def get_filename(track_name):
    filename = re.sub(r'(\[.*\].*)|(\(.*\).*)', '', track_name).strip()
    filename = re.sub(r'\s|/|\\|\.', '', filename)
    return os.path.join(CACHE_PATH, filename)


def get_lyrics(track_name, source='any', cache=True):
    filepath = get_filename(track_name)
    if not os.path.isdir(CACHE_PATH):
        os.makedirs(CACHE_PATH)
    if cache and os.path.isfile(filepath):
        with open(filepath, encoding='utf-8') as file:
            return file.read().splitlines(), 'cache'

    html, error = get_html(SEARCH_URL + query(track_name))
    if error:
        return ['network error: ' + str(error)], source

    sources = (
        ('google', None, parse_google),
        ('azlyrics', get_az_html, parse_azlyrics),
        ('genius', get_genius_html, parse_genius),
    )
    for name, page_of, read in sources:
        if source not in ('any', name):
            continue
        page = page_of(html) if page_of else html
        lines = read(page)
        if lines:
            with open(filepath, 'w', encoding='utf-8') as file:
                file.writelines(line.replace('&amp;', '&') + '\n' for line in lines)
            return lines, name
    return ['lyrics not found for ' + track_name], source
