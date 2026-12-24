// Dev helpers for contact sheets: import('/src/player/dev.js').then(m => m.strip(game, {...}))
export function side(game, deg = 90, dist = 2.6, h = 1.0, fov = 34, th = .9) { // camera fixed relative to the body: deg 0 = front, 90 = character's right side, 180 = back
  const p = game.player, c = game.camera; p.cam.fixed = (cam) => { const a = p.ctl.heading - deg * Math.PI / 180, R = p.anim.R; cam.position.set(R.x + Math.sin(a) * dist, R.y + h, R.z + Math.cos(a) * dist); cam.up.set(0, 1, 0); cam.lookAt(R.x, R.y + th, R.z); p.cam.fov = fov; p.fade = 1; }; void c;
}
/** run steps and tile n captures of the canvas into one image shown full-screen on the page, so one screenshot = one contact sheet */
export async function strip(game, { n = 8, cols = 8, every = 4, dt = 1 / 60, w = 240, h = 400, pre = 0, each = null, label = null }) {
  game.debug.frozen = true; const cv = game.canvas, rows = Math.ceil(n / cols), S = document.createElement('canvas'); S.width = w * cols; S.height = h * rows; const x = S.getContext('2d'); if (pre) game.debug.advance(pre, dt);
  for (let i = 0; i < n; i++) { for (let k = 0; k < every; k++) { each?.(i, k); game.step(performance.now(), dt); } const a = w / h, sw = Math.min(cv.width, cv.height * a), sh = sw / a; x.drawImage(cv, (cv.width - sw) / 2, (cv.height - sh) / 2, sw, sh, (i % cols) * w, Math.floor(i / cols) * h, w, h); if (label) { x.fillStyle = '#fff'; x.font = '12px monospace'; x.fillText(label(i), (i % cols) * w + 4, Math.floor(i / cols) * h + 13); } }
  document.querySelectorAll('.strip').forEach((e) => e.remove()); S.className = 'strip'; S.style.cssText = `position:fixed;left:0;top:0;z-index:999;width:${S.width}px;height:${S.height}px`; document.body.append(S); return [S.width, S.height];
}
export const hide = () => document.querySelectorAll('.strip').forEach((e) => e.remove());
