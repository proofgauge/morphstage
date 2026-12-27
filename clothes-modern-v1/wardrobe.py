"""Dress the same moving body in different cuts."""

from functools import lru_cache
import numpy as np
from people import pose, model, grade
from base import Surface, settle
from forge import Kit
from outfits import style
from details import shoes, hair, winter, skin
import trousers
from tailor import Garment
from base import socks


@lru_cache(maxsize=8)
def tree(profile):
    return Surface(model(profile).faces)


def outfit(key, act="stand", frame=0, profile=None, color=None):
    l = style(key, profile, color)
    w = model(l.profile)
    m = pose(w, act, frame)
    g = Kit()
    body = tree(l.profile).update(m.body)
    g.frame(kind="skin")
    g.add("Body", m.body, w.faces, skin(w), 0, w.a["uvs"][w.faces])
    liner = None
    if not l.long or l.kind in ["winter", "coat"]:
        v, q = trousers.make(g, m, body, l.cloth, l.pant)
        liner = Surface(q[:, ::-1]).update(v)
    if l.extra == "socks":
        socks(g, m, body, "817c72" if l.kind == "night" else "c3bdb1")
    else:
        shoes(g, m, body, l)
    top = Garment(g, m, body, l, liner)
    top.finish()
    hair(g, m, body, l.extra == "winter")
    if l.extra == "winter":
        winter(g, m, body, l, top)
    for part in g.items[1:]:
        if part.name in [
            "Glove rib",
            "Scarf wrap",
            "Scarf end",
            "Twist",
            "Binding",
            "Sleeve hem",
            "Neck rib",
            "Stand collar",
        ]:
            part.p = settle(body, part.p, part.f)
    y0 = min(p.p[:, 1].min() for p in g.items if p.group in ["shoes", "socks"])
    floor = -grade(m, np.array([[0.0, y0, 0]]))[0, 1]
    for p in g.items:
        p.p = grade(m, p.p)
        p.p[:, 1] += floor
    return g.merge(), m


def inspect(items, detail=False):
    body = Surface(items[0].f).update(items[0].p)
    rows = {}
    for it in items[1:]:
        surf = Surface(it.f).update(it.p)
        n, ij = surf.hits(body, 2000)
        if n:
            rows[it.name] = n
        if detail and n:
            v = it.p[it.f[ij[:, 0]]].mean(1)
            print(it.name, n, v.min(0).round(4), v.max(0).round(4))
    return rows
