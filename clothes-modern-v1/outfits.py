"""Modern everyday outfits, designed for four sizes. Fabric, colour and ease are independent."""

from dataclasses import dataclass, replace
from base import COTTON, WOOL, DENIM, KNIT


@dataclass(frozen=True)
class Look:
    title: str
    profile: str
    textile: int
    color: str
    pant: str
    kind: str
    placket: str = "plain"
    cloth: int = COTTON
    sleeve: int = 40
    length: int = 9
    extra: str = ""
    ease: float = 0
    accent: str = "e4decf"

    @property
    def long(self):
        return self.length >= 24


LOOKS = {
    "sleep": Look(
        "ねまきと靴下",
        "elder",
        COTTON,
        "8cabbc",
        "8cabbc",
        "night",
        "button",
        extra="socks",
        accent="e4edef",
    ),
    "tee": Look(
        "Ｔシャツとジーンズ", "man", COTTON, "97513e", "364d68", "tee", cloth=DENIM, sleeve=14, length=7
    ),
    "tee-small": Look(
        "Ｔシャツとジーンズ",
        "child",
        COTTON,
        "447871",
        "425d81",
        "tee",
        cloth=DENIM,
        sleeve=11,
        length=10,
        ease=0.006,
    ),
    "tee-loose": Look(
        "Ｔシャツとジーンズ",
        "woman",
        COTTON,
        "e2d0a7",
        "25354f",
        "tee",
        cloth=DENIM,
        sleeve=17,
        length=6,
        ease=0.009,
    ),
    "gown": Look(
        "家のガウン",
        "woman",
        COTTON,
        "a57173",
        "b59b91",
        "gown",
        "wrap",
        length=42,
        extra="socks",
        ease=0.009,
    ),
    "shirt": Look(
        "シャツと細身のパンツ", "man", COTTON, "b6c8d2", "554e42", "shirt", "button", WOOL, length=4
    ),
    "work": Look(
        "ポケット付き作業着",
        "woman",
        DENIM,
        "3b5870",
        "314d66",
        "overall",
        "snap",
        DENIM,
        length=8,
        accent="cb985d",
    ),
    "coat": Look(
        "ウールのコート",
        "elder",
        WOOL,
        "89644d",
        "423e3a",
        "coat",
        "tailor",
        WOOL,
        length=25,
        ease=0.012,
    ),
    "rain": Look(
        "雨の上着",
        "child",
        COTTON,
        "d39a31",
        "455461",
        "rain",
        "zip",
        DENIM,
        length=15,
        ease=0.014,
        accent="473d34",
    ),
    "pullover": Look(
        "編みセーター", "elder", KNIT, "485c49", "88755c", "sweater", cloth=WOOL, length=7, ease=0.006
    ),
    "jacket": Look(
        "ジャケット",
        "man",
        WOOL,
        "36425a",
        "56585a",
        "jacket",
        "tailor",
        WOOL,
        length=10,
        accent="dbe1e6",
    ),
    "dress": Look("ワンピース", "woman", COTTON, "45626f", "4a4140", "dress", sleeve=19, length=38),
    "cardigan": Look(
        "カーディガン", "child", KNIT, "9e4048", "3b4556", "cardigan", "v", DENIM, length=8, ease=0.005
    ),
    "pastor": Look("白いタブの平服", "man", COTTON, "37353c", "302e34", "tab", "button", WOOL, length=5),
    "nursing": Look(
        "看護用の上下", "woman", COTTON, "347c82", "367277", "scrubs", "vee", sleeve=15, length=10
    ),
    "patient": Look(
        "患者の上下",
        "elder",
        COTTON,
        "b4c9c6",
        "99afb2",
        "patient",
        "wrap",
        sleeve=23,
        length=13,
        extra="socks",
        accent="55747c",
    ),
    "visitor": Look(
        "見舞いの人の上着",
        "man",
        KNIT,
        "885940",
        "3d424a",
        "visitor",
        "zip",
        DENIM,
        length=8,
        ease=0.006,
    ),
    "mourning": Look(
        "黒い上着", "elder", WOOL, "202128", "212125", "suit", "tailor", WOOL, length=10, accent="ebe8df"
    ),
    "black-dress": Look("黒いドレス", "woman", WOOL, "25242b", "302e32", "formal", length=42),
    "winter": Look(
        "マフラー、手袋、つば付き帽子",
        "woman",
        WOOL,
        "424858",
        "3e3740",
        "winter",
        "snap",
        WOOL,
        length=24,
        extra="winter",
        ease=0.014,
        accent="a24435",
    ),
}


def style(key, profile=None, color=None):
    look = LOOKS[key]
    return replace(look, profile=profile or look.profile, color=color or look.color)
