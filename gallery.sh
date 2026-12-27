#!/bin/sh
set -eu
export OPENBLAS_NUM_THREADS=1
pair() {
    dir=$1
    shift
    python animal.py "$@" "out/$dir"
    python animal.py "$@" --width 704 --silhouette --only movie "out/$dir"
}
if [ "${1:-}" != cats ]; then
    pair sheep sheep --wool .89
    pair lamb sheep --age .4 --seed 11 --dirty .17
    python animal.py sheep --herd --speed .91 out
    pair donkey donkey
fi
pair lion lion
pair lioness lion --female --seed 19
python - <<'PY'
from render import *
e=Engine()
for mode in ['pack','rider']:
    a=Animal('donkey',weight=185,load=mode)
    e.animal(a,.581,'angle','walk',1.22,w=1280,h=800,samples=7,quality=2).save('out/donkey/'+mode+'.jpg',quality=94)
a=Animal('lion',weight=184)
for g in ['roar','sit','low']:
    e.animal(a,3.65 if g=='sit' else 2.,'face' if g=='roar' else 'angle',g,1.14,w=1280,h=800,samples=7,quality=2).save('out/lion/'+g+'.jpg',quality=94)
PY
