import math
import os
import random
import struct
import wave

SR = 22050
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.sounds')


def _write(name, samples):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name + '.wav')
    if os.path.exists(path):
        return path
    frames = b''.join(
        struct.pack('<h', max(-32767, min(32767, int(s * 32767.0))))
        for s in samples)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(frames)
    return path


def _env(i, n, attack=0.05, curve=3.0):
    t = i / n
    a = min(1.0, (i / (n * attack + 1e-9))) if attack > 0 else 1.0
    return a * (1.0 - t) ** curve


def _lowpass(samples, alpha):
    out = []
    y = 0.0
    for s in samples:
        y += alpha * (s - y)
        out.append(y)
    return out


def whoosh():
    n = int(SR * 0.28)
    out = []
    for i in range(n):
        t = i / n
        amp = math.sin(math.pi * t) ** 2
        sweep = 0.25 + 0.55 * t
        out.append((random.uniform(-1, 1) * 0.6 + math.sin(2 * math.pi * (140 + 260 * t) * i / SR) * 0.2) * amp * sweep)
    return _write('whoosh', _lowpass(out, 0.28))


def squish(strength=1.0):
    n = int(SR * 0.35)
    out = []
    for i in range(n):
        t = i / n
        wob = 1.0 + 0.5 * math.sin(2 * math.pi * (28 + 40 * t) * i / SR)
        out.append(random.uniform(-1, 1) * 0.9 * wob * _env(i, n, 0.02, 2.5) * strength)
    return _write('squish', _lowpass(out, 0.18))


def thud():
    n = int(SR * 0.22)
    out = []
    for i in range(n):
        t = i / n
        f = 90.0 - 50.0 * t
        out.append((math.sin(2 * math.pi * f * i / SR) * 0.9
                    + random.uniform(-1, 1) * 0.25 * (1 - t)) * _env(i, n, 0.01, 3.0))
    return _write('thud', _lowpass(out, 0.4))


def shot():
    n = int(SR * 0.18)
    out = []
    for i in range(n):
        t = i / n
        out.append((random.uniform(-1, 1) * 1.2 + math.sin(2 * math.pi * 55 * i / SR) * 0.5)
                   * math.exp(-14 * t))
    return _write('shot', _lowpass(out, 0.55))


def boom():
    n = int(SR * 1.4)
    out = []
    brown = 0.0
    for i in range(n):
        t = i / n
        brown = (brown + random.uniform(-1, 1) * 0.12) * 0.995
        sub = math.sin(2 * math.pi * (48 - 20 * t) * i / SR)
        crack = random.uniform(-1, 1) * math.exp(-18 * t)
        out.append((brown * 2.2 + sub * 0.7 + crack) * _env(i, n, 0.005, 2.0))
    return _write('boom', _lowpass(out, 0.3))


def generate_all():
    return {
        'whoosh': whoosh(),
        'squish': squish(),
        'thud': thud(),
        'shot': shot(),
        'boom': boom(),
    }
