import re
import time

import dbus

from purrsync.track import Track

try:
    from mpd import MPDClient
except ImportError:
    MPDClient = None

MPRIS_NAME = re.compile(r'org\.mpris\.MediaPlayer2|plasma-browser-integration', re.IGNORECASE)
MICRO = 1000000.0
POSITION_STEP = 0.2


class Player:
    def __init__(self, name, source, autoswitch, mpd_connect):
        self.player_name = name
        self.source = source
        self.autoswitch = autoswitch
        self.running = False
        self.track = Track()
        self.interface = None
        self.mpd_host = mpd_connect[0] or '127.0.0.1'
        self.mpd_port = int(mpd_connect[1] or 6600)
        self.mpd_pass = mpd_connect[2] or ''
        self.position_base = 0.0
        self.position_clock = time.monotonic()
        self.update()

    def connect(self):
        try:
            bus = dbus.SessionBus()
            if self.autoswitch:
                for name in bus.list_names():
                    if not MPRIS_NAME.search(name):
                        continue
                    properties = self._properties(bus, name)
                    if properties.Get(
                            'org.mpris.MediaPlayer2.Player', 'PlaybackStatus') == 'Playing':
                        self.player_name = name.split('MediaPlayer2.')[-1]
                        self.interface = properties
                        self.running = True
                        return True
            else:
                self.interface = self._properties(
                    bus, 'org.mpris.MediaPlayer2.' + self.player_name)
                self.running = True
                return True
        except (dbus.exceptions.DBusException, AttributeError):
            pass
        self.interface = None
        self.running = False
        return False

    def _properties(self, bus, name):
        obj = bus.get_object(name, '/org/mpris/MediaPlayer2')
        return dbus.Interface(obj, 'org.freedesktop.DBus.Properties')

    def update(self):
        if not self.running:
            self.connect()
        if self.running:
            return self._from_mpris()
        return self._from_mpd()

    def _from_mpris(self):
        try:
            status = self.interface.Get(
                'org.mpris.MediaPlayer2.Player', 'PlaybackStatus')
            if status != 'Playing':
                self.running = False
                return False
            metadata = self.interface.Get(
                'org.mpris.MediaPlayer2.Player', 'Metadata')
            title = metadata['xesam:title'].strip()
            if not title:
                return False
            artist = metadata.get('xesam:artist', '')
            artist = artist[0] if isinstance(artist, list) else artist
            artist = str(artist).strip()
            if re.search('chromium|plasma', self.player_name) and '-' in title:
                artist, title = [part.strip() for part in title.split('-', 1)]
            title = title.strip()
            album = str(metadata.get('xesam:album', ''))
            trackid = metadata.get('mpris:trackid', title)
            duration = float(metadata.get('mpris:length', 0)) / MICRO
        except Exception:
            self.running = False
            self.interface = None
            return False

        if 'spotify:ad' in str(trackid):
            return False
        return self._changed(artist, title, album, trackid, duration)

    def _from_mpd(self):
        if MPDClient is None:
            return False
        client = MPDClient()
        song = {}
        status = {}
        try:
            client.connect(self.mpd_host, self.mpd_port)
            if self.mpd_pass:
                client.password(self.mpd_pass)
            status = client.status()
            if status.get('state') == 'play':
                song = client.currentsong()
        except Exception:
            song = {}
            status = {}
        finally:
            try:
                client.disconnect()
            except Exception:
                pass
        title = str(song.get('title', '')).strip()
        if not title:
            self.running = False
            return False
        self.player_name = 'mpd'
        self.running = True
        self.mark_position(float(status.get('elapsed', 0) or 0))
        duration = float(song.get('duration', 0) or 0)
        return self._changed(
            str(song.get('artist', '')),
            title,
            str(song.get('album', '')),
            song.get('id', title),
            duration)

    def _changed(self, artist, title, album, trackid, duration=0.0):
        if self.track.trackid != trackid or self.track.title != title:
            self.track.update(artist, title, album, trackid, duration)
            self.mark_position(0.0)
            self.refresh()
            return True
        self.track.duration = duration
        return False

    def read_position(self):
        if self.interface is None:
            return None
        try:
            return float(self.interface.Get(
                'org.mpris.MediaPlayer2.Player', 'Position')) / MICRO
        except Exception:
            return None

    def mark_position(self, value):
        self.position_base = max(0.0, value)
        self.position_clock = time.monotonic()

    def position(self):
        if not self.running:
            return self.position_base
        if time.monotonic() - self.position_clock >= POSITION_STEP:
            value = self.read_position()
            if value is not None:
                self.mark_position(value)
        return self.position_base + (time.monotonic() - self.position_clock)

    def refresh(self, cache=True):
        if self.track.title:
            self.track.load(self.source, cache)
