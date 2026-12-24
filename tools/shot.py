#!/usr/bin/env python3
"""Drive a page in the shared headless Chrome (real Metal GPU) and capture screenshots / JS results.

  .cache/venv/bin/python tools/shot.py PAGE [--out shots/x.png] [--w 1280] [--h 720] [--dpr 1]
        [--eval JS] [--do JS --out shots/a.png --do JS --out shots/b.png ...] [--settle 1.0] [--timeout 60] [--fps]

PAGE   path relative to project root e.g. "dev/terrain.html?x=1" (or a full http://localhost url).
The page must set window.__ready = true once it is worth looking at.
--do JS       run JS (may be async / return a promise), then settle. Repeatable, runs in the order given.
--out FILE    capture a PNG at that point in the order given. Repeatable.
--eval JS     evaluate and print JSON result. Repeatable, in order.
--settle S    seconds to wait after ready and after each --do (default 1.0)
--fps         measure rAF frame times for 3 s at the end (uncapped by vsync) and print avg/p95.
All console errors/warnings and exceptions are printed. Exit code 1 if there was an exception, console error or a timeout.
One shot runs at a time machine-wide (file lock); calls queue. Batch related --do/--out into one call, but keep the GPU hold under ~60 s so others get a turn.\nIf the queue is long, run the shot with run_in_background and keep coding meanwhile.
"""
import sys, os, json, base64, time, asyncio, fcntl, subprocess, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import websockets
PORT, SRV = 9333, 8420
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
def get(url, method='GET', t=3):
    return urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=t).read()
def up(url):
    try: get(url); return True
    except Exception: return False
def reap():
    # we hold the lock, so any other game page here was orphaned by a killed run: it would keep using the GPU for hours
    for t in json.loads(get(f'http://127.0.0.1:{PORT}/json/list')):
        if t['type'] == 'page' and 'localhost:8420' in t['url']:
            try: get(f'http://127.0.0.1:{PORT}/json/close/{t["id"]}')
            except Exception: pass
