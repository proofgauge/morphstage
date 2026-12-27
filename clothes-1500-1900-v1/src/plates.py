from view import *
from costume import *


def scene(key):
    lib.start()
    bank.clear()
    labels.clear()
    load(key)
    m = Model()
    m.brick("studio", [0, 0, -0.061], [3.2, 3.2, 0.121], stone, LEAF)
    for name, k, v, f, _ in m.items():
        send(k, np.pad(v, [(0, 0), (0, 4)]), f)
    labels.append("ground")
    lib.commit()
