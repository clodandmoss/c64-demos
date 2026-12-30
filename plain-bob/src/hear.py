# Analyse a recording: level per 4 bars and channel, and a spectrogram picture.

"""Listen with numbers: level per 4 bars, spectrum of single bells, picture of the whole"""
import sys, wave, numpy as np
from PIL import Image
f = sys.argv[1]; w = wave.open(f); n = w.getnchannels(); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, n) / 32768
fr = 19656 / 985248
bar = 96 * fr
print(f, n, sr, len(a) / sr)
for i in range(0, 82, 4):
    s = a[int(i * bar * sr):int((i + 4) * bar * sr)]
    if len(s): print('%2d: rms %s peak %s' % (i, ' '.join('%6.1f' % (20 * np.log10(np.sqrt((s[:, c] ** 2).mean()) + 1e-9)) for c in range(n)), ' '.join('%.2f' % abs(s[:, c]).max() for c in range(n))), end='  ' if i % 8 == 0 else '\n')
m = a.mean(1); N = 4096; H = 1024; S = np.abs(np.lib.stride_tricks.sliding_window_view(m, N)[::H] * np.hanning(N)); S = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(m, N)[::H] * np.hanning(N), axis=1))
fq = np.geomspace(40, 8000, 400); ix = (fq * N / sr).astype(int); P = 20 * np.log10(S[:, ix] + 1e-6); P = np.clip((P - P.max() + 75) / 75, 0, 1)
im = Image.fromarray((P.T[::-1] * 255).astype(np.uint8)); im.resize((1800, 400)).save(f.replace('.wav', '.png'))
