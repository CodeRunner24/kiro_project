"""Original gothic score for the Sketch World film: cathedral organ, cello, theremin, heartbeat and storm.

Everything is synthesized here with numpy, so the film carries no third-party music.
Same interface as score.py: score(path, duration, cues) with cues = [(seconds, kind), ...].

Form (fractions of the film length):
  0.00-0.12  storm and heartbeat over an organ pedal on D: the body on the slab
  0.12-0.45  organ chords i-VI-iv-V in D minor with a cello ostinato: the lab at work
  0.45-0.86  timpani, full organ and the theremin motif: the experiment runs
  0.86-1.00  the chord turns to D major and resolves: "It's alive!"

Cue kinds: paper, arc, switch, pass, whoosh, thunder, heartbeat, alive.
"""
import math
from pathlib import Path
import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

RATE = 48000
BPM = 76
BEAT = 60 / BPM
# Chords as MIDI notes: Dm, Bb, Gm, A (harmonic minor dominant), then Dm, F, Gm/Bb, A7.
PROGRESSION = ([38, 50, 53, 57], [34, 50, 53, 58], [31, 50, 55, 58], [33, 49, 52, 57],
               [38, 50, 53, 57], [41, 48, 53, 57], [34, 50, 55, 58], [33, 49, 55, 57])
# Theremin motif, one note per beat (None = rest): D F E D C# D A ... rising to the high D.
MOTIF = [62, 65, 64, 62, 61, 62, None, 57, 58, 57, 55, 53, 52, 53, 57, None,
         62, 65, 69, 70, 69, 67, 65, 64, 65, 64, 62, 61, 62, None, None, None]


def freq(note):
    return 440.0 * 2 ** ((note - 69) / 12)


