#!/bin/zsh
# render groups one after another at low priority: audio_all.sh "voices tyrant raptor" "ambience river,stream" ...
cd "$(dirname "$0")/.."; export NUMBA_CACHE_DIR="$PWD/.cache/numba" PYTHONPYCACHEPREFIX="$PWD/.cache/pyc" NUMBA_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=2
for a in "$@"; do set -- ${=a}; m=$1; shift; for x in "$@"; do nice -n 5 .cache/venv/bin/python tools/audio_$m.py $x 2>&1 | tail -${TAIL:-1}; done; done
