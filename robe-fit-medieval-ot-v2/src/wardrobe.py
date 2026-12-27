"""All dates are representative Western European design studies, in CE."""

from types import SimpleNamespace

from numpy import array as V

ink = V([0.035, 0.034, 0.036])
oat = V([0.85, 0.745, 0.563])
flax = V([0.941, 0.895, 0.756])
madder = V([0.467, 0.074, 0.042])
indigo = V([0.056, 0.147, 0.216])
woad = V([0.12, 0.224, 0.285])
yellow = V([0.658, 0.409, 0.115])
umber = V([0.211, 0.118, 0.071])
ash = V([0.294, 0.25, 0.19])
bark = V([0.119, 0.059, 0.033])
gold = V([0.961, 0.568, 0.177])
slate = V([0.236, 0.255, 0.25])
steel = V([0.388, 0.39, 0.367])
styles = {}


def register(name, year, role, base, **items):
    options = {
        "role": role,
        "year": year,
        "base": base,
        "mat": "Wool",
        "cap": "",
        "hood": "",
        "cape": "",
        "trim": ash,
        "length": 1.0,
        "female": False,
        "scale": 1.0,
        "rope": False,
        "poverty": False,
        "apron": False,
        "pouch": False,
        "staff": False,
        "hoodcolor": base,
        "band": True,
        "scap": None,
        "old": False,
        "rich": False,
    }
    styles[name] = SimpleNamespace(**(options | items))


for order, color, hood, scap, year in [
    ("black", ink, ink, ink * 0.73, 940),
    ("white", oat, oat, ash * 0.57, 1160),
    ("grey", ash * 0.747, ash * 0.72, None, 1250),
    ("preacher", flax, ink, flax * 0.87, 1340),
]:
    for role in ("monk", "nun"):
        for state in ("up", "down"):
            woman = role == "nun"
            register(
                order + "_" + role + "_" + state,
                year,
                role,
                color,
                female=woman,
                cap="veil" if woman else "tonsure",
                hood=state,
                hoodcolor=hood,
                scap=scap,
                cape="preach" if order == "preacher" else "",
                scale=0.948 if woman else 1.0,
                rope=order == "grey",
                poverty=order == "grey",
            )
register("clerk_0750", 750, "clerk", ash * 0.42, cap="tonsure")
register("clerk_1380", 1380, "clerk", ink, cap="cap", pouch=True)
for y, color in [(750, yellow), (1150, madder), (1425, indigo)]:
    register(
        f"bishop_{y:04}",
        y,
        "bishop",
        flax,
        mat="Flax",
        cape="mass",
        trim=color,
        cap="tonsure" if y < 1050 else "mitre",
        staff=True,
        band=False,
    )
register(
    "alb_1300", 1300, "priest", flax, mat="Flax", cap="tonsure", trim=madder, rope=True
)
for y in (1150, 1350):
    late = y == 1350

    def town(name, base, year=y, **items):
        register(name + "_" + str(year), year, name, base, **items)

    town(
        "worker",
        madder * 0.88 if late else yellow * 0.8,
        length=0.443 if late else 0.589,
        cap="coif" if late else "",
        trim=umber,
    )
    town(
        "spinner",
        indigo if late else madder,
        female=True,
        scale=0.945,
        cap="veil" if late else "coif",
        apron=True,
        length=0.924 if late else 0.957,
        trim=oat,
    )
    town(
        "merchant",
        madder if late else indigo,
        cap="roll" if late else "cap",
        pouch=True,
        length=0.825 if late else 0.974,
        trim=yellow,
        rich=True,
    )
    town(
        "child",
        woad if late else yellow,
        scale=0.682,
        cap="coif" if not late else "",
        hood="down" if late else "",
        hoodcolor=madder,
        length=0.54 if late else 0.698,
    )
    town(
        "elder",
        umber if late else woad,
        old=True,
        staff=True,
        cap="roll" if late else "cap",
        hood="down" if late else "",
        hoodcolor=slate,
        length=0.889 if late else 0.965,
    )
    town(
        "beggar",
        ash * 0.8 if late else umber,
        poverty=True,
        length=0.577 if late else 0.744,
        hood="up" if late else "",
        hoodcolor=umber,
        rope=True,
    )
register(
    "king_1220", 1220, "king", indigo, rich=True, cape="royal", trim=madder, cap="crown"
)
register(
    "queen_1330",
    1330,
    "queen",
    madder,
    rich=True,
    cape="royal",
    trim=indigo,
    cap="crown",
    female=True,
    scale=0.957,
)
register(
    "knight_1240",
    1240,
    "knight",
    steel,
    mat="Mail",
    cap="coif",
    length=0.604,
    trim=indigo,
)
register(
    "pilgrim_1350",
    1350,
    "pilgrim",
    woad,
    trim=umber,
    cape="rain",
    length=0.691,
    cap="brim",
    staff=True,
    pouch=True,
)

from ancient import styles as older

for key, v in styles.items():
    v.group = "west"
    v.wide = False
    v.beard = ""
    v.sandals = v.rope
    if (
        v.role in ("worker", "merchant", "child", "elder", "beggar", "spinner")
        and v.year == 1350
    ):
        v.length = {
            "worker": 0.34,
            "merchant": 0.527,
            "child": 0.39,
            "elder": 0.683,
            "beggar": 0.49,
            "spinner": 0.918,
        }[v.role]
        v.band = True
for key, v in older.items():
    for k, z in {
        "year": -1,
        "hood": "",
        "cape": "",
        "female": False,
        "scale": 1.0,
        "apron": False,
        "pouch": False,
        "staff": False,
        "hoodcolor": v.base,
        "scap": None,
        "old": False,
    }.items():
        setattr(v, k, z)
    styles[key] = v
