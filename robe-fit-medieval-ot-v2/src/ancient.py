"""Representative dress studies. Dates are approximate BCE groups, not accession dates."""

from types import SimpleNamespace

from numpy import array as V

ink = V([0.027, 0.025, 0.028])
oat = V([0.829, 0.722, 0.533])
flax = V([0.947, 0.939, 0.852])
madder = V([0.593, 0.066, 0.037])
indigo = V([0.049, 0.109, 0.241])
woad = V([0.123, 0.253, 0.356])
yellow = V([0.771, 0.433, 0.093])
umber = V([0.221, 0.115, 0.053])
ash = V([0.293, 0.228, 0.162])
bark = V([0.116, 0.052, 0.023])
gold = V([0.971, 0.568, 0.134])
slate = V([0.236, 0.255, 0.25])
steel = V([0.387, 0.378, 0.34])
teal = V([0.047, 0.358, 0.355])
lapis = V([0.031, 0.136, 0.451])
purple = V([0.264, 0.041, 0.151])
cedar = V([0.109, 0.214, 0.155])
copper = V([0.642, 0.309, 0.091])
styles = {}


def register(key, ja, group, role, base, trim, length, cap="", **extra):
    spec = {
        "label": ja,
        "group": group,
        "role": role,
        "base": base,
        "mat": "Wool",
        "cap": cap,
        "trim": trim,
        "length": length,
        "rope": False,
        "poverty": False,
        "band": False,
        "rich": False,
        "wide": False,
        "beard": "",
        "sandals": True,
    }
    styles[key] = SimpleNamespace(**(spec | extra))


register(
    "caravan",
    "旅の毛織り",
    "levant",
    "traveller",
    oat,
    madder,
    0.692,
    "band",
    beard="point",
)
register(
    "pasture",
    "しまの腰巻き",
    "levant",
    "pastoralist",
    ash,
    teal,
    0.518,
    "band",
    beard="point",
    band=True,
)
register(
    "linen",
    "亜麻の腰布と作業着",
    "egypt",
    "worker",
    oat,
    flax,
    0.487,
    "kerchief",
    mat="Flax",
)
register(
    "pleats",
    "ひだの礼服とかつら",
    "egypt",
    "attendant",
    flax,
    teal,
    0.839,
    "wig",
    mat="Flax",
    wide=True,
)
register(
    "regalia", "縞頭巾の王装", "egypt", "king", flax, lapis, 0.626, "nemes", mat="Flax"
)
register(
    "wool",
    "羊毛の外衣とふさ",
    "wilderness",
    "herder",
    ash,
    indigo,
    0.923,
    "wrap",
    beard="short",
    rope=True,
    band=True,
)
register(
    "repair",
    "つくろった天幕布",
    "wilderness",
    "mender",
    umber * 1.4,
    ash,
    0.827,
    "wrap",
    poverty=True,
    band=True,
)
register(
    "priest",
    "亜麻の祭司服",
    "priesthood",
    "priest",
    flax,
    indigo,
    0.978,
    "linen",
    mat="Flax",
)
register(
    "ephod",
    "胸当てと鈴の大祭司服",
    "priesthood",
    "high priest",
    flax,
    lapis,
    0.994,
    "linen",
    mat="Flax",
    wide=True,
)
register(
    "crook",
    "羊飼いの短衣と肩掛け",
    "highland",
    "shepherd",
    oat * 0.729,
    bark,
    0.614,
    "band",
    band=True,
    rope=True,
    beard="short",
)
register(
    "guard",
    "青銅の小札を着けた兵",
    "highland",
    "soldier",
    madder * 0.713,
    copper,
    0.553,
    "bronze",
    sandals=False,
    band=True,
    beard="point",
)
register(
    "diadem",
    "額帯を巻く王",
    "highland",
    "king",
    purple,
    yellow,
    0.934,
    "circlet",
    beard="short",
    rich=True,
)
for group, label, colors, accent, caps, cut in [
    (
        "assyria",
        "アッシリア",
        [madder, cedar, ash],
        [gold, yellow, copper],
        ["taper", "fillet", "spike"],
        [0.856, 0.788, 0.54],
    ),
    (
        "babylon",
        "バビロン",
        [lapis, teal, indigo],
        [gold, oat, yellow],
        ["terrace", "dome", "round"],
        [0.962, 0.911, 0.717],
    ),
    (
        "persia",
        "ペルシア",
        [purple, madder, teal],
        [gold, oat, yellow],
        ["fluted", "soft", "reed"],
        [0.99, 0.906, 0.658],
    ),
]:
    for ix, (title, role) in enumerate(
        [("王", "king"), ("役人", "official"), ("兵", "soldier")]
    ):
        register(
            group + "_" + role,
            label + "の" + title,
            group,
            role,
            colors[ix],
            accent[ix],
            cut[ix],
            caps[ix],
            rich=ix != 2,
            beard=group,
            wide=group == "persia",
            band=ix == 2,
            sandals=False,
        )
