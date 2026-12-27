from render import *
import sys, time


def audit(a, step=1, threads=4):
    init(a)
    track = [np.ascontiguousarray(x[::step]) for x in [a.human, a.cues, a.things, a.hold.astype("i")]]
    log = np.zeros((len(track[0]), 108), dtype="i")
    a.native.audit(
        C.byref(a.cast),
        ptr(a.xyz),
        ptr(track[0]),
        ptr(track[1]),
        len(a.prop),
        ptr(track[2]),
        ptr(track[3]),
        len(log),
        threads,
        ptr(log),
    )
    raw = log[:, 8:11].view("f") * 1000
    marks = {}

    def fmt(v):
        return (
            list(a.prop)[v - 300]
            if v >= 300
            else str(v // 16)
            + ["_", "body", "cloth", "head", "Rf", "Lf", "Rs", "Ls", "Ra", "La", "Rh", "Lh"][v % 16]
        )

    for i, r in enumerate(log):
        for reason, u, v in r[12:].reshape(-1, 3)[: r[11]]:
            marks.setdefault((reason, fmt(u), fmt(v)), []).append(round(a.t[i * step], 2))
    print(a.action, log[:, :8].sum(0), raw.max(0)[:2], raw[:, 2].min(), flush=True)
    for k, v in sorted(marks.items()):
        print(*k, len(v), v[0], v[-1])
    return log, raw


if __name__ == "__main__":
    for k in sys.argv[2:] or SCENES:
        s = time.time()
        audit(Plan(k, 13), int(sys.argv[1]))
        print("seconds", round(time.time() - s, 2), flush=True)
