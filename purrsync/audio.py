import math
import shutil
import struct
import subprocess
import threading

RATE = 8000
SAMPLES = 512
BANDS = 32
LOW = 55.0
HIGH = 3400.0
FLOOR_DB = -70.0
CEIL_DB = -20.0
FALL = 0.08
COMMAND = ('parec', '--format=s16le', '--rate={}', '--channels=1',
           '--latency-msec=40', '--device=@DEFAULT_MONITOR@')


class AudioReader:
    def __init__(self):
        self.centers = self._centers()
        self.levels = [0.0] * BANDS
        self.lock = threading.Lock()
        self.process = None
        self.thread = None
        self.alive = False

    def _centers(self):
        ratio = (HIGH / LOW) ** (1.0 / (BANDS - 1))
        return [LOW * ratio ** index for index in range(BANDS)]

    def available(self):
        return shutil.which('parec') is not None

    def start(self):
        if self.process is not None or not self.available():
            return False
        command = [part.format(RATE) if '{}' in part else part for part in COMMAND]
        try:
            self.process = subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        except OSError:
            self.process = None
            return False
        self.alive = True
        self.thread = threading.Thread(target=self._read, daemon=True)
        self.thread.start()
        return True

    def stop(self):
        process = self.process
        self.process = None
        self.alive = False
        if process is None:
            return
        try:
            process.terminate()
            process.wait(timeout=1)
        except Exception:
            pass

    def active(self):
        return self.alive

    def snapshot(self):
        with self.lock:
            return list(self.levels)

    def _read(self):
        size = SAMPLES * 2
        stream = self.process.stdout
        while self.alive:
            data = stream.read(size)
            if not data or len(data) < size:
                break
            samples = struct.unpack('<' + 'h' * SAMPLES, data)
            levels = self._analyse(samples)
            with self.lock:
                self.levels = levels
        self.alive = False

    def _analyse(self, samples):
        values = [sample / 32768.0 for sample in samples]
        levels = []
        for index, center in enumerate(self.centers):
            amplitude = self._amplitude(values, center)
            decibels = 20.0 * math.log10(amplitude + 1e-9)
            target = (decibels - FLOOR_DB) / (CEIL_DB - FLOOR_DB)
            target = min(1.0, max(0.0, target))
            levels.append(max(target, self.levels[index] - FALL))
        return levels

    def _amplitude(self, values, frequency):
        omega = 2.0 * math.pi * frequency / RATE
        coefficient = 2.0 * math.cos(omega)
        first = second = 0.0
        for value in values:
            first, second = value + coefficient * first - second, first
        power = first * first + second * second - coefficient * first * second
        return 2.0 * math.sqrt(max(power, 0.0)) / len(values)
