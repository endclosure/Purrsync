from configparser import ConfigParser

from purrsync import CONFIG_PATH, ensure_config


class Config:
    def __init__(self, path=CONFIG_PATH):
        self.path = path
        ensure_config(path)
        self.parser = ConfigParser(interpolation=None)
        self.parser.read(path)

    def get(self, section, option, fallback=''):
        try:
            return self.parser.get(section, option)
        except Exception:
            return fallback

    def get_int(self, section, option, fallback=0):
        try:
            return self.parser.getint(section, option)
        except Exception:
            return fallback

    def get_bool(self, section, option, fallback=False):
        try:
            return self.parser.getboolean(section, option)
        except Exception:
            return fallback

    def set(self, section, option, value):
        if not self.parser.has_section(section):
            self.parser.add_section(section)
        self.parser.set(section, option, str(value))
        self.save()

    def save(self):
        with open(self.path, 'w', encoding='utf-8') as file:
            self.parser.write(file)
