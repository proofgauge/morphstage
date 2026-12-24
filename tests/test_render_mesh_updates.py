"""Renderer update control-flow regression; actual bpy is a separate local gate."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))
from lib.gnm_scene import _update_evaluated_surface  # noqa: E402


class Polygons(list):
    def foreach_get(self, name, target):
        assert name == "vertices"
        target[:] = [i for p in self for i in p.vertices]


class Mesh:
    def __init__(self, name):
        self.name = name
        self.materials = []
        self.vertices = []
        self.polygons = Polygons()
        self.users = 0
        self.updates = 0

    def from_pydata(self, verts, edges, faces):
        assert not edges
        self.vertices = [SimpleNamespace(co=tuple(v)) for v in verts]
        self.polygons = Polygons(SimpleNamespace(vertices=tuple(f), use_smooth=False) for f in faces)

    def update(self):
        self.updates += 1


class Object:
    name = "test garment"

    def __init__(self, mesh):
        self._data = mesh
        mesh.users += 1

    @property
    def data(self):
        return self._data

    @data.setter
    def data(self, mesh):
        self._data.users -= 1
        self._data = mesh
        mesh.users += 1


@pytest.fixture
def sample(monkeypatch):
    made, removed = [], []

    def new(name):
        mesh = Mesh(name)
        made.append(mesh)
        return mesh

    monkeypatch.setitem(sys.modules, "bpy", SimpleNamespace(data=SimpleNamespace(meshes=SimpleNamespace(new=new, remove=removed.append))))
    xyz = np.array([[0., 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]])
    mesh = Mesh("original")
    mesh.from_pydata(xyz, [], [(0, 1, 2)])
    material = object()
    mesh.materials.append(material)
    return Object(mesh), xyz, material, made, removed


def test_same_topology_updates_coordinates_without_allocating(sample):
    obj, xyz, material, made, removed = sample
    original = obj.data
    _update_evaluated_surface(obj, xyz + 2, np.array([0, 1, 2]))
    assert obj.data is original and made == removed == []
    assert obj.data.vertices[0].co == (2., -2., 2.)
    assert obj.data.materials == [material]


def test_changes_in_indices_or_vertex_count_refresh_mesh_without_losing_material(sample):
    obj, xyz, material, made, removed = sample
    original = obj.data
    _update_evaluated_surface(obj, xyz + 3, np.array([0, 2, 3]))
    assert obj.data is made[0] and removed == [original]
    assert obj.data.polygons[0].vertices == (0, 2, 3)
    assert obj.data.materials == [material]
    first_replacement = obj.data
    _update_evaluated_surface(obj, np.r_[xyz, [[2, 2, 2]]], np.array([0, 2, 3, 0, 3, 4]))
    assert len(obj.data.vertices) == 5 and len(obj.data.polygons) == 2
    assert obj.data.materials == [material] and all(p.use_smooth for p in obj.data.polygons)
    assert removed == [original, first_replacement]


def test_invalid_topology_does_not_reuse_silent_stale_mesh(sample):
    obj, xyz, _, made, removed = sample
    original = obj.data
    with pytest.raises(ValueError, match="Invalid evaluated surface topology"):
        _update_evaluated_surface(obj, xyz, np.array([0, 1, 99]))
    assert obj.data is original and made == removed == []


def test_existing_hair_and_beard_route_to_topology_aware_update(monkeypatch):
    """Regression for the old outer vertex-count guard (no Blender mock pass claim)."""
    from lib import gnm_scene

    character = {"id": "hero"}
    builder = gnm_scene.GnmScene()
    hair = SimpleNamespace(data=SimpleNamespace(vertices=[0]))
    beard = SimpleNamespace(data=SimpleNamespace(vertices=[0, 1, 2, 3]))
    builder.objects = {"hair": hair, "beard": beard}
    hair_pos = np.zeros((3, 3), dtype=np.float32)
    beard_pos = np.zeros((6, 3), dtype=np.float32)
    hair_idx = np.array([0, 1, 2])
    beard_idx = np.array([0, 1, 2, 3, 4, 5])
    evaluated = {"id": "hero", "body": np.zeros((1, 3)), "hair": hair_pos,
                 "hair_indices": hair_idx, "beard": beard_pos, "beard_indices": beard_idx,
                 "layers": []}
    monkeypatch.setattr(gnm_scene, "cast_members", lambda _: [character])
    monkeypatch.setattr(gnm_scene, "evaluate_character", lambda *_: evaluated)
    called = []
    monkeypatch.setattr(gnm_scene, "_update_evaluated_surface", lambda obj, pos, idx: called.append((obj, pos, idx)))
    builder.update({}, 0.7916666667)
    assert len(called) == 2
    assert called[0][0] is hair and called[0][1] is hair_pos and called[0][2] is hair_idx
    assert called[1][0] is beard and called[1][1] is beard_pos and called[1][2] is beard_idx
