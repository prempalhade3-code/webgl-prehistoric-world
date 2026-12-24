// Keyboard/mouse/gamepad state. Bindings are actions so UI can remap. Pointer lock is requested by the player/ui systems via input.lock().
const DEF = { forward: ['KeyW', 'ArrowUp'], back: ['KeyS', 'ArrowDown'], left: ['KeyA', 'ArrowLeft'], right: ['KeyD', 'ArrowRight'], jump: ['Space'], sprint: ['ShiftLeft'], crouch: ['KeyC', 'ControlLeft'], interact: ['KeyE'], attack: ['Mouse0'], aim: ['Mouse2'], view: ['KeyV'], inventory: ['Tab', 'KeyI'], craft: ['KeyB'], map: ['KeyM'], journal: ['KeyJ'], torch: ['KeyF'], pause: ['Escape'], sense: ['KeyQ'], drop: ['KeyG'], slot1: ['Digit1'], slot2: ['Digit2'], slot3: ['Digit3'], slot4: ['Digit4'], slot5: ['Digit5'], slot6: ['Digit6'], quality: ['F2'], perf: ['F3'] };
export class Input {
  constructor(el) {
    this.el = el; this.down = new Set(); this.pressedNow = new Set(); this.releasedNow = new Set(); this.dx = 0; this.dy = 0; this.wheel = 0; this.map = structuredClone(DEF); this.enabled = true; this.locked = false; this.sens = 1; this.pad = { x: 0, y: 0, lx: 0, ly: 0 };
    const dn = (c) => { if (!this.down.has(c)) this.pressedNow.add(c); this.down.add(c); }, up = (c) => { this.down.delete(c); this.releasedNow.add(c); };
    addEventListener('keydown', (e) => { if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return; if (['Tab', 'Space', 'F2', 'F3', 'ArrowUp', 'ArrowDown'].includes(e.code)) e.preventDefault(); if (!e.repeat) dn(e.code); });
    addEventListener('keyup', (e) => up(e.code)); addEventListener('blur', () => { for (const c of this.down) this.releasedNow.add(c); this.down.clear(); });
    el.addEventListener('mousedown', (e) => dn('Mouse' + e.button)); addEventListener('mouseup', (e) => up('Mouse' + e.button)); el.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousemove', (e) => { if (this.locked) { this.dx += e.movementX; this.dy += e.movementY; } }); el.addEventListener('wheel', (e) => { this.wheel += Math.sign(e.deltaY); e.preventDefault(); }, { passive: false });
    document.addEventListener('pointerlockchange', () => { this.locked = document.pointerLockElement === el; });
  }
  lock() { try { const p = this.el.requestPointerLock({ unadjustedMovement: true }); p?.catch?.(() => this.el.requestPointerLock()?.catch?.(() => { })); } catch { } }
  unlock() { document.exitPointerLock?.(); }
  held(a) { return this.enabled && (this.map[a] || []).some((c) => this.down.has(c)); }
  pressed(a, raw = false) { return (this.enabled || raw) && (this.map[a] || []).some((c) => this.pressedNow.has(c)); }
  released(a) { return (this.map[a] || []).some((c) => this.releasedNow.has(c)); }
  axis() { let x = (this.held('right') ? 1 : 0) - (this.held('left') ? 1 : 0), y = (this.held('forward') ? 1 : 0) - (this.held('back') ? 1 : 0); const g = navigator.getGamepads?.()[0]; if (g && this.enabled) { if (Math.hypot(g.axes[0], g.axes[1]) > .18) { x = g.axes[0]; y = -g.axes[1]; } if (Math.hypot(g.axes[2], g.axes[3]) > .14) { this.dx += g.axes[2] * 16; this.dy += g.axes[3] * 12; } } const l = Math.hypot(x, y); return l > 1 ? [x / l, y / l] : [x, y]; }
  /** test helper: simulate a key for ms */
  sim(code, ms = 100) { this.pressedNow.add(code); this.down.add(code); return new Promise((r) => setTimeout(() => { this.down.delete(code); this.releasedNow.add(code); r(); }, ms)); }
  endFrame() { this.pressedNow.clear(); this.releasedNow.clear(); this.dx = this.dy = this.wheel = 0; }
}
