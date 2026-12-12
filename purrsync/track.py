from purrsync import lyrics


class Track:
    def __init__(self, artist='', title='', alignment=1):
        self.artist = artist
        self.title = title
        self.album = ''
        self.trackid = None
        self.alignment = alignment
        self.lyrics = []
        self.source = None

    def __str__(self):
        return self.track_name

    @property
    def track_name(self):
        return self.artist + ' - ' + self.title

    def update(self, artist, title, album, trackid):
        self.artist = artist
        self.title = title
        self.album = album
        self.trackid = trackid

    def load(self, source='any', cache=True):
        self.lyrics, self.source = lyrics.get_lyrics(self.track_name, source, cache)
        return self.lyrics

    def get_text(self):
        return '\n'.join(self.lyrics)
