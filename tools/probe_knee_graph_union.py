"""Single follow-up to the whole-graph necessary reach calculation.

The only changed choice relative to ebdc is the permitted vertex domain:
old one-ring union the analytically necessary release set. No additional
dilation, support-plane change, edge allowance, physics or drawing.
"""
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
import argparse,io,json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import measure_knee_material_graph as g
import probe_knee_constraint_feasibility as q
import diagnose_knee_hem as m
d=m.d

def one_domain(e,asset):
    buf=io.StringIO()
    with redirect_stdout(buf):reach=g.measure(e,asset)
    assert reach["forced_waist_count"]==0 and reach["forced_hem_count"]==0
    src=m.extract_layer(e,"chiton_lower")
    tri=src["indices"].reshape(-1,3)
    knee=e["body"][m.knee_material(asset)["right"][0]]
    original=q.affected_patch(src["posed"],tri,knee)
    active=np.unique(np.r_[original[0],reach["forced_row_ids"]])
    # Connected material chart only. If the minimum release union is
    # disconnected, stop rather than silently expand it again.
    edges=np.unique(np.sort(np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]]),axis=1),axis=0)
    active_set=set(active.tolist())
    adj={int(k):set() for k in active}
    for i,j in edges:
        if i in active_set and j in active_set:
            adj[int(i)].add(int(j));adj[int(j)].add(int(i))
    visited={int(active[0])};pending=list(visited)
    while pending:
        i=pending.pop()
        for j in adj[i]-visited:visited.add(j);pending.append(j)
    if visited!=active_set:
        raise SystemExit("HOLD: required union is disconnected; no extra patch added")
    assert not active_set.intersection(reach["waist_fixed_ids"])
    assert not active_set.intersection(reach["hem_open_ids"])
    # 35 is the proved exact union for the fixed actual case; no repeated
    # tuning of this input or region.
    assert len(active)==reach["original_patch_union_required_count"]==35
    print(json.dumps(dict(domain="old_19_union_required_28",free_rows=len(active),
                          added_rows=len(active)-len(original[0]),material_rows=len(src["posed"]),
                          connected=True,fixed_waist_rows=len(reach["waist_fixed_ids"]),
                          fixed_hem_rows=len(reach["hem_open_ids"]),ids=active.tolist())),flush=True)
    compute=q.affected_patch
    def expanded(v,T,K):
        old_rows,_,targets,near,cross=compute(v,T,K)
        np.testing.assert_array_equal(old_rows,original[0])
        np.testing.assert_array_equal(targets,original[2])
        assert near==original[3] and cross==original[4]
        return active,np.isin(T,active).any(1),targets,near,cross
    # Same exact solve and same all-surface post-check; the domain is the
    # only edited input. The rejected one-ring result remains untouched.
    with patch.object(q,"affected_patch",expanded):
        return q.solve(e,asset)

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    a=d.load_gnm_asset()
    if not a["joint_morphs"]:raise SystemExit("Verified pack required")
    m.use_diagnostic_acceleration()
    e=q.get_actual(a);one_domain(e,a)

if __name__=="__main__":main()
