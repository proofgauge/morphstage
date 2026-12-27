from movie import *
from measure import write

boards = {
    "01-seated": [("ground", 8, 41), ("ground", 8, 62), ("hall", 80, 68), ("hall", 80, 160)],
    "02-gestures": [("gate", 8, 54), ("gate", 8, 119), ("stand", 30, 57), ("stand", 30, 228)],
    "03-response": [("terrace", 200, i) for i in (47, 111, 163, 230)],
    "04-distance": [("stand", 200, 55), ("stand", 200, 146), ("terrace", 200, 110), ("terrace", 200, 199)],
}


def build():
    rows = []
    for name, which in boards.items():
        art = np.full((892, 1560, 3), [39, 35, 29], dtype="u1")
        for j, (k, n, i) in enumerate(which):
            g = make(k, n)
            view = (
                "near" if (name == "04-distance" and j >= 2) or name == "02-gestures" and j == 2 else "all"
            )
            x, y = (8 + 776 * (j % 2), 10 + 440 * (j // 2))
            art[y : y + 432, x : x + 768] = g.frame(i, 768, 2, view)
            rows.append([name, j + 1, k, n, i, round(i / FPS, 4), view])
        Image.fromarray(art).save(SHOW / (name + ".jpg"), quality=90)
    write("boards.csv", "file position scene count frame sec view", rows)


if __name__ == "__main__":
    build()
