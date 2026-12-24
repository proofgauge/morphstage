"""Diagnostic cuff/hem source-loop classification on the accepted sport pattern."""
import numpy as np
from lib.sport_folded_collar import _edges_and_loops, _distances
from lib.sport_collar import collar_sources
from lib.sport_pattern import sport_pattern_faces

def build_edge_pattern(asset, layer, sleeve):
    """Determine fixed true collar and cuff loops; no absolute posed Y cuts."""
    source = np.asarray(layer["sources"], dtype=np.int64)
    neutral = np.asarray(asset["positions"][source], dtype=np.float64)
    tri, edges, loops = _edges_and_loops(layer["indices"], len(source))
    top_faces, _ = sport_pattern_faces(asset, sleeve)
    collar = set(int(i) for i in collar_sources(asset, top_faces))
    names = asset["manifest"]["jointNames"]
    weights = asset["skin_weight"][source]
    index = asset["skin_index"][source]
    left = np.sum(np.where(np.isin(index, [names.index(x) for x in ("left_arm", "left_elbow")]), weights, 0.), axis=1)
    right = np.sum(np.where(np.isin(index, [names.index(x) for x in ("right_arm", "right_elbow")]), weights, 0.), axis=1)
    families = {}
    for loop in loops:
        selected = set(source[loop].tolist())
        if selected == collar:
            family = "collar"
        elif float(left[loop].mean()) >= .75 and float(right[loop].mean()) < .15:
            family = "left_cuff"
        elif float(right[loop].mean()) >= .75 and float(left[loop].mean()) < .15:
            family = "right_cuff"
        else:
            family = "other"
        if family in families:
            raise ValueError("Ambiguous sport edge family")
        families[family] = loop
    if set(families) != {"collar", "left_cuff", "right_cuff", "other"}:
        raise ValueError("Sport shell does not have the expected neckline, sleeves and waist")
    return {'loops':families}
