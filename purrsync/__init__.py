from pathlib import Path
from shutil import copy
import os

__version__ = '1.0.0'

CACHE_PATH = Path.home() / '.cache' / 'purrsync'
CONFIG_DIR = Path.home() / '.config' / 'purrsync'
CONFIG_PATH = CONFIG_DIR / 'purrsync.cfg'
DEFAULT_CONFIG = Path(__file__).parent / 'purrsync.cfg'


def ensure_config(path=CONFIG_PATH):
    if path.exists():
        return False
    os.makedirs(path.parent, exist_ok=True)
    copy(DEFAULT_CONFIG, path)
    return True
