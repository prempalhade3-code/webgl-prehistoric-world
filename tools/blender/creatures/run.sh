#!/bin/zsh
# run.sh ID STAGES...   (project root)   all = snap mesh retopo seam uv bake export9 lod export
# `snap` freezes the species files for this animal, so editing them during a long run is safe; without it the last snapshot is reused.
ID=$1; shift; PY=.cache/venv/bin/python; B=tools/blender/creatures; export SNAP=1; S=($@); [[ $1 == all ]] && S=(snap mesh retopo seam uv bake export9 lod export)
for s in $S; do case $s in
 snap) mkdir -p .cache/creatures/snap/$ID/species; cp $B/species/*.py .cache/creatures/snap/$ID/species/ ;;
 retopo|uv|lod) $PY tools/blend.py $B/bl_mesh.py --timeout 290 -- $ID $s | grep -E "bad|packed|decim|lod |Error|error" ;;
 bake0) $PY $B/build.py $ID bake --part 0 | tail -2 ;; bake1) $PY $B/build.py $ID bake --part 1 | tail -2 ;; bake) $PY $B/build.py $ID bake | tail -2 ;;
 export9) $PY $B/build.py $ID export --part 9 | grep -E "Err|glb" ;;
 *) $PY $B/build.py $ID $s | grep -v labels | cut -c1-240 ;; esac; [[ ${pipestatus[1]} -eq 0 ]] || { echo "FAILED at $s"; exit 1; }; done; echo "$ID done: $S"
