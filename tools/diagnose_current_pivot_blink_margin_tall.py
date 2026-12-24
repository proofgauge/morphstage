"""Run exactly one tall +5/+3 gaze fixture of the pinned current-eye blink audit.

No change to coefficient, algorithm, source geometry, timing or thresholds.
Uses the preceding exact adapter and changes only its fixture declaration.
"""
from pathlib import Path
import hashlib

ROOT=Path(__file__).resolve().parents[1]


def main(argv=None, *, verified_margin_bytes=None):
    path=ROOT/"tools/diagnose_current_pivot_blink_margin.py"
    data=path.read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    if blob!="aa35e889cf85a4a3a00c770306fcd630a235c6da":
        raise ValueError("The historical fixed-fixture adapter must be byte-identical")
    source=data.decode("utf-8")
    changes=(
        ("fixed_fixture athletic, WINK138, amplitude1, explicit eye gaze 0/0",
         "fixed_fixture tall, WINK138, amplitude1, explicit eye gaze +5/+3"),
        ('"--asset-dir",str(args.asset_dir.resolve()),"--actor","athletic",',
         '"--asset-dir",str(args.asset_dir.resolve()),"--actor","tall",'),
        ('"--gaze-yaw","0","--gaze-flex","0"]',
         '"--gaze-yaw","5","--gaze-flex","3"]'),
    )
    for old,new in changes:
        if source.count(old)!=1:
            raise ValueError("Unexpected pinned fixture declaration")
        source=source.replace(old,new)
    ns={"__name__":"tall_fixed_fixture","__file__":str(path)}
    exec(compile(source,str(path),"exec"),ns)
    return ns["main"](argv,verified_margin_bytes=verified_margin_bytes)


if __name__=="__main__":
    main()
