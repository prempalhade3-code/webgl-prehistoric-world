// Tiny DOM helpers shared by every screen.
import { lettering } from './letters.js';
import { mark } from './icons.js';
import { PIG } from './paint.js';
export const DPR = Math.min(2, Math.max(1, globalThis.devicePixelRatio || 1));
export const h = (t, p = {}, ...c) => { const [tag, ...cls] = t.split('.'), e = document.createElement(tag || 'div'); if (cls.length) e.className = cls.join(' '); for (const k in p) { const v = p[k]; if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (v === true) e.setAttribute(k, ''); else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v); } for (const x of c.flat()) if (x !== null && x !== undefined && x !== false) e.append(x); return e; };
export const fill = (e, ...c) => { e.replaceChildren(...c.flat().filter((x) => x !== null && x !== undefined && x !== false)); return e; };
export const UIU = { fs: 16 };   // current font size in px, set by the UI on resize
export const letter = (text, em = 2, o = {}) => lettering(text, { size: em * UIU.fs, dpr: DPR, seed: 3 + text.length * 7, ...o });
export const glyph = (id, em = 2, color = PIG.clay, o) => { const c = mark(id, Math.round(em * UIU.fs * DPR), color, o); c.style.width = c.style.height = em + 'em'; return c; };
export const keycap = (name) => { if (name.length > 2) return h('span.key.w', {}, h('span', {}, name)); const k = h('span.key', {}, glyph('place', 2.5, PIG.clay), h('span', {}, name)); k.firstChild.style.transform = 'scale(1.62)'; return k; };
/** painted text button with an ochre finger-dab when chosen */
export const opt = (text, fn, { em = 1.12, small, disabled } = {}) => { const b = h('button.opt', { 'data-nav': true, 'aria-label': text, disabled, onclick: fn, onmouseenter: (e) => e.currentTarget.focus({ preventScroll: true }) }, letter(text, em, { w: .135, track: .24, halo: .7 }), small && h('small.sh', {}, small)), d = glyph('dab', 1.25, PIG.ochre); d.className = 'dab'; b.prepend(d); return b; };
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
