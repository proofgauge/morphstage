"""Build the local contact sheet and anonymous material test."""

import csv
import io
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from collections import defaultdict
from PIL import Image
from outfits import LOOKS
from audit import suite

SHEET = """<!DOCTYPE html><html lang=ja><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>日常の服</title>
<style>
html{font-family:system-ui;background:#eee9e1;color:#202923}body{max-width:1100px;margin:auto;padding:32px 4%}
section{background:white;padding:1em;margin-block:1em;border-radius:10px}p{line-height:1.65}
article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:1em}
figure{margin:0}img{width:100%;display:block;margin-bottom:8px}
select,button{border:1px solid #245143;border-radius:16px;padding:6px 12px;font-size:1rem;background:white}
button{color:white;background:#245143;padding:11px 20px}h2{font-size:1.2rem}a{color:#245143;margin-inline-end:1em}
#score{font-weight:bold;padding-left:10px}
</style>
<h1>布を見分ける</h1>
<p>4枚とも同じ倍率、同じ照明で、縦の範囲は実寸で約7.3 cm。素材を一つずつ選んでください。同じ答えを選んでもかまいません。通信や記録はしません。</p>
<form id="quiz"><article id="tiles"></article>
<p><button>答えを見る</button><output id="score"></output></p></form>
<noscript>自動採点にはブラウザーの JavaScript を有効にしてください。画像は details にあります。</noscript>
<script>
let order=[1,2,3,4],names=['綿','デニム','ウール','ニット'],answer=[3,0,2,1]
for(let i=3;i;i--){let j=Math.floor((i+1)*Math.random());[order[i],order[j]]=[order[j],order[i]]}
let root=document.getElementById('tiles')
order.forEach((n,i)=>{
 let card=document.createElement('figure')
 card.innerHTML='<a href="details/'+n+'.jpg"><img src="details/'+n+'.jpg" alt="布 '+(i+1)+'"></a><label>布 '+(i+1)+'　<select required><option value="">未選択</option>'+names.map((s,j)=>'<option value="'+j+'">'+s+'</option>').join('')+'</select></label> <small></small>'
 root.append(card)
})
document.getElementById('quiz').onsubmit=e=>{
 e.preventDefault()
 let ok=0
 Array.from(root.children).forEach((el,i)=>{
 let a=answer[order[i]-1],good=Number(el.querySelector('select').value)===a
 if(good)ok++
 el.querySelector('small').textContent=(good?' ○ ':' × ')+names[a]
 })
 document.getElementById('score').textContent='正解 '+ok+' / 4'
}
</script>
<h1>日常の服</h1>
<p>画像を選ぶと元の大きさで開きます。各段は左から正面、横、背中、座位。別の画像で歩行とひざ立ち、車内、台所、病院の照明も比べられます。</p>
<article>"""


def tile(s):
    return f'<a href="{s}.jpg"><img loading="lazy" src="{s}.jpg" alt="{s}"></a>'


def book():
    html = SHEET
    for i in range(5, 9):
        html += tile("details/" + str(i))
    html += "</article>"
    for k, l in LOOKS.items():
        html += (
            f"<section><h2>{l.title}　{k}</h2>"
            + tile("views/" + k)
            + f'<a href="poses/{k}.jpg">歩行・ひざ立ち</a><a href="light/{k}.jpg">車内・台所・病院</a></section>'
        )
    return html + "</html>"


def report():
    result = defaultdict(lambda: [0] * 8)
    with open("contacts.csv") as f:
        rows = list(csv.DictReader(f))
        assert len(rows) == len(list(suite()))
        for row, item in zip(rows, suite(), strict=True):
            k, profile, act, frame = item
            assert tuple(row.values())[:4] == (k, profile, act, str(frame))
            v = result[k]
            i = ["stand", "walk", "sit", "kneel"].index(act) * 2
            v[i] += 1
            v[i + 1] += int(row["intersections"])
    table = io.StringIO()
    w = csv.writer(table, lineterminator="\n")
    w.writerow(["服", "立位", "交差", "歩行", "交差", "着座", "交差", "膝立ち", "交差"])
    for k, values in result.items():
        w.writerow([k, *values])
    w.writerow(["合計", *[sum(a) for a in zip(*result.values())]])
    Path("結果.csv").write_text(table.getvalue(), encoding="utf-8-sig")


def package(path):
    report()
    target = Path("preview/clothes-modern-v1.zip")
    target.parent.mkdir(exist_ok=True)
    names = [f"details/{i}.jpg" for i in range(1, 9)] + [
        f"{d}/{k}.jpg" for d in ["views", "light", "poses"] for k in LOOKS
    ]
    with ZipFile(target, "w", ZIP_DEFLATED, compresslevel=8) as z:
        z.writestr("index.html", book())
        for name in names:
            p = path / name
            with Image.open(p) as im:
                im.verify()
            z.write(p, name)
        for doc in ["結果.csv", "README.md", "直し方.md", "NOTICE.md", "Apache-2.0.txt", "弱い所.md"]:
            z.write(doc)
        z.write("../LICENSE", "LICENSE")
    assert target.stat().st_size <= 25_000_000
    print(target.stat().st_size)


if __name__ == "__main__":
    package(Path(sys.argv[1]))
