# audio.py spec.json out.wav : music bed + sfx + voice with ducking
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, lfilter, resample_poly
sp = json.load(open(sys.argv[1])); SR = 48000; T = sp['dur']; N = int(T * SR)
t = np.arange(N) / SR; rng = np.random.default_rng(7)
def lp(x, f): b, a = butter(2, f / (SR / 2)); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)
mus = np.zeros(N)
# drone: detuned low tones + slow swell
for f, a in [(55, .5), (55.4, .4), (82.4, .25), (110.2, .12)]:
    mus += a * np.sin(2 * np.pi * f * t + rng.random() * 6)
mus *= 0.5 + 0.5 * np.sin(2 * np.pi * t / 11) ** 2
mus += 0.25 * lp(rng.normal(0, 1, N), 300)
# fluorescent hum
mus += 0.05 * np.sin(2 * np.pi * 100 * t) + 0.02 * np.sign(np.sin(2 * np.pi * 50 * t))
# piano-ish notes (A minor, sparse)
notes = [220, 261.6, 329.6, 196, 246.9, 293.7, 174.6, 220]
for k, nt in enumerate(np.arange(1.0, T - 2, 3.2)):
    f = notes[k % len(notes)]; i0 = int(nt * SR); L = min(N - i0, int(3.5 * SR)); tt = np.arange(L) / SR
    env = np.exp(-tt * 1.3) * (1 - np.exp(-tt * 200))
    tone = sum(np.sin(2 * np.pi * f * h * tt) / h ** 1.5 for h in (1, 2, 3, 4)) * env
    mus[i0:i0 + L] += 0.35 * tone
mus = mus / np.abs(mus).max() * 0.22
sfx = np.zeros(N)
def add(x, at, g=1.0):
    i0 = int(at * SR); L = min(len(x), N - i0)
    if L > 0: sfx[i0:i0 + L] += g * x[:L]
def boom():
    tt = np.arange(int(2.5 * SR)) / SR; return np.sin(2 * np.pi * (45 + 30 * np.exp(-tt * 6)) * tt) * np.exp(-tt * 1.8) + 0.3 * lp(rng.normal(0, 1, len(tt)), 200) * np.exp(-tt * 3)
def step():
    tt = np.arange(int(0.18 * SR)) / SR; return bp(rng.normal(0, 1, len(tt)), 80, 900) * np.exp(-tt * 40)
def click():
    tt = np.arange(int(0.03 * SR)) / SR; return bp(rng.normal(0, 1, len(tt)), 1500, 6000) * np.exp(-tt * 300)
def buzz(d):
    tt = np.arange(int(d * SR)) / SR; g = (np.sin(tt * 53) + np.sin(tt * 31) > 0.3).astype(float)
    return (0.5 * np.sign(np.sin(2 * np.pi * 100 * tt)) + bp(rng.normal(0, 1, len(tt)), 2000, 5000)) * g * 0.4
def whoosh(d=1.2):
    tt = np.arange(int(d * SR)) / SR; return bp(rng.normal(0, 1, len(tt)), 300, 3000) * np.sin(np.pi * tt / d) ** 2
for e in sp.get('sfx', []):
    k = e['k']
    if k == 'boom': add(boom(), e['t'], e.get('g', 0.9))
    elif k == 'steps':
        for s in np.arange(e['t'], e['t1'], 0.53): add(step(), s, e.get('g', 0.5))
    elif k == 'type':
        for s in np.arange(e['t'], e['t1'], 1 / 22): add(click(), s + rng.random() * 0.01, e.get('g', 0.25))
    elif k == 'buzz': add(buzz(e['d']), e['t'], e.get('g', 0.5))
    elif k == 'whoosh': add(whoosh(), e['t'], e.get('g', 0.4))
voice = np.zeros(N)
for ent in sp['voice']:
    name, at = ent[0], ent[1]; isradio = len(ent) > 2 and ent[2] == 'radio'
    v, sr = sf.read(f'/tmp/v/{name}.wav'); v = v if v.ndim == 1 else v.mean(1)
    if sr != SR: v = resample_poly(v, SR, sr)
    v = v / np.abs(v).max() * 0.8
    if isradio:
        v = bp(v, 350, 3200); v = np.tanh(v * 4) * 0.5
        st = bp(rng.normal(0, 1, len(v) + SR), 1000, 6000) * 0.06
        pre = bp(rng.normal(0, 1, int(0.25 * SR)), 800, 7000) * 0.5 * np.linspace(1, 0.3, int(0.25 * SR))
        v = np.concatenate([pre, v]) + st[:len(v) + len(pre)]; at = at - 0.25
        v = v / np.abs(v).max() * 0.75
    i0 = int(at * SR); L = min(len(v), N - i0); voice[i0:i0 + L] += v[:L]
# ducking envelope
env = lp(np.abs(voice), 8); duck = 1 - 0.65 * np.clip(env / 0.05, 0, 1)
mix = (mus + 0.6 * sfx) * duck + voice
fade = np.ones(N); fl = int(0.4 * SR); fade[:fl] = np.linspace(0, 1, fl); fade[-int(1.5 * SR):] = np.linspace(1, 0, int(1.5 * SR))
mix = np.tanh(mix * fade * 1.1) * 0.9
sf.write(sys.argv[2], np.stack([mix, mix], 1), SR)
print('ok', T)
