"""PRIVATE local export for one verified matched-eye gaze diagnostic.

This is not an asset exporter or renderer. Never commit or upload its NPZ:
it contains actual posed coordinates from the local official GNM pack.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import stat
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_NAME = "matched-eye-athletic-gaze-plus5-plus3.npz"
RADIAL_TOLERANCE_M = 1e-7


def _child_or_equal(path: Path, root: Path) -> bool:
    return path == root or root in path.parents


def refuse_git_checkout(directory: Path) -> None:
    """Reject real or uncertain Git storage without treating empty markers as repos.

    Some managed environments provide empty read-only .git sentinel directories.
    An empty marker alone is not a worktree. Only allow that case after local
    read-only git discovery confirms this path is not a repository.
    """
    for ancestor in (directory, *directory.parents):
        marker = ancestor / ".git"
        if marker.is_symlink():
            raise ValueError("Refusing a directory with an uncertain Git marker")
        if marker.exists():
            if not marker.is_dir():
                raise ValueError("Refusing to put actual GNM geometry inside a Git checkout")
            try:
                nonempty = any(marker.iterdir())
            except OSError as exc:
                raise ValueError("Cannot verify whether a Git marker is real") from exc
            if nonempty:
                raise ValueError("Refusing to put actual GNM geometry inside a Git checkout")
    try:
        result = subprocess.run(
            [
                "git", "-C", str(directory), "rev-parse",
                "--is-inside-work-tree", "--is-inside-git-dir", "--is-bare-repository",
            ],
            capture_output=True, text=True, check=False, timeout=5,
            env={**os.environ, "LC_ALL": "C", "LANG": "C", "GIT_OPTIONAL_LOCKS": "0"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("Cannot verify that the private directory is outside Git") from exc
    if result.returncode == 0:
        if result.stdout.strip().splitlines() != ["false", "false", "false"]:
            raise ValueError("Refusing to put actual GNM geometry inside a Git checkout")
    elif "not a git repository" not in result.stderr.casefold():
        raise ValueError("Git discovery was inconclusive; choose a different private directory")


def private_output_path(
    directory: Path, *, forbidden: tuple[Path, ...],
) -> Path:
    """Existing, canonical, private local directory only; no project output."""
    if not directory.is_absolute():
        raise ValueError("Use an absolute private output directory")
    canonical = directory.resolve(strict=True)
    if canonical != Path(os.path.abspath(directory)):
        raise ValueError("Private output directory must not be a symlink")
    if not canonical.is_dir():
        raise ValueError("Private output directory must already exist")
    if any(_child_or_equal(canonical, root.resolve()) for root in forbidden):
        raise ValueError("Private output directory must be outside source and asset trees")
    refuse_git_checkout(canonical)
    if os.name == "posix" and stat.S_IMODE(canonical.stat().st_mode) & 0o077:
        raise ValueError("Create a private directory with mode 0700")
    path = canonical / OUTPUT_NAME
    if path.exists() or path.is_symlink():
        raise FileExistsError("Refusing to overwrite an existing diagnostic")
    return path


def _digest_array(array: np.ndarray) -> str:
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()


def _digest_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _phase_gate(run: dict, posed: np.ndarray) -> dict:
    result = run["margin_check_render_coordinates"](posed)
    shape = result["shape"]
    radial, count = result["contact"]
    if (result["strict_pairs"] or result["sensitivity_pairs"]
            or any(shape[4:]) or count or radial > RADIAL_TOLERANCE_M
            or result["outside_eye_max_m"] != 0.0):
        raise RuntimeError("Actual rounded coordinates failed the existing strict gate")
    return {
        "strict_pair_count": len(result["strict_pairs"]),
        "sensitivity_pair_count": len(result["sensitivity_pairs"]),
        "edge_ratio_min_max": [float(shape[0]), float(shape[1])],
        "area_ratio_min_max": [float(shape[2]), float(shape[3])],
        "shape_violation_counts": [int(x) for x in shape[4:]],
        "radial_max_deficit_m": float(radial),
        "radial_violation_count": int(count),
        "outside_eye_max_m": float(result["outside_eye_max_m"]),
    }


def _run_exact_fixture(weights: Path, decoder: Path, asset_dir: Path) -> dict:
    script = ROOT / "tools" / "diagnose_gnm_blink_margin.py"
    saved = sys.argv[:]
    try:
        sys.argv = [
            str(script),
            "--weights", str(weights),
            "--decoder", str(decoder),
            "--asset-dir", str(asset_dir),
            "--actor", "athletic", "--candidate", "138", "--scale", "1",
            "--phase", "0", ".25", ".5", ".75", "1",
            "--matched-eye-bind", "--gaze-yaw", "5", "--gaze-flex", "3",
        ]
        return runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.argv = saved


def collect_fixture(run: dict, *, weights: Path, decoder: Path, asset_dir: Path):
    if not run.get("margin_peak_gate") or not run.get("margin_dense_gate"):
        raise RuntimeError("The exact fixture must pass both margin export gates")
    source = run["source"]
    args = source["args"]
    if (args.actor != "athletic" or args.candidate != 138 or args.scale != 1.0
            or not args.matched_eye_bind or args.gaze_yaw != 5.0 or args.gaze_flex != 3.0):
        raise RuntimeError("Unexpected actor, expression or gaze fixture")

    asset = source["a"]
    ocular = np.asarray(asset["masks"]["eye"] | asset["masks"]["cornea"], bool)
    movable = np.asarray(run["movable"], bool)
    legacy = np.asarray(source["oldbody"])
    matched = np.asarray(run["preview_base"])
    # This is the evaluated legacy gaze geometry, not a valid closed
    # blink and not a replacement model. The new closed shape must be
    # constructed relative to the ACTUAL matched open pose, not legacy.
    if (legacy.dtype != np.float32 or matched.dtype != np.float32
            or legacy.shape != (37105, 3) or matched.shape != legacy.shape
            or ocular.shape != (len(legacy),) or movable.shape != ocular.shape
            or not np.isfinite(legacy).all() or not np.isfinite(matched).all()
            or not ocular.any() or not movable.any() or np.any(ocular & movable)
            or np.any(movable & ~asset["masks"]["skin"])):
        raise RuntimeError("Unexpected official evaluated fixture arrays")
    if not np.array_equal(legacy[~ocular], matched[~ocular]):
        raise RuntimeError("Eye-only bind altered nonocular posed geometry")
    if np.array_equal(legacy[ocular], matched[ocular]):
        raise RuntimeError("Expected the legacy gaze to differ from matched ocular base")

    open_delta = np.asarray(run["margin_preview_delta"](0.0))
    closed_delta = np.asarray(run["margin_preview_delta"](1.0))
    if (open_delta.shape != matched.shape or closed_delta.shape != matched.shape
            or closed_delta.dtype != np.float64
            or not np.isfinite(closed_delta).all() or np.any(open_delta != 0.0)
            or not np.any(closed_delta != 0.0) or np.any(closed_delta[~movable] != 0.0)):
        raise RuntimeError("The requested diagnostic delta escaped its skin-only scope")
    closed = (matched.astype(np.float64) + closed_delta).astype(np.float32)
    if not np.array_equal(closed[~movable], matched[~movable]):
        raise RuntimeError("Actual rounded closed coordinates changed non-movable vertices")
    if not np.array_equal(closed[ocular], matched[ocular]):
        raise RuntimeError("Blink changed the corrected ocular geometry")
    open_gate = _phase_gate(run, matched)
    closed_gate = _phase_gate(run, closed)

    # Recheck the actual exported rounded closure using complete depth,
    # not just the underlying cached gate or the pre-rounding geometry.
    visible = {}
    for factor in (1, 2, 4):
        items = run["residuals"](closed.astype(np.float64), factor, full=True)
        counts = [
            int(sum(item[0] == angle and item[1] == side for item in items))
            for angle in (-15.0, 0.0, 15.0) for side in (1, -1)
        ]
        if any(counts):
            raise RuntimeError("Actual rounded closure has visible cornea samples")
        visible[str(768 * factor)] = counts

    indices = np.flatnonzero(ocular).astype(np.int32)
    arrays = {
        "legacy_open_yup_f32": legacy,
        "matched_open_yup_f32": matched,
        "matched_closed_yup_f32": closed,
        "matched_closed_skin_delta_yup_f64": closed_delta,
        "ocular_indices_i32": indices,
        "legacy_ocular_yup_f32": legacy[indices],
        "matched_ocular_yup_f32": matched[indices],
        "movable_mask_bool": movable,
    }
    meta = {
        "schema": "morphstage.private-eye-gaze-diagnostic.v1",
        "fixture": {
            "actor": "athletic", "candidate": 138, "scale": 1.0,
            "gaze_yaw_deg": 5.0, "gaze_flex_deg": 3.0,
            "pose": "fixed idle fixture, t=0, matched eye bind only",
            "coordinate_space": "actual posed GNM, Y-up metres, before world placement",
            "legacy_open_quality_accepted": False,
            "production_approved": False,
        },
        "inputs": {
            "weights_sha256": _digest_file(weights),
            "decoder_sha256": _digest_file(decoder),
            "body_manifest_sha256": _digest_file(asset_dir / "body.json"),
            "body_bin_sha256": _digest_file(asset_dir / "body.bin"),
            "parts_bin_sha256": _digest_file(asset_dir / "parts.bin"),
            "rig_sha256": _digest_file(asset_dir / "rig.json"),
        },
        "gate": {
            "dense_frame_gate": True,
            "matched_open": open_gate,
            "matched_closed": closed_gate,
            "rounded_closure_visible_cornea_samples": visible,
            "view_order": ["-15 left", "-15 right", "0 left", "0 right",
                           "15 left", "15 right"],
            "legacy_to_matched_nonocular_max_m": 0.0,
            "closed_to_matched_nonmovable_max_m": 0.0,
            "closed_to_matched_ocular_max_m": 0.0,
            "skin_delta_outside_movable_max_m": 0.0,
            "ocular_vertex_count": int(ocular.sum()),
            "movable_skin_vertex_count": int(movable.sum()),
        },
        "arrays": {
            name: {"shape": list(value.shape), "dtype": str(value.dtype),
                   "sha256": _digest_array(value)}
            for name, value in arrays.items()
        },
        "private": True,
        "warning": "Contains actual official GNM posed geometry. Do not commit or upload.",
    }
    return arrays, meta


def write_private_npz(path: Path, arrays: dict, meta: dict) -> str:
    # O_EXCL refuses existing files and symlinks. Private directory plus
    # mode 0600 prevents routine external access. No transfer or Git action.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as handle:
            metadata_text = json.dumps(meta, separators=(",", ":"))
            np.savez_compressed(handle, **arrays, metadata_json=np.asarray(metadata_text))
            handle.flush()
            os.fsync(handle.fileno())
        if os.name == 'posix' and stat.S_IMODE(path.stat().st_mode) & 0o077:
            raise RuntimeError('Private NPZ has unexpected access permissions')
        # Verify actual persisted arrays and parseable metadata before success.
        with np.load(path, allow_pickle=False) as archived:
            if set(archived.files) != {*arrays, "metadata_json"}:
                raise RuntimeError("Private NPZ did not preserve the exact fields")
            if archived["metadata_json"].item() != metadata_text:
                raise RuntimeError("Private NPZ metadata read-back differs")
            for name, value in arrays.items():
                read_back = archived[name]
                if (read_back.shape != value.shape or read_back.dtype != value.dtype
                        or _digest_array(read_back) != _digest_array(value)):
                    raise RuntimeError(f"Private NPZ array read-back differs: {name}")
        return _digest_file(path)
    except BaseException:
        # The exclusively created output is ours; never delete an existing file.
        path.unlink(missing_ok=True)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", required=True, type=Path)
    parser.add_argument("--decoder", required=True, type=Path)
    parser.add_argument("--asset-dir", required=True, type=Path)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--private-output-dir", type=Path)
    output.add_argument("--check-only", action="store_true", help="No filesystem output")
    args = parser.parse_args()
    weights = args.weights.resolve(strict=True)
    decoder = args.decoder.resolve(strict=True)
    asset_dir = args.asset_dir.resolve(strict=True)
    if not weights.is_file() or not decoder.is_file() or not asset_dir.is_dir():
        raise ValueError("Use the already verified local weights/decoder/asset pack")
    path = None
    if not args.check_only:
        path = private_output_path(
            args.private_output_dir,
            forbidden=(ROOT, weights.parent, decoder.parent, asset_dir),
        )
    run = _run_exact_fixture(weights, decoder, asset_dir)
    arrays, meta = collect_fixture(run, weights=weights, decoder=decoder, asset_dir=asset_dir)
    # stdout contains evidence only, never raw coordinates.
    summary = {"status": "passed", "check_only": bool(args.check_only), "gate": meta["gate"]}
    if path is not None:
        summary["output_filename"] = OUTPUT_NAME
        summary["output_sha256"] = write_private_npz(path, arrays, meta)
    print("PRIVATE_MATCHED_EYE_EXPORT", json.dumps(summary, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
