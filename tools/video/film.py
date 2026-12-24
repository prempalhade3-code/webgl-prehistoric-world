#!/usr/bin/env python3
"""Render trailer shots (dev/film.js) from the real game.
  film.py scout [shot ...]        3 stills per shot at 960x540 -> shots/film/scout_<shot>_<k>.jpg
  film.py render [shot ...]       every frame at 3840x2160 -> video/clips/<shot>.mp4 (finished clips are kept unless named)"""
import sys, os, json, base64, time, asyncio, fcntl, subprocess, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.argv, ARG = [sys.argv[0], 'about:blank'], sys.argv[1:]
src = open(os.path.join(ROOT, 'tools/shot.py')).read().rsplit('\nmain()', 1)[0]; G = {'__file__': os.path.join(ROOT, 'tools/shot.py'), '__name__': 'shot'}; exec(compile(src, 'shot.py', 'exec'), G)
import websockets
async def session(scout, names):
    W, H = (960, 540) if scout else (3840, 2160); t = json.loads(G['get'](f"http://127.0.0.1:{G['PORT']}/json/new?about:blank", 'PUT')); pend = {}; n = 0; out = 'shots/film' if scout else 'video/clips'; os.makedirs(os.path.join(ROOT, out), exist_ok=True)
    async with websockets.connect(t['webSocketDebuggerUrl'], max_size=None, origin=None) as ws:
        async def rd():
            async for m in ws:
                m = json.loads(m)
                if 'id' in m and m['id'] in pend: pend.pop(m['id']).set_result(m)
                elif m.get('method') == 'Runtime.exceptionThrown': print('[exc]', m['params']['exceptionDetails'].get('exception', {}).get('description', '')[:300], flush=True)
                elif m.get('method') == 'Runtime.consoleAPICalled' and m['params']['type'] == 'error': print('[err]', str(m['params']['args'][0].get('value') or m['params']['args'][0].get('description'))[:200], str(m['params']['args'][-1].get('value', ''))[:300], flush=True)
        r = asyncio.create_task(rd())
        async def c(m, **p):
            nonlocal n
            n += 1; f = asyncio.get_running_loop().create_future(); pend[n] = f; await ws.send(json.dumps({'id': n, 'method': m, 'params': p})); return await asyncio.wait_for(f, 120)
        async def ev(js):
            q = (await c('Runtime.evaluate', expression=f'(async()=>{{{js}}})()', awaitPromise=True, returnByValue=True))['result']
            if 'exceptionDetails' in q: raise RuntimeError(q['exceptionDetails'].get('exception', {}).get('description'))
            return q['result'].get('value')
        try:
            await c('Runtime.enable'); await c('Page.enable'); await c('Emulation.setDeviceMetricsOverride', width=W, height=H, deviceScaleFactor=1, mobile=False)
            async def load():   # a fresh page for every shot: teleporting between shots can leave the survivor's rig in a bad state
                await c('Page.navigate', url=f"http://localhost:{G['SRV']}/index.html?auto=1&skip=audio,ui,ecosystem&dynres=0&q=ultra&t=9")
                for _ in range(600):
                    if await ev('return window.__ready===true'): break
                    await asyncio.sleep(.15)
                mp = '9' if scout else '4.2'
                await ev(f"const q=game.quality;q.over['render.outMP']=9;q.over['render.maxMP']={mp};q.over['render.scale']=1;game.events.emit('quality',q);window.F=await import('/dev/film.js');return 1")
            await load(); allv = [k for k, _ in await ev('return F.list')]; first = True
            for s in allv:
                if names and s not in names: continue
                path = os.path.join(ROOT, out, f'{s}.mp4')
                if not scout and not names and os.path.exists(path): continue
                t0 = time.time()
                for _ in range(3):
                    if not first: await load()
                    first = False; await ev(f"await F.begin('{s}');return 1"); info = await ev(f"return await F.begin('{s}')")
                    if await ev('return Number.isFinite(game.player.eye.y)'): break
                    print('rig broke, reloading', s, flush=True)
                N = info['n']; ff = None
                if not scout: ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'mjpeg', '-framerate', '60', '-i', '-', '-c:v', 'h264_videotoolbox', '-b:v', '130M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', path + '.part.mp4'], stdin=subprocess.PIPE)
                keep = {1, N // 2, N - 2}; last = None; k = 0
                for i in range(N):
                    last = await ev('return F.frame()')
                    if scout and i not in keep: continue
                    im = base64.b64decode((await c('Page.captureScreenshot', format='jpeg', quality=88 if scout else 96, optimizeForSpeed=True))['result']['data'])
                    if scout: open(os.path.join(ROOT, out, f'scout_{s}_{k}.jpg'), 'wb').write(im); k += 1
                    else: ff.stdin.write(im)
                evs = await ev('return F.events?.() || []'); json.dump(evs, open(os.path.join(ROOT, 'shots/film', f'ev_{s}.json'), 'w'))
                if ff: ff.stdin.close(); ff.wait(); os.replace(path + '.part.mp4', path)
                print(s, f'{time.time()-t0:.0f}s', json.dumps(info), json.dumps(last)[:260], flush=True)
        finally:
            try: G['get'](f"http://127.0.0.1:{G['PORT']}/json/close/{t['id']}")
            except Exception: pass
            r.cancel()
with open(os.path.join(ROOT, '.cache/gpu.lock'), 'w') as lk:
    fcntl.flock(lk, fcntl.LOCK_EX); G['ensure'](); G['reap'](); asyncio.run(session(ARG[0] == 'scout', ARG[1:]))
