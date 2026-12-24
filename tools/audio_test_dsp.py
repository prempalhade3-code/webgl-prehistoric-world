import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_dsp import *
for al in (-.6,-.3, -.15, -.05,.05, .15,.3):
    r=[]
    for be in np.linspace(-1.5, 1, 11):
        s = syrinx(N(.1), al, be, 24000)[N(.05):]; X = np.abs(np.fft.rfft((s-s.mean()) * np.hanning(len(s)), 1 << 16)); r.append(f'{be:.2f}:{np.argmax(X)*SR/65536:.0f}/{s.std():.2f}')
    print(al, ' '.join(r))
