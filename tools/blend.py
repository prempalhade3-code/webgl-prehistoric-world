#!/usr/bin/env python3
"""Run a Blender script headless, one at a time machine-wide (lock) so parallel work cannot exhaust 8 GB of RAM.
  python3 tools/blend.py tools/blender/thing.py [--timeout 300] [-- script args]
Prints script stdout minus Blender chatter. Exit code != 0 on a Python exception."""
import sys, os, fcntl, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:]; extra = []
if '--' in a: i = a.index('--'); extra = a[i+1:]; a = a[:i]
to = 300
if '--timeout' in a: i = a.index('--timeout'); to = int(a[i+1]); del a[i:i+2]
if not a: raise SystemExit(__doc__)
os.makedirs(f'{ROOT}/.cache', exist_ok=True)
with open(f'{ROOT}/.cache/blender.lock', 'w') as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    try: p = subprocess.run(['blender', '-b', '--factory-startup', '-noaudio', '-t', '6', '--python-exit-code', '3', '-P', a[0], '--', *extra], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=to); out, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired as e: out, rc = (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or ''), 124; print(f'TIMEOUT after {to}s')
skip = ('Blender ', 'Fra:', 'Saved:', 'Time:', ' Time:', 'Read blend', 'INFO', 'Blender quit', '\tbuild')
L = [l for l in out.splitlines() if l.strip() and not l.startswith(skip) and '| Sample ' not in l and '| Rendering' not in l and '| Path Tracing' not in l]; print('\n'.join(L[-160:])); sys.exit(rc)
