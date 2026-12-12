# Purrsync

Lyrics in your terminal. The line you are on glows, the other lines stay dark.
Add `show_waveform = yes` for a cava-style waveform at the bottom.

```
        And I would walk five hundred miles
        And I would walk five hundred more
    ➜   Just to be the man who walks a thousand miles
        To fall down at your door
```

## Install

```
pip install git+https://github.com/endclosure/Purrsync
```

With mpd support:

```
pip install "purrsync[mpd] @ git+https://github.com/endclosure/Purrsync"
```

`dbus-python` and `requests` are required. `dbus-python` needs the system
package `libdbus-1-dev` on Debian and Ubuntu.

Arch Linux and other systems with PEP 668 block a system-wide pip install.
Use a venv that sees the distro `python-dbus` and `python-requests` packages:

```
python3 -m venv --system-site-packages ~/.local/share/purrsync/venv
~/.local/share/purrsync/venv/bin/pip install git+https://github.com/endclosure/Purrsync
ln -sf ~/.local/share/purrsync/venv/bin/purrsync ~/.local/bin/purrsync
```

## Config

Purrsync writes its config on the first run:

```
~/.config/purrsync/purrsync.cfg
```

```ini
[colors]
inactive = dark_gray
active = white

[display]
show_waveform = no
alignment = center

[options]
player = spotify
autoswitch = on
interval = 1500
source = any
mpd_host = 127.0.0.1
mpd_port = 6600
mpd_pass =
```

| Option | Meaning |
| --- | --- |
| `inactive` | color of the lines that are not active |
| `active` | color of the active line, drawn in a brighter tone |
| `show_waveform` | `yes` draws the waveform, `no` is the default |
| `alignment` | `left`, `center` or `right` |
| `interval` | milliseconds between two lines while the player runs |
| `source` | `any`, `lrclib` or `lyrics.ovh` |

Lyrics come from [lrclib.net](https://lrclib.net). If that fails, Purrsync
asks [lyrics.ovh](https://lyrics.ovh). Found lyrics are cached in
`~/.cache/purrsync`.

## Colors

```
purrsync inactive '#3a3a3a'
purrsync active white
purrsync inactive
```

A color is a name or a hex value. Names: `black`, `dark_gray`, `gray`,
`light_gray`, `white`, `red`, `orange`, `yellow`, `green`, `cyan`, `blue`,
`purple`, `magenta`, `pink`. Hex values take the form `#rrggbb` or `#rgb`.
Run a color command with no value to print the current one.

## Use

```
purrsync
```

| Key | Action |
| --- | --- |
| `arrow up` / `arrow down` | move the active line one line off the song |
| `arrow left` / `arrow right` | move it five lines |
| `g` | go back in sync |
| `w` | switch the waveform on and off |
| `r` | fetch the lyrics again |
| `q` | quit |

Purrsync reads the playback position from the player. Synced lyrics from
lrclib carry a timestamp per line, so the active line follows seeks and
pauses. If a song only has plain lyrics, the line comes from the position
and the song length. The `interval` option is used only when no position is
available.

The waveform reads the sound of your speakers through `parec` (PulseAudio or
PipeWire). Lines grow on loud parts and fall back on quiet parts. If `parec`
is missing, the waveform is a plain animation.

Print lyrics without the interface:

```
purrsync -t "Artist" "Title"
```

Show the config path:

```
purrsync --config
```
