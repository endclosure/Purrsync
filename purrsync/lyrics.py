from urllib.parse import quote

from purrsync import CACHE_PATH

import os
import re
import requests

TIMEOUT = 10
HEADER = {'User-Agent': 'purrsync/1.0 (https://github.com/endclosure/Purrsync)'}
SEARCH = 'https://lrclib.net/api/search?track_name={}&artist_name={}'
QUERY = 'https://lrclib.net/api/search?q={}'
FALLBACK = 'https://api.lyrics.ovh/v1/{}/{}'
TAG = re.compile(r'\[(\d{1,2}):(\d{2})(?:[.:](\d{1,3}))?\]')
TAG_START = re.compile(r'^\s*(?:\[\d{1,2}:\d{2}(?:[.:]\d{1,3})?\])+\s*')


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


def parse_lrc(text):
    times = []
    lines = []
    for raw in (text or '').splitlines():
        tags = list(TAG.finditer(raw))
        if not tags:
            continue
        content = TAG_START.sub('', raw).strip()
        for tag in tags:
            minutes, seconds, fraction = tag.groups()
            value = int(minutes) * 60 + int(seconds)
            if fraction:
                value += int(fraction) / (1000.0 if len(fraction) == 3 else 100.0)
            times.append(value)
            lines.append(content)
    order = sorted(range(len(times)), key=times.__getitem__)
    return [times[index] for index in order], [lines[index] for index in order]


def plain_lines(text):
    lines = []
    for raw in (text or '').splitlines():
        line = TAG_START.sub('', raw).strip()
        if line:
            lines.append(line)
    return lines


def normalize(text):
    return re.sub(r'[^a-z0-9]+', ' ', (text or '').lower()).strip()


def full_match(item, artist, title):
    track = normalize(item.get('trackName'))
    name = normalize(item.get('artistName'))
    wanted_track = normalize(title)
    wanted_artist = normalize(artist)
    if wanted_track not in track and track not in wanted_track:
        return False
    return wanted_artist in name or name in wanted_artist


def pick(results, artist=None, title=None):
    first = None
    for item in results or ():
        if not (item.get('plainLyrics') or item.get('syncedLyrics')):
            continue
        if artist is None:
            return item
        if first is None:
            first = item
        if full_match(item, artist, title):
            return item
    return None if artist is not None else first


def from_lrclib(artist, title):
    results, error = fetch_json(SEARCH.format(quote(title), quote(artist)))
    if error:
        return None, None
    chosen = pick(results, artist, title) or pick(results)
    if chosen is None and artist:
        extra, error = fetch_json(QUERY.format(quote(title + ' ' + artist)))
        if not error:
            chosen = pick(extra, artist, title)
    if chosen is None:
        return None, None
    if chosen.get('syncedLyrics'):
        times, lines = parse_lrc(chosen['syncedLyrics'])
        if lines:
            return lines, times
    lines = plain_lines(chosen.get('plainLyrics'))
    return (lines, []) if lines else (None, None)


def from_lyrics_ovh(artist, title):
    if not artist:
        return None, None
    data, error = fetch_json(FALLBACK.format(quote(artist), quote(title)))
    if error or not data:
        return None, None
    lines = plain_lines(data.get('lyrics'))
    return (lines, []) if lines else (None, None)


def get_filename(track_name):
    filename = re.sub(r'(\[.*\].*)|(\(.*\).*)', '', track_name).strip()
    filename = re.sub(r'\s|/|\\|\.', '', filename)
    return os.path.join(CACHE_PATH, filename)


def read_cache(filepath):
    if not os.path.isfile(filepath):
        return None
    with open(filepath, encoding='utf-8') as file:
        text = file.read()
    if filepath.endswith('.lrc'):
        times, lines = parse_lrc(text)
        return (lines, times) if lines else None
    lines = plain_lines(text)
    return (lines, []) if lines else None


def write_cache(filepath, lines, times):
    with open(filepath, 'w', encoding='utf-8') as file:
        if times:
            for value, line in zip(times, lines):
                file.write('[%02d:%05.2f] %s\n' % (int(value // 60), value % 60, line))
        else:
            file.write('\n'.join(lines) + '\n')


def get_lyrics(track_name, source='any', cache=True):
    os.makedirs(CACHE_PATH, exist_ok=True)
    base = get_filename(track_name)
    synced_path = base + '.lrc'
    plain_path = base + '.txt'
    if cache:
        for path in (synced_path, plain_path):
            cached = read_cache(path)
            if cached:
                return cached[0], cached[1], 'cache'

    artist, title = split_name(track_name)
    sources = (('lrclib', from_lrclib), ('lyrics.ovh', from_lyrics_ovh))
    for name, read in sources:
        if source not in ('any', name):
            continue
        lines, times = read(artist, title)
        if lines:
            write_cache(synced_path if times else plain_path, lines, times)
            return lines, times, name
    return ['lyrics not found for ' + track_name], [], source
