"""Fail-closed input contract for research-only clearance functions."""
from fractions import Fraction as Q
import json
import time
from probe_triangle_linear_clearance import verify,xyz
from probe_swept_aabb_broadphase import broadphase

HOLD="HOLD"
BASE=xyz(((0,0,0),(10,0,0),(0,10,0)))
VALID=(7,BASE,BASE)


class IntSubclass(int):
    pass


class ListSubclass(list):
    pass


class FractionSubclass(Q):
    pass


def main():
    start=time.perf_counter()
    cases={}
    def broad(name,a,b,gap=8,self_mode=False):
        r=broadphase(a,b,gap,self_mode)
        assert r["status"]==HOLD and r["pairs"] is None,(name,r)
        cases[name]=r["reason"]
    def both(name,tri):
        r=verify(BASE,BASE,tri,tri,8)
        assert r["status"]==HOLD and r["samples"]==0,(name,r)
        broad(name+"_broad",[VALID],[(8,BASE,BASE),(9,tri,tri)])
        cases[name+"_narrow"]=r["reason"]

    for name,bad in (("dict_empty",{}),("empty_string",""),("none",None),
                     ("mapping_nonempty",{7:VALID}),("set",set()),
                     ("list_subclass",ListSubclass([VALID])),("iterator",iter([VALID]))):
        broad(name+"_left",bad,[VALID])
    for name,bad in (("dict_empty",{}),("empty_string",""),("none",None)):
        broad(name+"_right",[VALID],bad)
    alias=(r for r in [VALID])
    broad("aliased_generator_cross",alias,alias)
    assert next(alias)==VALID
    gen=(r for r in [VALID])
    broad("generator_after_valid_other_batch",[VALID],gen)
    assert next(gen)==VALID
    for name,mode in (("none",None),("yes","yes"),("int0",0),("int1",1)):
        broad("nonbool_self_mode_"+name,[VALID],None,self_mode=mode)
    broad("cross_none_second",[VALID],None,self_mode=False)
    broad("self_nonnull_second",[VALID],[],self_mode=True)
    broad("record_empty",[VALID,()],[VALID])
    broad("record_dict",[VALID,{0:8,1:BASE,2:BASE}],[VALID])
    broad("record_generator",[VALID,iter((8,BASE,BASE))],[VALID])
    broad("id_bool",[VALID,(True,BASE,BASE)],[VALID])
    broad("id_subclass",[VALID,(IntSubclass(8),BASE,BASE)],[VALID])
    broad("id_duplicate",[VALID,VALID],[VALID])
    broad("gap_bool",[VALID],[VALID],gap=True)
    broad("gap_subclass",[VALID],[VALID],gap=IntSubclass(8))

    both("tri_numeric_mapping",{0:BASE[0],1:BASE[1],2:BASE[2]})
    both("tri_list_subclass",ListSubclass(BASE))
    both("tri_generator",iter(BASE))
    both("vertex_numeric_mapping",({0:11,1:12,2:13},BASE[1],BASE[2]))
    both("vertex_short",((0,0),BASE[1],BASE[2]))
    both("coordinate_bool",((False,0,0),BASE[1],BASE[2]))
    both("coordinate_int_subclass",((IntSubclass(0),0,0),BASE[1],BASE[2]))
    both("coordinate_fraction_subclass",((FractionSubclass(0),0,0),BASE[1],BASE[2]))
    both("coordinate_float",((0.0,0,0),BASE[1],BASE[2]))
    both("coordinate_nan",((float("nan"),0,0),BASE[1],BASE[2]))

    # Deliberately valid concrete values: cross aliased list is safe
    # because there is no destructive iterator consumption, and separate
    # sides can use same stable ID. Empty concrete batches are valid.
    rows=[VALID]
    assert broadphase(rows,rows,8)["pairs"]==[(7,7)]
    assert broadphase([],(),8)["pairs"]==[]
    assert broadphase(rows,None,8,True)["pairs"]==[]
    list_tri=[list(v) for v in BASE]
    assert verify(list_tri,list_tri,BASE,BASE,8)["status"]=="VIOLATION_WITNESS"
    print(json.dumps({"strict_rejections":len(cases),"cases":cases,
                      "valid_controls":"aliased list cross, concrete empty batches, single-set self, list triangle accepted",
                      "seconds":time.perf_counter()-start},sort_keys=True,indent=2))

if __name__=="__main__":
    main()