def score(path: Path, duration: float, cues: list[tuple[float, str]]) -> None:
    rng = np.random.default_rng(1818)  # the year Frankenstein was published
    total = round(RATE * (duration + 3.0))
    dry = np.zeros((total, 2), np.float32)

    def t_axis(seconds):
        return np.arange(max(1, round(seconds * RATE)), dtype=np.float64) / RATE

    def place(at, signal, level, pan=0.0):
        start = max(0, round(at * RATE))
        n = min(len(signal), total - start)
        if n > 0:
            dry[start:start + n, 0] += (signal[:n] * level * math.sqrt((1 - pan) / 2)).astype(np.float32)
            dry[start:start + n, 1] += (signal[:n] * level * math.sqrt((1 + pan) / 2)).astype(np.float32)

    def bandnoise(seconds, low, high, order=2):
        sos = butter(order, [low, high], btype="bandpass", fs=RATE, output="sos")
        return sosfilt(sos, rng.normal(size=max(1, round(seconds * RATE))))

    def lowpass(x, cutoff, order=2):
        return sosfilt(butter(order, cutoff, btype="lowpass", fs=RATE, output="sos"), x)

    def envelope(t, attack, release):
        end = t[-1] if len(t) else 0
        return np.minimum(1, t / max(attack, 1e-4)) * np.clip((end - t) / max(release, 1e-4), 0, 1)

    # ---- instruments ----
    def organ(note, seconds, brightness=1.0):
        """Pipe organ: 16', 8', 4', 2 2/3' and 2' ranks with chorus and a slow wind attack."""
        t = t_axis(seconds)
        f = freq(note)
        ranks = [(.5, .28), (1, 1.0), (2, .7 * brightness), (3, .32 * brightness), (4, .34 * brightness), (6, .1 * brightness)]
        x = np.zeros_like(t)
        for mult, amp in ranks:
            for detune in (-.0016, .0016):
                x += amp * np.sin(2 * np.pi * f * mult * (1 + detune) * t + rng.uniform(0, 6.28))
        wind = 1 + .012 * np.sin(2 * np.pi * 5.1 * t)
        return x * wind * envelope(t, .22, .45) / 6

    def cello(note, seconds, level=1.0):
        """Bowed string: band-limited saw with delayed vibrato and bow noise."""
        t = t_axis(seconds)
        f = freq(note)
        vib = 1 + .0045 * np.sin(2 * np.pi * 5.4 * t) * np.minimum(1, t / .35)
        phase = 2 * np.pi * f * np.cumsum(vib) / RATE
        x = sum(np.sin(k * phase) / k for k in range(1, 9))
        x = lowpass(x, 2600) + .04 * bandnoise(seconds, 900, 4200)
        return x * envelope(t, .09, .18) * level * .7

    def theremin(notes, at, beat):
        """Continuous sine with portamento between notes and a wide, slow vibrato."""
        sung = [(i, n) for i, n in enumerate(notes) if n is not None]
        if not sung:
            return
        seconds = len(notes) * beat
        t = t_axis(seconds)
        target = np.full(len(t), np.nan)
        for i, n in sung:
            a, b = round(i * beat * RATE), round((i + 1) * beat * RATE)
            target[a:b] = n
        # Glide: exponential smoothing of the pitch curve in semitones.
        pitch = np.copy(target)
        last = sung[0][1]
        alpha = 1 - math.exp(-1 / (.085 * RATE))
        gate = ~np.isnan(target)
        for k in range(len(pitch)):
            goal = target[k] if gate[k] else last
            last = last + (goal - last) * alpha
            pitch[k] = last
        hz = 440 * 2 ** ((pitch - 69) / 12) * (1 + .011 * np.sin(2 * np.pi * 5.6 * t))
        x = np.sin(2 * np.pi * np.cumsum(hz) / RATE)
        x += .18 * np.sin(2 * 2 * np.pi * np.cumsum(hz) / RATE)
        amp = lowpass(gate.astype(float), 6.0, order=1)
        place(at, x * amp, .15, .18)

    def timpani(note, at, level):
        t = t_axis(1.6)
        f = freq(note)
        body = np.sin(2 * np.pi * f * t * (1 + .03 * np.exp(-t * 8))) * np.exp(-t * 2.6)
        skin = bandnoise(1.6, 80, 900) * np.exp(-t * 28)
        place(at, (body + .45 * skin) * envelope(t, .004, .4), level, -.1)

    def heartbeat(at, level=1.0):
        for offset, gain in ((0, 1.0), (.23, .7)):
            t = t_axis(.32)
            thump = np.sin(2 * np.pi * (52 * t + 18 * (1 - np.exp(-t * 25)))) * np.exp(-t * 16)
            place(at + offset, lowpass(thump, 240) + bandnoise(.32, 200, 900) * np.exp(-t * 30) * .3, .42 * gain * level)

    def thunder(at, level=1.0):
        seconds = 4.5
        t = t_axis(seconds)
        crack = bandnoise(seconds, 1800, 9000) * np.exp(-t * 9)
        roll = lowpass(rng.normal(size=len(t)), 140, order=4) * 9
        swell = (1 - np.exp(-t * 3)) * np.exp(-t * .75) * (1 + .5 * np.sin(2 * np.pi * .9 * t) ** 2)
        place(at, crack * .35 + roll * swell, .5 * level, rng.uniform(-.4, .4))

    def tesla(at, seconds=.8, level=1.0):
        t = t_axis(seconds)
        buzz = np.sign(np.sin(2 * np.pi * 120 * t)) * .25 + np.sin(2 * np.pi * 240 * t) * .2
        crackle = bandnoise(seconds, 2500, 11000) * (rng.random(len(t)) > .992) * 6
        hiss = bandnoise(seconds, 1500, 8000) * (.5 + .5 * np.sin(2 * np.pi * 17 * t) ** 2)
        place(at, (buzz + crackle + hiss * .5) * np.exp(-t * 2.2) * envelope(t, .01, .1), .26 * level, .12)

    def bell(note, at, level):
        t = t_axis(3.0)
        f = freq(note)
        x = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d)
                for r, a, d in ((1, 1, 1.1), (2.0, .5, 1.6), (2.76, .35, 2.4), (5.4, .2, 4)))
        place(at, x, level, .3)

    # ---- form ----
    intro_end, build_end, climax_end = duration * .12, duration * .45, duration * .86
    bars = math.ceil(duration / (4 * BEAT))
    for bar in range(bars):
        at = bar * 4 * BEAT
        if at >= duration:
            break
        major = at >= climax_end
        chord = list(PROGRESSION[bar % len(PROGRESSION)])
        if major:  # Picardy turn: D major and G major, then hold D major.
            chord = [38, 50, 54, 57] if bar % 2 == 0 else [43, 50, 55, 59]
        if at < intro_end:
            place(at, organ(26, 4 * BEAT + .6, .6), .3)  # low D pedal
            place(at, organ(50, 4 * BEAT + .6, .8), .2)
            continue
        level = .55 if at < build_end else .8
        for i, note in enumerate(chord[1:]):
            place(at, organ(note, 4 * BEAT + .5, .7 if at < build_end else 1.0), level * .5, (-.45, 0, .45)[i])
        place(at, organ(chord[0] - 12, 4 * BEAT + .5, .5), level * .3)
        # Cello: eighth-note ostinato on root and fifth.
        for k in range(8):
            note = chord[0] + (0, 7, 12, 7)[k % 4]
            place(at + k * BEAT / 2, cello(note, BEAT / 2 * .95, .9 if k % 2 == 0 else .7), .16 * (1.2 if at >= build_end else 1), -.25)
        if at >= build_end:
            timpani(chord[0], at, .5)
            timpani(chord[0] + 7 - 12, at + 2 * BEAT, .32)
            if bar % 2 == 1:
                timpani(chord[0], at + 3.5 * BEAT, .22)
    # Heartbeat through the intro, quickening into the build.
    beat_at = .3
    while beat_at < build_end:
        heartbeat(beat_at, 1.0 if beat_at < intro_end else .55)
        beat_at += 1.05 if beat_at < intro_end else .78
    thunder(.05, 1.0)
    # Theremin: the motif enters with the experiment, then once more an octave up before the turn to major.
    theremin(MOTIF, build_end, BEAT)
    second = build_end + len(MOTIF) * BEAT
    if second + 8 * BEAT < climax_end:
        theremin([n + 12 if n else None for n in MOTIF[:16]], second, BEAT)
    bell(74, climax_end + .05, .22)
    bell(81, climax_end + .45, .16)

    for at, kind in cues:
        if kind == "paper":
            t = t_axis(.43)
            place(at, bandnoise(.43, 650, 7500) * np.sin(np.pi * t / .43) ** 2, .16, -.28)
        elif kind == "arc":
            tesla(at, .9, 1.0)
        elif kind == "switch":
            t = t_axis(.18)
            clank = bandnoise(.18, 300, 2400) * np.exp(-t * 30) + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40)
            place(at, clank, .5, -.05)
            tesla(at + .05, .35, .5)
        elif kind == "pass":
            for i, note in enumerate([62, 66, 69, 74]):  # D major arpeggio: it worked
                bell(note + 12, at + i * .09, .07)
        elif kind == "whoosh":
            t = t_axis(.8)
            place(at, bandnoise(.8, 180, 2200) * np.sin(np.pi * t / .8) ** 2, .17, .2)
        elif kind == "thunder":
            thunder(at, .8)
        elif kind == "heartbeat":
            heartbeat(at, 1.0)
        elif kind == "alive":
            thunder(at, 1.0)
            tesla(at, 1.4, 1.2)

    # ---- cathedral reverb and master ----
    ir_t = t_axis(2.8)
    ir = rng.normal(size=(len(ir_t), 2)) * np.exp(-ir_t * 2.3)[:, None]
    ir[:, 0] = lowpass(ir[:, 0], 5200)
    ir[:, 1] = lowpass(ir[:, 1], 5200)
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    wet = np.stack([fftconvolve(dry[:, c], ir[:, c])[:total] for c in range(2)], axis=1)
    mix = dry * .78 + wet.astype(np.float32) * .52
    samples = mix[:round(duration * RATE)]
    fade_in = np.linspace(0, 1, round(RATE * .25), dtype=np.float32)
    samples[:len(fade_in)] *= fade_in[:, None]
    fade = np.linspace(1, 0, round(RATE * 1.6), dtype=np.float32)
    samples[-len(fade):] *= fade[:, None]
    peak = float(np.max(np.abs(samples))) or 1.0
    samples = np.tanh(samples / peak * 1.4) / math.tanh(1.4)
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, RATE, len(samples), "NONE", "not compressed"))
        out.writeframes(np.round(samples * 30000).astype("<i2").tobytes())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Render a preview of the gothic score.")
    parser.add_argument("out", type=Path)
    parser.add_argument("--seconds", type=float, default=60)
    args = parser.parse_args()
    s = args.seconds
    score(args.out, s, [(.4, "arc"), (s * .2, "paper"), (s * .3, "switch"), (s * .5, "whoosh"),
                        (s * .7, "pass"), (s * .86, "alive")])
    print(f"wrote {args.out} ({s:.0f} s)")
