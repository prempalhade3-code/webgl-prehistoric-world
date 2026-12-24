# audio
All sound is synthesised by our code. No samples. it was checked by spectrogram, level, pitch and graph probes only.

**Pipeline** `tools/audio_all.sh "voices tyrant raptor" "ambience surf,fire" "foley foot,beast,foley,water,ui" "music flute,drums,drone"` renders to `.cache/audio/*.npz`, then `tools/audio_pack.py [bank prefixes]` encodes AAC to `assets/audio/*.m4a` + `audio.json`, decodes again and prints level, peak, DC, size. `tools/audio_sheet.py out.png bank:cue,...` draws spectrograms. `audio_voices.py tyrant roar` re-renders only those cues.
- `audio_dsp.py`: glottal source (jitter, shimmer, subharmonics, chaos), Kelly-Lochbaum tract, syrinx ODE, modal banks, bubbles, grains.
- Voices `audio_voices.py` (tyrant), `audio_voices2.py` (the rest). Thunder is a sum of N-waves from a tortuous channel plus a synthetic crack.
- Banks: `v_` voices, `s_` one-shots, `b_` circular beds, `m_` music. Cue `roar0..n` = variations. Each file starts with a sync burst so decoder priming does not matter.

**Runtime** `src/audio/`: `index.js` (API, sound names `S`, species table `K`, events, heart/breath/swim), `engine.js` (buses, lazy banks, voices, occlusion, reverb), `ambience.js` (beds, rivers, falls, one-shots, distant calls), `music.js`.
- `play(name, {pos, gain, rate, ref, loop, delay, fade})` -> `{stop(fade), setGain(v)}` or null. `ref` = metres at which the level is nominal. Loops with `pos` follow the object passed in. `'bank/cue'` also works as a name.
- `vocal(creature, type)`, `setMaster(v)`, `setBus('music'|'effects'|'ambience', v)`, `unlock()` (call in a gesture), `stats()`.
- Silent until the first gesture; banks load on demand, two at a time. Decoded memory is evicted above 100 MB (least recently used, idle only).
- 38 voices, 8 HRTF; sources beyond 60 m arrive late (343 m/s); terrain rays limited to 2 per frame.
- A tyrant uses the `king` roar and the king score if `c.king`, `c.isKing`, `c.brain.king` or `scale > 1.12`.
