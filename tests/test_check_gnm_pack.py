"""Synthetic fixtures test the checker only; no model is generated or vendored."""

from __future__ import annotations

import json
import shutil
import struct
from pathlib import Path

import pytest

from tools import check_gnm_pack as checker


FIXTURE_COUNTS = (3, 5, 1)
FIXTURE_GROUPS = {"morphs": ("fixture",), "correctives": ("fixture",), "anatomy": ("fixture",)}
FIXTURE_PART_INDICES = {name: 3 for name in checker.EXPECTED_PART_INDICES}


def _check_fixture(directory):
    return checker.check_pack(
        directory, FIXTURE_COUNTS,
        expected_groups=FIXTURE_GROUPS, expected_part_indices=FIXTURE_PART_INDICES,
    )


def _write_manifest_pack(directory: Path) -> None:
    directory.mkdir(parents=True)
    # Tiny synthetic format-only fixture. These bytes do NOT model a human.
    dims = {
        "positions": ("float32", [3, 3]), "normals": ("float32", [3, 3]),
        "uvs": ("float32", [3, 2]), "indices": ("uint32", [15]),
        "skinIndex": ("uint16", [3, 4]), "skinWeight": ("float32", [3, 4]),
        "jointBind": ("float32", [1, 3]), "jointParent": ("int16", [1]),
        "boneOrient": ("float32", [1, 3, 3]),
        "morph_fixture": ("float32", [3, 3]), "corr_fixture": ("float32", [3, 3]),
        "anat_fixture": ("float32", [3]),
    }
    for name in ("skin", "eye", "cornea", "teeth", "tongue", "iris", "head"):
        dims["mask_" + name] = ("uint8", [3])

    def pack(filename, specs):
        blob = bytearray()
        table = {}
        for name, (dtype, shape) in specs.items():
            nbytes = checker.DTYPE_BYTES[dtype]
            for dimension in shape:
                nbytes *= dimension
            blob.extend(bytes((-len(blob)) % 4))
            table[name] = {
                "offset": len(blob), "bytes": nbytes, "dtype": dtype, "shape": shape,
            }
            blob.extend(bytes(nbytes))
        (directory / filename).write_bytes(blob)
        return table

    body = {
        "schema": "morphstage.gnm.v1", "source": "google/GNM Body v4", "license": "Apache-2.0",
        "vertexCount": 3, "triangleCount": 5, "jointCount": 1, "jointNames": ["fixture"],
        "morphs": ["fixture"], "correctives": ["fixture"], "anatomy": ["fixture"],
        "chunks": pack("body.bin", dims),
        "parts": pack("parts.bin", {
            "idx_" + name: ("uint32", [3])
            for name in ("skin", "eye", "cornea", "teeth", "tongue")
        }),
    }
    (directory / "body.json").write_text(json.dumps(body), encoding="utf-8")
    (directory / "rig.json").write_text(
        json.dumps({"jointNames": ["fixture"], "parents": [-1]}), encoding="utf-8",
    )
    (directory / "LICENSE.GNM.txt").write_text("Synthetic checker test only", encoding="utf-8")
    # Only a GLB-shaped header and dummy JSON chunk; not a real renderable mesh.
    (directory / "gnm_body.glb").write_bytes(
        struct.pack("<4sII", b"glTF", 2, 24) + struct.pack("<I4s", 4, b"JSON") + b"{}  "
    )


