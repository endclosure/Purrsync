from typing import List, Optional, Tuple
from urllib.parse import quote

from purrsync import CACHE_PATH

import os
import re
import requests

TIMEOUT = 10
HEADER = {'User-Agent': 'purrsync/1.0 (https://github.com/endclosure/Purrsync)'}
SEARCH = 'https://lrclib.net/api/search?track_name={}&artist_name={}'
FALLBACK = 'https://api.lyrics.ovh/v1/{}/{}'
TIMESTAMP = re.compile(r'^\[\d{1,2}:\d{2}(?:[.:]\d+)?\]\s*')


def split_name(track_name):
    if ' - ' in track_name:
        artist, title = track_name.split(' - ', 1)
        return artist.strip(), title.strip()
    return '', track_name.strip()


def fetch_json(link):
    try:
        response = requests.get(link, headers=HEADER, timeout=TIMEOUT)
        response.raise_for_status()
        return response.json(), None
    except Exception as error:
        return None, error


def plain_lines(text):
    lines = []
    for line in (text or '').splitlines():
        line = TIMESTAMP.sub('', line).strip()
        if line:
            lines.append(line)
    return lines


def from_lrclib(artist, title):
    results, error = fetch_json(SEARCH.format(quote(title), quote(artist)))
    if error or not results:
        return None
    chosen = None
    for item in results:
        if not (item.get('plainLyrics') or item.get('syncedLyrics')):
            continue
        chosen = item
        if (title.lower() in item.get('trackName', '').lower()
                and artist.lower() in item.get('artistName', '').lower()):
            break
    if chosen is None:
        return None
    return plain_lines(chosen.get('plainLyrics') or chosen.get('syncedLyrics')) or None


def from_lyrics_ovh(artist, title):
    if not artist:
        return None
    data, error = fetch_json(FALLBACK.format(quote(artist), quote(title)))
    if error or not data:
        return None
    return plain_lines(data.get('lyrics')) or None


def get_filename(track_name):
    filename = re.sub(r'(\[.*\].*)|(\(.*\).*)', '', track_name).strip()
    filename = re.sub(r'\s|/|\\|\.', '', filename)
    return os.path.join(CACHE_PATH, filename)


def get_lyrics(track_name, source='any', cache=True):
    filepath = get_filename(track_name)
    os.makedirs(CACHE_PATH, exist_ok=True)
    if cache and os.path.isfile(filepath):
        with open(filepath, encoding='utf-8') as file:
            cached = file.read().splitlines()
        if cached:
            return cached, 'cache'

    artist, title = split_name(track_name)
    sources = (('lrclib', from_lrclib), ('lyrics.ovh', from_lyrics_ovh))
    for name, read in sources:
        if source not in ('any', name):
            continue
        lines = read(artist, title)
        if lines:
            with open(filepath, 'w', encoding='utf-8') as file:
                file.write('\n'.join(lines) + '\n')
            return lines, name
    return ['lyrics not found for ' + track_name], source
