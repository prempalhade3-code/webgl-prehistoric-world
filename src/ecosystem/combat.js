// Damage, wounds and the contact test for attacks. Attack contact comes from the creature runtime ('creature:hit' at the contact
// frame); an attack only hurts what is really inside its reach at that instant, so side-stepping, rolling away or a tree works.
import * as THREE from 'three';
import { clamp, angDiff } from '../core/util.js';
import { PART, partIndex } from './species.js';
const _v = new THREE.Vector3(), _d = new THREE.Vector3();
export const indOf = (c) => c?.brain?.ind || (c?.S && c.g !== undefined ? c : c?.ind) || null;
/** which body part a world point belongs to: nearest hit sphere of the rig, else body proportions */
export function partAt(c, i, p) {
  const H = c?.spec?.hit; if (H && c.root?.getObjectByName) { const B = c._hitBones ||= H.map((h) => c.root.getObjectByName(h.bone)); let b = 'body', bd = 1e9; H.forEach((h, k) => { if (!B[k]) return; B[k].getWorldPosition(_v); const d = _v.distanceTo(p) - h.r * i.size; if (d < bd) { bd = d; b = h.part; } }); if (bd < 1e8) return b; }
  const s = Math.sin(i.yaw), k = Math.cos(i.yaw), l = ((p.x - i.x) * s + (p.z - i.z) * k) / (i.S.len * i.size), y = (p.y - i.y) / (i.S.hip * i.size); return l > .26 ? 'head' : l < -.26 ? 'tail' : y < .55 ? 'leg' : 'body';
}
export function applyDamage(eco, c, amount, info = {}) {
  const i = indOf(c), out = { dealt: 0, part: info.part || 'body', killed: false }; if (!i || i.dead || i.isPlayer || !(amount > 0)) return out; const b = i.b, by = info.source === 'player' || info.source?.isPlayer ? eco.player : indOf(info.source);
  if (!info.part && info.point) out.part = partAt(c, i, info.point); let k = PART[i.sp][partIndex[out.part] ?? 1]; if (b && (b.name === 'sleep' || (by?.isPlayer && b.aw < .3))) k *= 1.6; /* surprise */ const n = out.dealt = amount * k; i.hp -= n; const f = n / i.maxHp; i.fear = clamp(i.fear + f * 1.5);
  const kind = info.kind || 'hit', sharp = !/club|stone|blunt|punch|fire|stomp|tail/.test(kind); if (sharp) i.bleed = Math.min(i.maxHp * .02 + 2, i.bleed + (info.bleed ?? n * .035)); if (/fire|burn/.test(kind)) i.fear = 1; if (out.part === 'leg') i.limp = clamp(i.limp + f * 1.8, 0, .75); else if (f > .25) i.limp = clamp(i.limp + f * .4, 0, .6);
  i.lastHit = by?.isPlayer ? 'player' : 'animal'; i.lastHitG = by?.g || null; i.lastHurt = eco.t; eco.scentAdd(i.x, i.z, 'blood', .3 + f); eco.ctx.events.emit('creature:hurt', i.c, n, out.part, info.point || null, kind);
  if (i.hp <= 0) { out.killed = true; out.carcass = eco.pop.kill(i, by?.isPlayer ? 'player' : 'predation', by?.g || null); if (by?.isPlayer) { eco.director.onPlayerKill(i); for (const o of i.g.inds) if (o.b) o.b.witness(by, i); } return out; }
  if (b) b.hurt(by, n, f, info); else if (i.g) eco.pop.alarm(i.g, by?.x ?? i.x + 1, by?.z ?? i.z, 25); return out;
}
/** distance from a point to a target's body (player capsule or animal ellipse) */
export function bodyDist(T, x, y, z) {
  if (T.isPlayer) { const dy = y < T.y ? T.y - y : y > T.y + 1.8 ? y - T.y - 1.8 : 0; return Math.max(0, Math.hypot(T.x - x, T.z - z, dy) - T.r); }
  const s = Math.sin(T.yaw), k = Math.cos(T.yaw), h = T.S.len * T.size * .3, q = clamp((x - T.x) * s + (z - T.z) * k, -h, h); return Math.max(0, Math.hypot(T.x + s * q - x, T.z + k * q - z) - T.r * .8);
}
/** flat gap between an animal's body and a target */
export const gap = (i, T) => Math.max(0, Math.hypot(T.x - i.x, T.z - i.z) - i.r - T.r);
export function onHit(eco, c, p, act) {
  const b = c?.brain, i = b?.ind; if (!i || i.dead) return; const A = b.atk; if (!A || A.done) return; A.done = true; const a = A.a, k = i.size, s = Math.sin(c.yaw), co = Math.cos(c.yaw), dirY = c.yaw; const tail = a.arc > 1;
  const test = (T) => {
    if (T.dead) return false; if (T.isPlayer && (!T.present || T.cave && i.S.r > .8 && T.shelter > .5)) return false;
    if (tail) { const dx = T.x - i.x, dz = T.z - i.z, d = Math.hypot(dx, dz) - T.r; if (d > i.S.len * .5 * k + a.reach * .35) return false; if (T.isPlayer && T.y > c.pos.y + i.S.hip * k * 1.1) return false; return Math.abs(angDiff(Math.atan2(dx, dz), dirY + Math.PI)) < 1.25; }
    let x, y, z; if (a.act === 'stomp') { x = c.pos.x + s * a.fwd * k; z = c.pos.z + co * a.fwd * k; y = c.pos.y + .5; } else if (p && p.x !== undefined) { x = p.x; y = p.y; z = p.z; } else { x = c.pos.x + s * a.fwd * k; z = c.pos.z + co * a.fwd * k; y = T.y + .8; }
    const R = (a.act === 'stomp' ? 2.7 : a.act === 'charge' ? 1.7 : i.sp === 'tyrant' ? 1.45 : i.sp === 'riverjaw' ? 1.5 : .8) * Math.max(.5, k); return bodyDist(T, x, y, z) <= R;
  };
  let any = false; const hit = (T) => {
    any = true; const dx = T.x - i.x, dz = T.z - i.z, l = Math.hypot(dx, dz) || 1; if (T.isPlayer) { const n = a.pdmg * Math.pow(k, 1.2) * eco.director.mercy(); _d.set(dx / l, .25, dz / l); eco.ctx.player?.damage?.(n, { source: c, kind: a.kind, dir: _d.clone(), species: i.sp }); eco.director.onPlayerHurt(n, i); eco.ctx.pipeline?.shake?.(clamp(n / 60, .15, 1)); }
    else { _v.set(T.x, T.y + T.S.hip * T.size * .8, T.z); applyDamage(eco, T.c || T, a.dmg * Math.pow(k, 1.5), { source: c, kind: a.kind, bleed: a.bleed || 0, part: 'body', point: _v }); }
  };
  if (test(A.T)) hit(A.T); if (tail || a.act === 'stomp' || a.act === 'charge') { const P = eco.player; if (P.present && A.T !== P && test(P)) hit(P); for (const o of eco.brains) if (o !== b && o.ind !== A.T && o.ind.g !== i.g && test(o.ind)) hit(o.ind); }
  A.hit = any; if (act === 'stomp' || a.act === 'stomp') eco.noise(i.x, i.z, 1.1, c);
}
