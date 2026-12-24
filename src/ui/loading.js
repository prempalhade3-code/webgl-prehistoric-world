// Loading screen: a hand held to the rock while the pigment is blown around it. Progress is the real 'progress' event; every step blows more ochre.
import { HAND, placed, curve, PIG, rgba } from './paint.js';
import { rng } from '../core/util.js';
const P = new URLSearchParams(location.search), boot = document.getElementById('boot'), cv = boot?.querySelector('canvas');
const LINES = ['The rock is cold. Someone else’s hand would fit here.', 'Breathe out. The earth stays where the breath goes.', 'Far off, something heavy turns over in its sleep.', 'The river has been talking all night.', 'There is a word for this. No one has made it yet.', 'Hold still. It is nearly morning.'];
if (cv && !['only', 'auto', 'fly', 'cam'].some((k) => P.has(k))) {
  const g = cv.getContext('2d'), R = rng(9), S = 3.7, N = 5200, h = curve(placed(HAND.map(([a, b]) => [a - 47, b - 62]), 380, 400, S, -.1), true, 5), ln = boot.querySelector('.l'), bar = boot.querySelector('.b i'); let done = 0, want = .02, li = 0, t0 = performance.now();
  g.beginPath(); g.rect(0, 0, 760, 760); g.moveTo(h[0], h[1]); for (let i = 2; i < h.length; i += 2) g.lineTo(h[i], h[i + 1]); g.closePath(); g.clip('evenodd');
  const blow = (n) => { for (let i = 0; i < n; i++, done++) { const a = R() * 6.2832, d = (.4 + Math.abs(R.gauss()) * .27) * 78 * S, x = 380 + Math.cos(a) * d * .9, y = 392 + Math.sin(a) * d; if (done % 60 === 0) { const q = 60 + R() * 90, G = g.createRadialGradient(x, y, 0, x, y, q); G.addColorStop(0, rgba(PIG.red, .2)); G.addColorStop(1, rgba(PIG.red, 0)); g.fillStyle = G; g.fillRect(x - q, y - q, q * 2, q * 2); } g.globalAlpha = .15 + .6 * R(); g.fillStyle = R() < .3 ? PIG.ochre : PIG.red; g.beginPath(); g.arc(x, y, S * (.3 + R() * R() * 1.5), 0, 6.2832); g.fill(); g.globalAlpha = 1; } };
  const line = () => { ln.style.opacity = 0; setTimeout(() => { ln.textContent = LINES[li++ % LINES.length]; ln.style.opacity = 1; }, li ? 650 : 0); }; line(); const iv = setInterval(() => document.contains(boot) ? line() : clearInterval(iv), 4600);
  const hook = () => { if (window.game?.events) { window.game.events.on('progress', (t, f) => { if (f !== undefined) { want = Math.max(want, f); blow(Math.max(0, Math.round(want * N) - done)); } }); return; } want = Math.max(want, parseFloat(bar.style.width) / 100 || 0); requestAnimationFrame(hook); }; blow(120); hook();
  const tick = () => { if (!document.contains(boot)) return; blow(Math.min(60, Math.max(0, Math.round(Math.min(1, want + (performance.now() - t0) / 9e5) * N) - done))); requestAnimationFrame(tick); }; tick();
}
