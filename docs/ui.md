# ui (`src/ui`, `index.html`)

Plain DOM, CSS and canvas. No downloads: lettering, icons, beasts, hides, rock and map are all drawn by code.

| File | What |
|---|---|
| `index.js` | `ctx.ui`: state machine, screen stack, focus nav, pointer lock, gamepad |
| `hud.js` | vitals, compass, prompt, hotbar, reticle, cards, subtitles, toasts |
| `screens.js` | title, intro, pause, death, controls, credits, settings. `SHOTS` = title cameras |
| `panels.js`, `journal.js`, `map.js`, `photo.js` | the panels |
| `settings.js` | `ctx.settings`, saved in localStorage; `ACTIONS` = remappable keys |
| `paint/letters/beasts/icons.js` | the drawing kit. `gallery.html?show=beasts,letters,icons,marks,tex,map` (one at a time) |
| `texworker.js` | module worker: hide, rock, map |

**State.** `ui.state` is `menu, playing, paused` or `dead`; `ui.panel` names the open panel; gate player control on `playing`.
**API.** `ui.menu() begin(kind) play() pause() resume() leave() openPanel(name) closePanel() toast()`.
**Add a panel.** `ui.panels.name = (ui) => ({ el, update?, key?, close?, pauses?, live?, freeze? })`; mark focusable elements `data-nav`.
**URL.** `auto=1` plays at once; `only/fly/cam` skip the menu; `menu=1` forces the title; `hud=1` shows the HUD in bare modes.
**Events used.** Emits `game:start`, `settings`, `ui:open`. Listens to the survival events in `hud.js`.
**Saved with the life.** `survival.knowledge.map` (128x128 bits, base64) and `.marks`.
**CSS.** Everything is in `em`; `#ui` font-size follows the window. Keep resets inside `:where()` or they beat the classes.
