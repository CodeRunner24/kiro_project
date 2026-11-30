"""Original stereo score and editorial sound effects for the Sketch World film."""
import math
from pathlib import Path
import wave

import numpy as np
from scipy.signal import butter, sosfilt

RATE = 48000
BEAT = 60 / 116
NOTES = ([40, 47, 55, 59], [36, 43, 52, 55], [43, 50, 55, 59], [35, 42, 51, 57])


def score(path: Path, duration: float, cues: list[tuple[float, str]]) -> None:
    rng = np.random.default_rng(881)
    stereo = np.zeros((round(RATE * (duration + .5)), 2), np.float32)

    def freq(note):
        return 440 * 2 ** ((note - 69) / 12)

    def time(seconds):
        return np.arange(round(seconds * RATE), dtype=np.float64) / RATE

    def place(at, signal, level, pan=0.0):
        start = max(0, round(at * RATE))
        length = min(len(signal), len(stereo) - start)
        if length > 0:
            stereo[start:start+length, 0] += signal[:length] * level * math.sqrt((1-pan)/2)
            stereo[start:start+length, 1] += signal[:length] * level * math.sqrt((1+pan)/2)

    def shaped(t, attack, decay):
        return np.minimum(1, t / attack) * np.exp(-t / decay)

    def noise(seconds, low, high):
        return sosfilt(butter(2, [low, high], btype='bandpass', fs=RATE, output='sos'), rng.normal(size=round(seconds*RATE)))

    for beat in range(math.ceil(duration / BEAT)):
        at = beat * BEAT
        bar, pos = divmod(beat, 4)
        root, fifth, third, top = NOTES[(bar // 2) % len(NOTES)]
        groove = .68 if 16 < at < 27 else .93 if at < 41 else 1.11
        if pos in (0, 2) or (pos == 3 and bar % 2 == 1 and at > 39):
            t = time(.24)
            kick = np.sin(2*np.pi*(43*t+9*(1-np.exp(-t*12)))) * shaped(t, .006, .055)
            place(at, kick, .22 * groove)
        if pos in (1, 3):
            t = time(.19)
            snare = noise(.19, 750, 5600) * shaped(t, .003, .038)
            place(at + .012, snare, .14 * groove, -.16)
        for sub in (0, .5):
            t = time(.10)
            place(at + sub * BEAT, noise(.10, 4600, 12000) * shaped(t, .002, .017), .054 * groove, .39 if sub else -.29)
        f = freq(root if pos != 3 else fifth)
        t = time(BEAT * .82)
        bass = (np.sin(2*np.pi*f*t) + .19*np.sin(2*np.pi*2.01*f*t)) * shaped(t, .014, .17)
        place(at + (.02 if pos % 2 else .005), bass, .13 * groove)
        for sub, note in [(0, [third+12,top,third,top+12][pos]), (.5, [fifth+12,third+12,top,third][pos])]:
            f = freq(note)
            t = time(.75)
            pluck = (np.sin(2*np.pi*f*t) + .36*np.sin(2*np.pi*2.01*f*t)*np.exp(-9*t)
                     + .12*np.sin(2*np.pi*3.02*f*t)*np.exp(-15*t)) * shaped(t, .003, .18)
            place(at + sub*BEAT + .023, pluck, .092 * groove, .26 if sub else -.25)
            place(at + sub*BEAT + .24, pluck, .016 * groove, -.42 if sub else .42)
        if pos == 0:
            t = time(BEAT * 4.7)
            env = np.minimum(t/.48, 1) * np.clip((t[-1]-t)/.88, 0, 1)
            for i, note in enumerate((root+12, fifth+12, third+12, top+12)):
                f = freq(note)
                voice = (np.sin(2*np.pi*f*t+.10*np.sin(2*np.pi*4.2*t)) + .15*np.sin(2*np.pi*f*2.003*t)) * env
                place(at, voice, (.026+.01*(at>36))*groove, [-.53, -.21, .31, .56][i])

    for at, kind in cues:
        if kind == 'paper':
            t = time(.43)
            rustle = noise(.43, 650, 7500) * np.sin(np.pi*t/.43)**2
            place(at, rustle, .21, -.28)
        elif kind == 'arc':
            t = time(.66)
            pulse = np.exp(-6*t) * (.49 + .51*np.sin(np.pi*19*t)**2)
            arc = (noise(.66, 1400, 9400)*.55 + np.sin(2*np.pi*(70*t+30*t**2))*.42) * pulse
            place(at, arc, .30, .13)
        elif kind == 'switch':
            t = time(.12)
            click = noise(.12, 580, 3600) * shaped(t, .003, .022)
            place(at, click, .44, -.05)
        elif kind == 'pass':
            for i, note in enumerate([64, 67, 71, 76]):
                t = time(.54)
                place(at+i*.079, np.sin(2*np.pi*freq(note)*t)*shaped(t,.004,.14), .143, (i-1.5)*.25)
        elif kind == 'whoosh':
            t = time(.62)
            place(at, noise(.62, 210, 2500)*np.sin(np.pi*t/.62)**2, .21, .19)

    samples = stereo[:round(duration*RATE)]
    fade = np.linspace(1, 0, round(RATE*.79), dtype=np.float32)
    samples[-len(fade):] *= fade[:, None]
    samples = np.tanh(samples * 1.25)
    with wave.open(str(path), 'wb') as wav:
        wav.setparams((2, 2, RATE, len(samples), 'NONE', 'not compressed'))
        wav.writeframes(np.round(samples * 28000).astype('<i2').tobytes())
