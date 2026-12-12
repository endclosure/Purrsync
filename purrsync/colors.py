import curses

PAIR_INACTIVE = 1
PAIR_ACTIVE = 2
PAIR_ACCENT = 3
PAIR_TITLE = 4

NAMES = {
    'black': (0, 0, 0),
    'dark_gray': (78, 78, 78),
    'gray': (128, 128, 128),
    'light_gray': (190, 190, 190),
    'white': (255, 255, 255),
    'red': (220, 60, 60),
    'orange': (230, 140, 50),
    'yellow': (230, 210, 70),
    'green': (80, 200, 90),
    'cyan': (70, 200, 210),
    'blue': (80, 130, 240),
    'purple': (160, 100, 230),
    'magenta': (220, 90, 200),
    'pink': (240, 130, 180),
}

BASIC = (
    (0, 0, 0),
    (170, 0, 0),
    (0, 170, 0),
    (170, 85, 0),
    (0, 0, 170),
    (170, 0, 170),
    (0, 170, 170),
    (170, 170, 170),
)

_enabled = False
_wide = False


def normalize(value):
    return (value or '').strip().lower().replace('-', '_').replace(' ', '_')


def parse(value):
    text = normalize(value)
    if text in NAMES:
        return NAMES[text]
    text = text.lstrip('#')
    if len(text) == 3:
        text = ''.join(char * 2 for char in text)
    if len(text) == 6:
        try:
            return tuple(int(text[index:index + 2], 16) for index in (0, 2, 4))
        except ValueError:
            return None
    return None


def valid(value):
    return parse(value) is not None


def brighten(rgb, amount=0.45):
    return tuple(int(channel + (255 - channel) * amount) for channel in rgb)


def _palette(index):
    if index >= 232:
        level = 8 + (index - 232) * 10
        return level, level, level
    index -= 16
    return ((index // 36) * 51, ((index % 36) // 6) * 51, (index % 6) * 51)


def _gap(first, second):
    return sum((a - b) ** 2 for a, b in zip(first, second))


def nearest(rgb):
    best = 231
    best_gap = None
    for index in range(16, 256):
        distance = _gap(_palette(index), rgb)
        if best_gap is None or distance < best_gap:
            best = index
            best_gap = distance
    return best


def nearest_basic(rgb):
    best = 7
    best_gap = None
    for index, color in enumerate(BASIC):
        distance = _gap(color, rgb)
        if best_gap is None or distance < best_gap:
            best = index
            best_gap = distance
    return best


def _init_pair(pair, rgb):
    index = nearest(rgb) if _wide else nearest_basic(rgb)
    try:
        curses.init_pair(pair, index, -1)
    except curses.error:
        pass


def setup(inactive='dark_gray', active='white'):
    global _enabled, _wide
    if not curses.has_colors():
        _enabled = False
        return False
    curses.start_color()
    _wide = curses.COLORS >= 256
    try:
        curses.use_default_colors()
    except curses.error:
        pass
    base = parse(inactive) or NAMES['dark_gray']
    glow = brighten(parse(active) or NAMES['white'])
    _init_pair(PAIR_INACTIVE, base)
    _init_pair(PAIR_ACCENT, base)
    _init_pair(PAIR_ACTIVE, glow)
    _init_pair(PAIR_TITLE, glow)
    _enabled = True
    return True


def inactive():
    if not _enabled:
        return curses.A_DIM
    return curses.color_pair(PAIR_INACTIVE)


def active():
    if not _enabled:
        return curses.A_BOLD
    return curses.color_pair(PAIR_ACTIVE) | curses.A_BOLD


def accent():
    if not _enabled:
        return curses.A_DIM
    return curses.color_pair(PAIR_ACCENT)


def title():
    if not _enabled:
        return curses.A_REVERSE | curses.A_BOLD
    return curses.color_pair(PAIR_TITLE) | curses.A_BOLD | curses.A_REVERSE
