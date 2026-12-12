import re

import dbus

from purrsync.track import Track

try:
    from mpd import MPDClient
except ImportError:
    MPDClient = None

MPRIS_NAME = re.compile(r'org\.mpris\.MediaPlayer2|plasma-browser-integration', re.IGNORECASE)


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
        except Exception:
            self.running = False
            self.interface = None
            return False

        if 'spotify:ad' in str(trackid):
            return False
        return self._changed(artist, title, album, trackid)

    def _from_mpd(self):
        if MPDClient is None:
            return False
        client = MPDClient()
        song = {}
        try:
            client.connect(self.mpd_host, self.mpd_port)
            if self.mpd_pass:
                client.password(self.mpd_pass)
            if client.status().get('state') == 'play':
                song = client.currentsong()
        except Exception:
            song = {}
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
        return self._changed(
            str(song.get('artist', '')),
            title,
            str(song.get('album', '')),
            song.get('id', title))

    def _changed(self, artist, title, album, trackid):
        if self.track.trackid != trackid or self.track.title != title:
            self.track.update(artist, title, album, trackid)
            self.refresh()
            return True
        return False

    def refresh(self, cache=True):
        if self.track.title:
            self.track.load(self.source, cache)
