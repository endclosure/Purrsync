from purrsync import lyrics


class Track:
    def __init__(self, artist='', title='', alignment=1):
        self.artist = artist
        self.title = title
        self.album = ''
        self.trackid = None
        self.alignment = alignment
        self.lyrics = []
        self.times = []
        self.duration = 0.0
        self.source = None

    def __str__(self):
        return self.track_name

    @property
    def track_name(self):
        return self.artist + ' - ' + self.title

    def update(self, artist, title, album, trackid, duration=0.0):
        self.artist = artist
        self.title = title
        self.album = album
        self.trackid = trackid
        self.duration = duration

    def load(self, source='any', cache=True):
        self.lyrics, self.times, self.source = lyrics.get_lyrics(
            self.track_name, source, cache)
        if len(self.times) != len(self.lyrics):
            self.times = []
        return self.lyrics

    def get_text(self):
        return '\n'.join(self.lyrics)
