"""Score two independent sets of offline comparisons. Standard library only."""

import argparse
import csv
import json
import re
from pathlib import Path


def compare(records, first, second):
    for actor, answers in enumerate([first, second]):
        expected = {
            f"{i}/{g}/{actor}/{s}" for i in range(len(records)) for g in range(2) for s in range(2)
        }
        if set(answers) != expected:
            raise ValueError(f"順番 {actor + 1} の回答が不足しているか、別の順番を含みます")
    for i, record in enumerate(records):
        for g, pair in enumerate(record["pairs"]):
            decisions = []
            for order, data in enumerate([first, second]):
                sides = []
                for swap in range(2):
                    answer = data[f"{i}/{g}/{order}/{swap}"]
                    side = answer.get("pick")
                    if (
                        side not in ("左", "右", "同じ", "わからない")
                        or answer["title"] != record["title"]
                        or answer["left"] != pair[order ^ swap]
                    ):
                        raise ValueError(f"表示と回答の不一致 {record['title']} 順番 {order + 1}")
                    sides.append(side)
                if any(s not in ("左", "右") for s in sides):
                    result = sides[0] if sides[0] == sides[1] else "保留"
                elif sides[0] == sides[1]:
                    result = "同じ側"
                else:
                    result = pair[order ^ int(sides[0] == "右")]
                decisions.append(result)
            common = decisions[0] if decisions[0] in pair and decisions[0] == decisions[1] else ""
            yield [record["title"], ("灰色", "衣装")[g], *decisions, common]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first", type=Path)
    cli.add_argument("second", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    page = Path(__file__).with_name("index.html").read_text(encoding="utf8")
    records = json.loads(re.search(r"const records=(.*);", page)[1])
    rows = list(
        compare(
            records, *(json.loads(p.read_text(encoding="utf8")) for p in (args.first, args.second))
        )
    )
    with args.out.open("x", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["動き", "表示", "順番1", "順番2", "二人とも二度選んだ動画"])
        writer.writerows(rows)
