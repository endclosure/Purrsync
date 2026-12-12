import bisect
import curses
import math
import textwrap
import time

from purrsync import colors
from purrsync.audio import AudioReader

FRAME = 0.05
POLL = 0.75
STEP = 5
WAVE_ROWS = 4
BLOCKS = ' ▁▂▃▄▅▆▇█'


class Window:
    def __init__(self, stdscr, player, config):
        self.stdscr = stdscr
        self.player = player
        self.config = config
        self.interval = max(0.25, config.get_int('options', 'interval', 1500) / 1000)
        self.alignment = config.get('display', 'alignment', 'center').strip().lower()
        self.waveform = config.get_bool('display', 'show_waveform', False)
        self.base_line = 0
        self.active_line = 0
        self.offset = 0
        self.width = 0
        self.rows = []
        self.lines = []
        self.audio = None
        self.step_time = time.monotonic()
        self.color = colors.setup(
            config.get('colors', 'inactive', 'dark_gray'),
            config.get('colors', 'active', 'white'))
        self.reload()
        if self.waveform:
            self.start_audio()

    def reload(self):
        self.lines = list(self.player.track.lyrics) or ['no lyrics yet']
        self.base_line = min(self.base_line, len(self.lines) - 1)
        self.offset = 0
        self.width = 0
        self.build_rows()

    def build_rows(self):
        width = self.width or self.stdscr.getmaxyx()[1]
        limit = max(8, width - 4)
        rows = []
        for number, line in enumerate(self.lines):
            for part in textwrap.wrap(line, limit) or ['']:
                rows.append((number, part))
        self.rows = rows or [(0, '')]

    def start_audio(self):
        if self.audio is None:
            self.audio = AudioReader()
            self.audio.start()

    def stop_audio(self):
        if self.audio is not None:
            self.audio.stop()

    def run(self):
        if self.player.running and not self.player.track.lyrics:
            self.player.refresh()
        curses.curs_set(0)
        self.stdscr.keypad(True)
        self.stdscr.timeout(int(FRAME * 1000))
        poll_time = 0.0

        try:
            while True:
                key = self.stdscr.getch()
                now = time.monotonic()
                if key in (ord('q'), ord('Q')):
                    break
                if key == ord('w'):
                    self.waveform = not self.waveform
                    if self.waveform:
                        self.start_audio()
                    else:
                        self.stop_audio()
                elif key == ord('r'):
                    self.player.refresh(cache=True)
                    self.reload()
                    self.step_time = now
                elif key == ord('g'):
                    self.offset = 0
                elif key == curses.KEY_UP:
                    self.offset -= 1
                elif key == curses.KEY_DOWN:
                    self.offset += 1
                elif key == curses.KEY_LEFT:
                    self.offset -= STEP
                elif key == curses.KEY_RIGHT:
                    self.offset += STEP

                if now - poll_time >= POLL:
                    poll_time = now
                    if self.player.update():
                        self.base_line = 0
                        self.reload()
                        self.step_time = now

                self.follow(now)
                self.draw(now)
        finally:
            self.stop_audio()
            curses.curs_set(1)

    def follow(self, now):
        if not self.lines:
            return
        line = None
        if self.player.running:
            line = self.position_line(self.player.position())
        if line is None:
            line = self.timer_line(now)
        self.base_line = max(0, min(line, len(self.lines) - 1))
        self.active_line = max(0, min(self.base_line + self.offset, len(self.lines) - 1))

    def position_line(self, position):
        if position is None:
            return None
        times = self.player.track.times
        if times:
            index = bisect.bisect_right(times, position) - 1
            return max(0, index)
        duration = self.player.track.duration
        if duration > 0:
            ratio = min(0.999, max(0.0, position / duration))
            return int(ratio * len(self.lines))
        return None

    def timer_line(self, now):
        if not self.player.running:
            return self.base_line
        if now - self.step_time >= self.interval:
            steps = int((now - self.step_time) / self.interval)
            self.step_time += steps * self.interval
            return self.base_line + steps
        return self.base_line

    def draw(self, now):
        height, width = self.stdscr.getmaxyx()
        self.stdscr.erase()
        if height < 6 or width < 12:
            self.safe(0, 0, 'window too small', curses.A_BOLD)
            self.stdscr.refresh()
            return
        if width != self.width:
            self.width = width
            self.build_rows()
        wave_rows = WAVE_ROWS if self.waveform else 0
        self.draw_header(width)
        self.draw_lyrics(2, height - 3 - wave_rows, width)
        if wave_rows:
            self.draw_wave(height - 1 - wave_rows, wave_rows, width, now)
        self.draw_footer(height, width)
        if not self.player.running:
            self.safe(2, 0, self.centered('player is not running, waiting...', width),
                      curses.A_DIM)
        self.stdscr.refresh()

    def draw_header(self, width):
        track = self.player.track
        name = track.title or 'purrsync'
        if track.artist:
            name = track.artist + ' - ' + name
        if track.source:
            name += '  (' + str(track.source) + ')'
        self.safe(0, 0, self.fit(name, width), colors.title())
        self.safe(1, 0, ' ' * (width - 1), curses.A_REVERSE)

    def draw_lyrics(self, top, bottom, width):
        if bottom < top:
            return
        height = bottom - top + 1
        first = 0
        for index, (number, _) in enumerate(self.rows):
            if number == self.active_line:
                first = index
                break
        start = max(0, min(first - height // 2, len(self.rows) - height))
        for offset in range(height):
            index = start + offset
            if index >= len(self.rows):
                break
            number, text = self.rows[index]
            attr = colors.active() if number == self.active_line else colors.inactive()
            self.safe(top + offset, 0, self.place(text, width), attr)

    def draw_wave(self, top, rows, width, now):
        levels = self.levels(now, width)
        for column in range(width - 1):
            units = levels[column] * rows * 8
            for row in range(rows):
                value = units - row * 8
                if value <= 0:
                    break
                block = BLOCKS[min(8, max(1, int(round(value))))]
                self.safe(top + rows - 1 - row, column, block, colors.accent())

    def levels(self, now, width):
        count = max(1, width - 1)
        if self.audio is not None and self.audio.active():
            bands = self.audio.snapshot()
            size = len(bands)
            return [bands[min(size - 1, column * size // count)] for column in range(count)]
        return [self.sine_level(column, width, now) for column in range(count)]

    def sine_level(self, column, width, now):
        if not self.player.running:
            return 0.0
        place = column / max(1, width - 1)
        value = (0.55 * math.sin(now * 2.0 + place * 8.0)
                 + 0.28 * math.sin(now * 3.6 - place * 15.0 + 1.1)
                 + 0.17 * math.sin(now * 1.4 + place * 3.0 + 2.3))
        return min(1.0, abs(value) * (1.0 - 0.35 * place))

    def draw_footer(self, height, width):
        keys = ' q quit  w waveform  r reload  arrows offset  g sync '
        self.safe(height - 1, 0, self.fit(keys, width), curses.A_REVERSE)
        counter = ' {}/{} '.format(self.active_line + 1, len(self.lines))
        if self.offset:
            counter = ' {:+d} '.format(self.offset) + counter
        self.safe(height - 1, max(0, width - len(counter) - 1), counter,
                  curses.A_REVERSE | curses.A_BOLD)

    def place(self, text, width):
        room = width - 1
        text = text[:max(0, room - 1)]
        if self.alignment == 'center':
            return text.center(room)
        if self.alignment == 'right':
            return text.rjust(room)
        return ' ' + text

    def centered(self, text, width):
        return text.center(max(1, width - 1))

    def fit(self, text, width):
        return text[:max(0, width - 1)].ljust(max(0, width - 1))

    def safe(self, row, column, text, attr=0):
        height, width = self.stdscr.getmaxyx()
        if row < 0 or row >= height or column < 0 or column >= width:
            return
        try:
            self.stdscr.addstr(row, column, text[:width - column], attr)
        except curses.error:
            pass
