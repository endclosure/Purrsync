import argparse
import curses
import sys

from purrsync import CONFIG_PATH, __version__, ensure_config
from purrsync import colors
from purrsync.config import Config

COLOR_NAMES = ', '.join(sorted(colors.NAMES))
HEX_EXAMPLE = '#8a8a8a'


def build_parser():
    parser = argparse.ArgumentParser(
        prog='purrsync',
        description='Show lyrics in the terminal. The active line glows and the rest stays dark.',
        epilog='Colors take a name ({}) or a hex value like {}.'.format(
            COLOR_NAMES, HEX_EXAMPLE))
    parser.add_argument('--version', action='version',
                        version='purrsync ' + __version__)
    parser.add_argument('-c', '--config', action='store_true',
                        help='print the config file path')
    parser.add_argument('-t', '--track', nargs=2, metavar=('ARTIST', 'TITLE'),
                        help='print the lyrics of a track and exit')
    commands = parser.add_subparsers(dest='command', metavar='{inactive,active}')
    for name, text in (('inactive', 'set the color of the lines that are not active'),
                       ('active', 'set the color of the active line')):
        command = commands.add_parser(name, help=text)
        command.add_argument('color', nargs='?', metavar='COLOR',
                             help='name or hex value, prints the current color when left out')
    return parser


def set_color(config, option, value):
    if value is None:
        print('{} = {}'.format(option, config.get('colors', option, '')))
        return 0
    if not colors.valid(value):
        print('unknown color: {}'.format(value))
        print('use a name ({}) or a hex value like {}'.format(COLOR_NAMES, HEX_EXAMPLE))
        return 2
    config.set('colors', option, value.strip())
    print('{} = {}'.format(option, value.strip()))
    return 0


def print_lyrics(artist, title):
    from purrsync.track import Track
    track = Track(artist=artist, title=title)
    track.load()
    print(track.track_name)
    print('-' * len(track.track_name))
    print(track.get_text())
    return 0


def run(config):
    try:
        from purrsync.player import Player
        from purrsync.window import Window
    except ImportError:
        print('purrsync needs dbus-python: pip install dbus-python')
        return 1
    player = Player(
        config.get('options', 'player', 'spotify'),
        config.get('options', 'source', 'any'),
        config.get_bool('options', 'autoswitch', True),
        (config.get('options', 'mpd_host', ''),
         config.get_int('options', 'mpd_port', 6600),
         config.get('options', 'mpd_pass', '')))
    curses.wrapper(lambda screen: Window(screen, player, config).run())
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    ensure_config()
    config = Config()
    if args.command:
        return set_color(config, args.command, args.color)
    if args.config:
        print(CONFIG_PATH)
        return 0
    if args.track:
        return print_lyrics(*args.track)
    try:
        return run(config)
    except KeyboardInterrupt:
        return 0


if __name__ == '__main__':
    sys.exit(main())
