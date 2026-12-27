from measure import *


def main():
    rows = []
    for k in PLACES:
        for i in (0, 59, 112, 164, 221):
            t0 = time.perf_counter()
            g = make(k, 200)
            t1 = time.perf_counter()
            img = g.frame(i, 1280, 2)
            elapsed = time.perf_counter() - t0
            front = int(g.faces[:20].sum())
            rear = int(g.faces[180:].sum())
            assert rear < front and elapsed <= 2, (k, i, elapsed)
            rows.append(
                [k, 200, i, 1280, round(t1 - t0, 6), round(elapsed, 6), front, rear, int(g.faces.sum())]
            )
            print(*rows[-1], flush=True)
    write(
        "timing.csv",
        "layout count frame width prep_s total_s front_row_triangles rear_row_triangles total_actor_triangles",
        rows,
    )


if __name__ == "__main__":
    main()