def test_missing_checkout_reports_all_required_files_without_writes(tmp_path, capsys):
    assert checker.main(["--root", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    for name in checker.REQUIRED_FILES:
        assert f"assets/gnm/{name}" in output.replace("\\", "/")
        assert f"public/gnm/{name}" in output.replace("\\", "/")
    assert not list(tmp_path.iterdir())


def test_synthetic_checker_validates_format_but_rejects_wrong_official_counts(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    hashes, errors = _check_fixture(directory)
    assert errors == []
    assert set(hashes) == set(checker.REQUIRED_FILES)
    assert all(len(digest) == 64 for digest in hashes.values())
    _, official_errors = checker.check_pack(directory)
    assert any("mesh counts" in error for error in official_errors)


def test_checker_reports_truncation_and_manifest_overlap(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    manifest = directory / "body.json"
    body = json.loads(manifest.read_text(encoding="utf-8"))
    body["chunks"]["normals"]["offset"] = body["chunks"]["positions"]["offset"]
    manifest.write_text(json.dumps(body), encoding="utf-8")
    data = directory / "parts.bin"
    data.write_bytes(data.read_bytes()[:-1])
    _, errors = _check_fixture(directory)
    assert any("overlapping" in error for error in errors)
    assert any("byte count/range" in error for error in errors)


def test_checker_reports_malformed_glb_header(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    glb = directory / "gnm_body.glb"
    glb.write_bytes(b"not a valid glb")
    _, errors = _check_fixture(directory)
    assert any("invalid GLB 2.0 header" in error for error in errors)


def test_checker_detects_mismatched_duplicate_runtime_files(tmp_path, capsys):
    source = tmp_path / "assets" / "gnm"
    studio = tmp_path / "packages" / "studio" / "public" / "gnm"
    _write_manifest_pack(source)
    studio.parent.mkdir(parents=True)
    shutil.copytree(source, studio)
    data = studio / "body.bin"
    original = data.read_bytes()
    data.write_bytes(b"\x01" + original[1:])
    assert checker.main(["--root", str(tmp_path)]) == 1
    output = capsys.readouterr().out
    assert "GNM runtime copies differ: body.bin" in output
    assert source.joinpath("body.bin").read_bytes() == original
    assert data.read_bytes() != original


def test_checker_rejects_control_missing_from_both_declared_list_and_payload(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    expected = {**FIXTURE_GROUPS, "morphs": ("fixture", "missing_control")}
    _, errors = checker.check_pack(
        directory, FIXTURE_COUNTS,
        expected_groups=expected, expected_part_indices=FIXTURE_PART_INDICES,
    )
    assert any("morphs differs from the fixed runtime control names/order" in error for error in errors)
    assert any("missing or wrong dtype/shape for morph_missing_control" in error for error in errors)


def test_checker_rejects_internally_consistent_but_incomplete_part_index_table(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    manifest = directory / "body.json"
    body = json.loads(manifest.read_text(encoding="utf-8"))
    last = body["parts"]["idx_tongue"]
    # Remove the final part's indices and edit its metadata to match exactly.
    # All offsets and sizes still agree, but the fixed required part count does not.
    part_file = directory / "parts.bin"
    part_file.write_bytes(part_file.read_bytes()[:last["offset"]])
    last["shape"] = [0]
    last["bytes"] = 0
    manifest.write_text(json.dumps(body), encoding="utf-8")
    _, errors = _check_fixture(directory)
    assert any("idx_tongue does not match the expected 3 indices" in error for error in errors)
    assert any("part index total 12; expected 15" in error for error in errors)
    assert not any("byte count/range" in error for error in errors)


def test_checker_rejects_incompatible_claimed_official_digest(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    manifest = directory / "body.json"
    body = json.loads(manifest.read_text(encoding="utf-8"))
    body["sourceWeightsSha256"] = "0" * 64
    manifest.write_text(json.dumps(body), encoding="utf-8")
    _, errors = _check_fixture(directory)
    assert any("sourceWeightsSha256 differs" in error for error in errors)


def test_optional_pupil_extension_rejects_malformed_containment(tmp_path):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    _, errors = _check_fixture(directory)
    assert errors == []  # Existing manifest without pupil remains valid.
    manifest_path = directory / "body.json"
    body = json.loads(manifest_path.read_text(encoding="utf-8"))
    data_path = directory / "body.bin"
    data = bytearray(data_path.read_bytes())
    eye = body["chunks"]["mask_eye"]["offset"]
    iris = body["chunks"]["mask_iris"]["offset"]
    data[eye:eye + 3] = b"\x01\x01\x00"
    data[iris:iris + 3] = b"\x01\x00\x00"
    # Match the existing runtime chunk alignment; malformed offsets stay invalid.
    data.extend(bytes((-len(data)) % 4))
    offset = len(data)
    data.extend(b"\x01\x00\x00")
    body["chunks"]["mask_pupil"] = {
        "offset": offset, "bytes": 3, "dtype": "uint8", "shape": [3],
    }
    manifest_path.write_text(json.dumps(body), encoding="utf-8")
    data_path.write_bytes(data)
    _, errors = _check_fixture(directory)
    assert errors == []
    data[offset:offset + 3] = b"\x00\x01\x00"
    data_path.write_bytes(data)
    _, errors = _check_fixture(directory)
    assert any("pupil/iris/eye source mask containment" in e for e in errors)
    data[offset:offset + 3] = b"\x02\x00\x00"
    data_path.write_bytes(data)
    _, errors = _check_fixture(directory)
    assert any("pupil/iris/eye source mask containment" in e for e in errors)

@pytest.mark.parametrize("bad_name", [{"eye": 1}, ["eye"]])
def test_optional_eye_checker_reports_non_string_joint_names(tmp_path, bad_name):
    directory = tmp_path / "synthetic"
    _write_manifest_pack(directory)
    manifest_path = directory / "body.json"
    body = json.loads(manifest_path.read_text(encoding="utf-8"))
    data_path = directory / "body.bin"
    data = bytearray(data_path.read_bytes())
    data.extend(bytes((-len(data)) % 4))
    offset = len(data)
    data.extend(bytes(24))
    body["chunks"]["eyeBindDeltas"] = {
        "offset": offset, "bytes": 24, "dtype": "float32", "shape": [1, 2, 3],
    }
    body["jointNames"] = ["left_eye", bad_name, "right_eye"]
    manifest_path.write_text(json.dumps(body), encoding="utf-8")
    data_path.write_bytes(data)
    _, errors = _check_fixture(directory)
    assert any("invalid jointNames list" in error for error in errors)
    assert any("ambiguous or invalid ocular bind joint contract" in error for error in errors)


def test_optional_facial_group_chunks_complete_and_declared(tmp_path):
    directory=tmp_path/"synthetic"
    _write_manifest_pack(directory)
    path=directory/"body.json"
    body=json.loads(path.read_text(encoding="utf-8"))
    spec=checker.FACIAL_GROUP_SPEC
    groups=spec["groups"]
    prefix=spec["prefix"]
    blob=bytearray((directory/"body.bin").read_bytes())
    for name in groups:
        blob.extend(bytes((-len(blob))%4))
        body["chunks"][prefix+name]={"offset":len(blob),"bytes":3,"dtype":"uint8","shape":[3]}
        blob.extend(b"\x01\x00\x01")
    body["facialGroomGroups"]=list(groups)
    body["sourceWeightsSha256"]=spec["sourceWeightsSha256"]
    (directory/"body.bin").write_bytes(blob)
    path.write_text(json.dumps(body),encoding="utf-8")
    _,errors=_check_fixture(directory)
    assert errors==[]
    # Structural mask bytes must be binary and nonempty.
    bad=bytearray(blob)
    bad[body["chunks"][prefix+groups[0]]["offset"]]=2
    (directory/"body.bin").write_bytes(bad)
    _,errors=_check_fixture(directory)
    assert any("invalid optional facial group selection" in error for error in errors)
    (directory/"body.bin").write_bytes(blob)
    del body["facialGroomGroups"]
    path.write_text(json.dumps(body),encoding="utf-8")
    _,errors=_check_fixture(directory)
    assert any("unexpected body chunks" in error for error in errors)
