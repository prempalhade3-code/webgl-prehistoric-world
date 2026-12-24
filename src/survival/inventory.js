// The pack: stacks with weight, durability and freshness. Entries are {uid,id,n,dur?,fresh?}; fresh = game hours left before spoiling.
import { ITEMS } from './items.js';
let UID = 1;
export class Inventory {
  constructor(s) { this.s = s; this.list = []; this.softMax = 30; this.hardMax = 46; }
  get weight() { let w = 0; for (const e of this.list) w += ITEMS[e.id].w * e.n; return w; }
  get maxWeight() { return this.softMax + 2 * this.s.skill('endurance'); }
  /** 0 = light .. 1 = at the limit .. >1 overloaded (no sprint) */
  get load() { return this.weight / this.maxWeight; }
  count(id) { let n = 0; for (const e of this.list) if (e.id === id) n += e.n; return n; }
  /** 'a|b' alternatives: returns the first alternative with at least n, or null */
  pick(ids, n = 1) { for (const id of ids.split('|')) if (this.count(id) >= n) return id; return null; }
  find(k) { return typeof k === 'number' ? this.list.find((e) => e.uid === k) : this.list.filter((e) => e.id === k).sort((a, b) => (a.dur ?? 1e9) - (b.dur ?? 1e9) || (a.fresh ?? 1e9) - (b.fresh ?? 1e9))[0]; }
  /** adds up to the weight limit, returns how many were taken */
  add(id, n = 1, o = {}) {
    const d = ITEMS[id]; if (!d) { console.warn('[survival] unknown item', id); return 0; }
    let took = 0; const room = Math.max(0, this.hardMax - this.weight); if (!o.force) n = Math.min(n, Math.max(0, Math.floor(room / d.w + 1e-6)));
    while (n > 0) {
      let e = d.dur || o.dur ? null : this.list.find((x) => x.id === id && x.n < d.stack); if (!e) { e = { uid: UID++, id, n: 0 }; if (d.dur) e.dur = o.dur ?? d.dur; if (d.spoil) e.fresh = o.fresh ?? d.spoil[0]; this.list.push(e); }
      const k = Math.min(n, d.stack - e.n); if (d.spoil && e.n) e.fresh = (e.fresh * e.n + (o.fresh ?? d.spoil[0]) * k) / (e.n + k); e.n += k; n -= k; took += k;
    }
    if (took) { this.s.seen(id); this.s.dirty(); if (!o.quiet) this.s.emit('item:add', id, took); } return took;
  }
  remove(k, n = 1) { const all = n; while (n > 0) { const e = this.find(k); if (!e) break; const q = Math.min(n, e.n); e.n -= q; n -= q; if (e.n <= 0) this.list.splice(this.list.indexOf(e), 1); } this.s.dirty(); return all - n; }
  /** wear a durable item; returns true if it broke */
  wear(e, k = 1) { if (!e || e.dur === undefined) return false; e.dur -= k; this.s.dirty(); if (e.dur > 0) return false; const i = this.list.indexOf(e); if (i >= 0) this.list.splice(i, 1); this.s.emit('item:break', e.id); this.s.toast(`Your ${ITEMS[e.id].name.toLowerCase()} breaks`, 'bad'); this.s.sfx('break'); return true; }
  /** best carried tool strength for a job: {cut:2} style query */
  tool(kind) { let b = null, v = 0; for (const e of this.list) { const t = ITEMS[e.id].tool?.[kind] || 0; if (t > v) { v = t; b = e; } } return b ? { e: b, v } : null; }
  /** spoilage; h = game hours elapsed */
  age(h) { for (let i = this.list.length - 1; i >= 0; i--) { const e = this.list[i], d = ITEMS[e.id]; if (e.fresh === undefined) continue; e.fresh -= h; if (e.fresh <= 0) { const n = e.n; this.list.splice(i, 1); this.s.dirty(); if (d.spoil[1]) this.add(d.spoil[1], n, { quiet: true, force: true }); this.s.toast(`${d.name} has gone bad`, 'bad'); } } }
  scent() { let v = 0; for (const e of this.list) v += (ITEMS[e.id].scent || 0) * e.n; return Math.min(1, v / 10); }
  save() { return this.list.map((e) => [e.id, e.n, e.dur ?? null, e.fresh ?? null]); }
  load(a) { this.list.length = 0; for (const [id, n, dur, fresh] of a || []) if (ITEMS[id]) this.list.push({ uid: UID++, id, n, ...(dur != null ? { dur } : {}), ...(fresh != null ? { fresh } : {}) }); this.s.dirty(); }
}