def ensure():
    if not up(f'http://127.0.0.1:{SRV}/tools/serve.py'):
        subprocess.Popen([sys.executable, os.path.join(ROOT, 'tools/serve.py'), str(SRV)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if not up(f'http://127.0.0.1:{PORT}/json/version'):
        subprocess.Popen([CHROME, '--headless=new', f'--remote-debugging-port={PORT}', f'--user-data-dir={ROOT}/.cache/chrome', '--no-first-run', '--no-default-browser-check',
            '--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--disable-gpu-vsync', '--disable-frame-rate-limit', '--disable-renderer-backgrounding', '--disable-background-timer-throttling',
            '--disable-backgrounding-occluded-windows', '--autoplay-policy=no-user-gesture-required', '--mute-audio', '--disable-extensions', '--disable-sync', '--disable-component-update', '--disable-background-networking', '--remote-allow-origins=*', 'about:blank'],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(80):
        if up(f'http://127.0.0.1:{PORT}/json/version') and up(f'http://127.0.0.1:{SRV}/tools/serve.py'): return
        time.sleep(0.15)
    raise SystemExit('could not start chrome/server')
async def run(a):
    page = a['page'] if a['page'].startswith('http') else f'http://localhost:{SRV}/{a["page"].lstrip("/")}'
    t = json.loads(get(f'http://127.0.0.1:{PORT}/json/new?about:blank', 'PUT')); bad = 0; n = 0; pend = {}
    async with websockets.connect(t['webSocketDebuggerUrl'], max_size=None, origin=None) as ws:
        async def reader():
            nonlocal bad
            seen = {}
            async for m in ws:
                m = json.loads(m)
                if 'id' in m:
                    f = pend.pop(m['id'], None)
                    if f and not f.done(): f.set_result(m)
                elif m['method'] == 'Runtime.consoleAPICalled':
                    p = m['params']; ty = p['type']; s = ' '.join(str(x.get('value', x.get('description', ''))) for x in p['args'])
                    if ty == 'error': bad += 1
                    k = (ty, s[:160]); seen[k] = seen.get(k, 0) + 1
                    if seen[k] == 1 and (ty in ('error', 'warning', 'assert') or a['verbose'] or s.startswith('[')): print(f'[{ty}] {s[:3000]}', flush=True)
                elif m['method'] == 'Runtime.exceptionThrown':
                    bad += 1; d = m['params']['exceptionDetails']; s = d.get('exception', {}).get('description') or d.get('text')
                    if seen.setdefault(s, 0) == 0: print(f"[exception] {s} @ {d.get('url','')}:{d.get('lineNumber',0)+1}", flush=True)
                    seen[s] += 1
                elif m['method'] == 'Network.responseReceived' and m['params']['response']['status'] >= 400 and 'favicon' not in m['params']['response']['url']:
                    print(f"[http {m['params']['response']['status']}] {m['params']['response']['url']}", flush=True)
                elif m['method'] == 'Inspector.targetCrashed': print('[CRASH] tab crashed', flush=True); bad += 1
        rt = asyncio.create_task(reader())
        async def c(method, **p):
            nonlocal n
            n += 1; f = asyncio.get_running_loop().create_future(); pend[n] = f
            await ws.send(json.dumps({'id': n, 'method': method, 'params': p}))
            return await asyncio.wait_for(f, a['timeout'])
        async def ev(js, wrap=True):
            r = await c('Runtime.evaluate', expression=f'(async()=>{{ {js if ("return" in js or ";" in js) else "return ("+js+")"} }})()' if wrap else js, awaitPromise=True, returnByValue=True)
            r = r.get('result', {})
            if 'exceptionDetails' in r:
                nonlocal bad
                bad += 1; print('[eval exception]', r['exceptionDetails'].get('exception', {}).get('description')); return None
            return r.get('result', {}).get('value')
        try:
            await c('Runtime.enable'); await c('Page.enable'); await c('Network.enable')
            await c('Emulation.setDeviceMetricsOverride', width=a['w'], height=a['h'], deviceScaleFactor=a['dpr'], mobile=False)
            t0 = time.time(); await c('Page.navigate', url=page); ok = False
            while time.time() - t0 < a['timeout']:
                if await ev('window.__ready === true'): ok = True; break
                if await ev('window.__failed || null'): break
                await asyncio.sleep(0.1)
            print(f"{'ready' if ok else 'NOT READY (timeout/failed)'} in {time.time()-t0:.1f}s", flush=True)
            if not ok: bad += 1
            await asyncio.sleep(a['settle'])
            for k, v in a['ops']:
                if k == 'do': await ev(v); await asyncio.sleep(a['settle'])
                elif k == 'eval': print('eval:', json.dumps(await ev(v)), flush=True)
                elif k == 'out':
                    r = await c('Page.captureScreenshot', format='png'); p = v if os.path.isabs(v) else os.path.join(ROOT, v); os.makedirs(os.path.dirname(p), exist_ok=True)
                    open(p, 'wb').write(base64.b64decode(r['result']['data'])); print('saved', v, flush=True)
            if a['fps']:
                print('fps:', json.dumps(await ev("""return await new Promise(res=>{const t=[];let l=performance.now(),s=l;const f=n=>{const x=performance.now();t.push(x-l);l=x;if(x-s<3000)requestAnimationFrame(f);else{t.shift();t.sort((a,b)=>a-b);const m=t.reduce((a,b)=>a+b,0)/t.length;res({avgMs:+m.toFixed(2),fps:+(1000/m).toFixed(1),p50:+t[t.length>>1].toFixed(2),p95:+t[Math.floor(t.length*.95)].toFixed(2),frames:t.length})}};requestAnimationFrame(f)})""")), flush=True)
        finally:
            try: get(f'http://127.0.0.1:{PORT}/json/close/{t["id"]}')
            except Exception: pass
            rt.cancel()
    return bad
def main():
    a = dict(page=None, w=1280, h=720, dpr=1, settle=1.0, timeout=60, fps=False, verbose=False, ops=[]); v = sys.argv[1:]; i = 0
    while i < len(v):
        k = v[i]
        if k in ('--w', '--h', '--settle', '--timeout', '--dpr'): a[k[2:]] = float(v[i+1]) if k in ('--settle', '--timeout', '--dpr') else int(v[i+1]); i += 2
        elif k in ('--do', '--eval', '--out'): a['ops'].append((k[2:], v[i+1])); i += 2
        elif k in ('--fps', '--verbose'): a[k[2:]] = True; i += 1
        elif k.startswith('--') : raise SystemExit(f'unknown {k}\n{__doc__}')
        else: a['page'] = k; i += 1
    if not a['page']: raise SystemExit(__doc__)
    os.makedirs(os.path.join(ROOT, '.cache'), exist_ok=True)
    with open(os.path.join(ROOT, '.cache/gpu.lock'), 'w') as lk:
        tq = time.time(); fcntl.flock(lk, fcntl.LOCK_EX); th = time.time(); ensure(); reap(); bad = asyncio.run(run(a)); q, h = th-tq, time.time()-th
        print(f'[queue] waited {q:.0f}s, held the GPU {h:.0f}s' + (' -- long hold: others are queueing, use fewer views / shorter --settle or split the run' if h > 70 else ''))
    if bad: print(f'** {bad} error(s)'); sys.exit(1)
main()
