"""Write named joints in metres, in the same world as the rendered mesh."""

from motion import *


def bones(obj, r, t):
    s = obj.s

    def point(q):
        return (V(q) * s.height).round(6).tolist()

    def trunk(pt):
        return r["center"] + r["tilt"] @ pt

    cervical, thoracic, lumbar, sacral, _ = s.vertebrae

    def between(a, b, count, bow=0):
        return [point(a + (b - a) * u + [0, 0, bow * sin(pi * u)]) for u in np.arange(count) / count]

    nape = trunk([s.front - 0.05, 0, 0.935])
    rib = trunk([-0.141, 0, 0.902])
    rump = trunk([s.rear + 0.083, 0, 0.928])
    tail = obj.tail_points(r, t)
    spine = {
        "C": between(r["poll"], nape, cervical, 0.038),
        "T": between(nape, rib, thoracic, -0.024),
        "L": between(rib, rump, lumbar, 0.011),
        "S": between(rump, tail[0], sacral),
        "Cd": [point(v) for v in tail[1:]],
    }
    limbs = {}
    for label, (base, blade, root, elbow, bend, ankle, down) in r["legs"].items():
        keys = (
            ["scapula", "shoulder", "elbow", "carpus", "fetlock", "sole"]
            if label[1] == "F"
            else ["pelvis", "hip", "stifle", "hock", "fetlock", "sole"]
        )
        limbs[label] = {
            **dict(
                zip(
                    keys,
                    map(
                        point,
                        [
                            blade,
                            root,
                            elbow,
                            bend,
                            ankle,
                            r["tips"][label] - r["rolls"][label] @ [s.tip, 0, 0],
                        ],
                    ),
                )
            ),
            "toe": point(r["tips"][label]),
            "roll": r["rolls"][label].round(6).tolist(),
            "contact": down,
        }
    data = dict(
        t=round(t, 6), spine=spine, feet=limbs, poll=point(r["poll"]), head=r["head"].round(6).tolist()
    )
    if s.name == "donkey":
        data["seat"] = point(trunk(SEAT))
    return data


def bird_rig(obj, r, t):
    def point(v):
        return (v * obj.s.height).round(6).tolist()

    feet = {}
    for k, (sole, hip, knee, hock, ankle, down) in r["legs"].items():
        feet[k] = dict(
            hip=point(hip),
            knee=point(knee),
            hock=point(hock),
            ankle=point(ankle),
            sole=point(sole),
            contact=bool(down),
        )
    return dict(t=round(t, 6), feet=feet, poll=point(r["poll"]), head=r["head"].round(6).tolist())
