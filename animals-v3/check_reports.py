"""Cross-check motion, all movie families and generated assets from disk."""

from pathlib import Path
import json
import zipfile


def load(stem):
    return json.loads(Path(stem + ".json").read_text())


def verify():
    full = []
    for suite, count in (("geometry", 65), ("variants", 5), ("grazers", 12)):
        rows = sum(load(suite).values(), [])
        assert len(rows) == count
        full += rows
    for row in full:
        assert row["frames"] == 96 and row["triangles"] <= 60000
        assert row["slide_mm"] == row["bone_fraction"] == row["jump_frames"] == 0
        assert row["min_z_mm"] >= 0
        if row["gait"] == "walk":
            assert row["coat"]["jumping_fibres"] == 0 and row["fur_drift_mm"] < 0.01
    birds = load("birds")
    assert len(birds) == 6
    for row in birds.values():
        assert row["frames"] == 96 and row["slide_m"] == row["max_change"] == 0 and row["min_z"] >= 0
    assert len(full) + len(birds) == 88
    assert len(load("walk")) == 14
    assert len(load("flanks")) == 11 and max(r["max_luma_step"] for r in load("flanks")) < 16
    assert len(load("videos")) == 11
    assert len(load("reels")) == 4
    assert len(load("crossing")["animals"]) == 11
    assert load("weight")["sheep"]["stride_m"] == 0.69
    inventory = load("glb/inventory")
    assert len(inventory) == len(list(Path("glb").glob("*.glb"))) == 16
    for name, item in inventory.items():
        assert item["source_triangles"] <= 60000
        assert (Path("glb") / (name + ".glb")).stat().st_size == item["size"]
    movies = load("review")
    assert len(movies) == 6
    counts = sum((load(f"fibres-{k}") for k in movies if not k.startswith("rig-")), [])
    assert len(counts) == 14 and all(r["jumping_frames"] == 0 for r in counts)
    assert all(r["vertex_steps"] == (r["frames"] - 1) * r["vertices"] > 0 for r in counts)
    assert all(r["jumping_vertices"] == r["jumping_fibres"] == 0 for r in counts)
    assert len(load("fibres-crossing")) == 11
    assert sum(r["animal"] == "sheep" for r in load("fibres-crossing")) == 10
    assert load("fibres-crossing")[-1]["animal"] == "donkey"
    assert all(r["frames"] == 96 and r["flashes"] == r["repeat"] == 0 for r in movies.values())
    artifact = Path("preview/animals-v3.zip")
    with zipfile.ZipFile(artifact) as z:
        assert z.testzip() is None
        for entry in z.namelist():
            path = Path("out/review") / entry if entry.endswith((".mp4", ".jpg")) else Path(entry)
            assert path.read_bytes() == z.read(entry)
    assert artifact.stat().st_size <= 25000000
    print("88 pose sequences, 16 GLBs, 11 + 4 regression clips and 6 review clips OK")


if __name__ == "__main__":
    verify()
