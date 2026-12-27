"""Extract only the joint contract of the unaltered reference body."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'base'))
from rig import Body
w=Body()
d={'names':w.asset['rig']['jointNames'],'parents':w.asset['joint_parent'].tolist(),'bind':w.b.tolist()}
p=root/'skeleton.json'
if p.exists() and json.loads(p.read_text())!=d:raise ValueError('different rig')
p.write_text(json.dumps(d,indent=1)+'\n')
