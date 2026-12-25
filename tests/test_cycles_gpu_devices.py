"""Device selection contract, with an isolated fake Cycles device enumeration.

Real GPU rendering remains a separate hardware gate.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "blender"))

from lib.render import configure_render, cycles_device_scope, render_still


class DeviceEntries(list):
    """Blender's RNA collection removes entries by index, not value."""

    def remove(self, index):
        del self[index]


class Preferences:
    def __init__(self, available=None, prior="NONE", entries=(), unsupported=(), failures=()):
        self.available = available or {}
        self.unsupported = set(unsupported)
        self.failures = set(failures)
        self.devices = DeviceEntries(SimpleNamespace(type=t, id=i, use=u) for t, i, u in entries)
        self._backend = prior
        self.probes = []
        self.assignments = []
        self.use_preferences_save = True

    @property
    def compute_device_type(self):
        return self._backend

    @compute_device_type.setter
    def compute_device_type(self, value):
        self.assignments.append(value)
        if value in self.unsupported:
            raise TypeError("backend unsupported")
        self._backend = value

    def get_devices_for_type(self, backend):
        self.probes.append(backend)
        if backend in self.failures:
            raise RuntimeError("driver unavailable")
        entries = [("CPU", "cpu")] + [(backend, i) for i in self.available.get(backend, [])]
        for t, i in entries:
            if not any((d.type, d.id) == (t, i) for d in self.devices):
                self.devices.append(SimpleNamespace(type=t, id=i, use=t != "CPU"))
        return [d for d in self.devices if (d.type, d.id) in entries]

    def has_active_device(self):
        return any(d.type == self._backend and d.use and d.id in self.available.get(self._backend, [])
                   for d in self.devices)


def snapshot(prefs):
    return (prefs.compute_device_type, tuple((d.type, d.id, d.use) for d in prefs.devices),
            prefs.use_preferences_save)


def fake_bpy(prefs, *, background=True, addon=True):
    scene = SimpleNamespace(
        render=SimpleNamespace(engine="OLD", image_settings=SimpleNamespace(color_mode="RGB")),
        cycles=SimpleNamespace(device="CPU"))
    return SimpleNamespace(
        app=SimpleNamespace(background=background),
        context=SimpleNamespace(scene=scene, preferences=SimpleNamespace(
            addons={"cycles": SimpleNamespace(preferences=prefs)} if addon else {})))


def document(device="CPU", engine="cycles"):
    return {"render": {"engine": engine, "device": device, "samples": 12, "width": 640, "height": 480},
            "animation": {"fps": 24, "duration": 2.0}}


class GpuDeviceTests(TestCase):
    def test_cpu_and_default_do_not_probe_or_mutate_preferences(self):
        p = Preferences(prior="CUDA", entries=(("CUDA", "old", True), ("CPU", "cpu", True)))
        bpy = fake_bpy(p, addon=False)
        before = snapshot(p)
        with patch.dict(sys.modules, {"bpy": bpy}):
            default_doc = document()
            default_doc["render"].pop("device")
            for doc in (document(), default_doc):
                with cycles_device_scope(doc):
                    configure_render(doc, Path("out"))
                    self.assertEqual(bpy.context.scene.cycles.device, "CPU")
        self.assertEqual(snapshot(p), before)
        self.assertEqual(p.probes, [])
        self.assertEqual(p.assignments, [])

    def test_eevee_and_export_only_do_not_probe(self):
        p = Preferences()
        bpy = fake_bpy(p, addon=False)
        with patch.dict(sys.modules, {"bpy": bpy}):
            with cycles_device_scope(document("GPU", "eevee")):
                configure_render(document("GPU", "eevee"), Path("out"))
            self.assertEqual(bpy.context.scene.render.engine, "BLENDER_EEVEE_NEXT")
            with cycles_device_scope(document("GPU"), will_render=False):
                configure_render(document("GPU"), Path("out"), will_render=False)
            self.assertEqual(bpy.context.scene.cycles.device, "GPU")
        self.assertEqual(p.probes, [])
        self.assertEqual(p.assignments, [])

    def test_optix_preferred_and_only_fresh_gpu_ids_enabled(self):
        p = Preferences({"OPTIX": ["rtx0", "rtx1"], "CUDA": ["cuda0"]},
                        prior="CUDA", entries=(("CUDA", "cuda0", False), ("CPU", "cpu", True),
                                                 ("OPTIX", "stale", True)))
        before = snapshot(p)
        bpy = fake_bpy(p)
        with patch.dict(sys.modules, {"bpy": bpy}):
            with cycles_device_scope(document("GPU")):
                configure_render(document("GPU"), Path("out"))
                self.assertEqual(bpy.context.scene.cycles.device, "GPU")
                self.assertEqual(p.compute_device_type, "OPTIX")
                self.assertEqual({(d.type, d.id) for d in p.devices if d.use},
                                 {("OPTIX", "rtx0"), ("OPTIX", "rtx1")})
        self.assertEqual(p.probes, ["OPTIX"])
        self.assertEqual(snapshot(p), before)

    def test_cuda_fallback_if_optix_unavailable_or_driver_error(self):
        for kw in ({"unsupported": ("OPTIX",)}, {"failures": ("OPTIX",)}, {}):
            p = Preferences({"CUDA": ["cuda0"]}, **kw)
            before = snapshot(p)
            with patch.dict(sys.modules, {"bpy": fake_bpy(p)}):
                with cycles_device_scope(document("GPU")):
                    self.assertEqual(p.compute_device_type, "CUDA")
                    self.assertEqual({d.id for d in p.devices if d.use}, {"cuda0"})
            self.assertEqual(snapshot(p), before)

    def test_amd_intel_apple_capability_fallback(self):
        for backend in ("HIP", "ONEAPI", "METAL"):
            p = Preferences({backend: ["gpu"]})
            before = snapshot(p)
            with patch.dict(sys.modules, {"bpy": fake_bpy(p)}):
                with cycles_device_scope(document("GPU")):
                    self.assertEqual(p.compute_device_type, backend)
            self.assertEqual(snapshot(p), before)

    def test_no_gpu_is_error_not_cpu_fallback_even_with_stale_enabled_entry(self):
        p = Preferences(prior="CUDA", entries=(("CUDA", "gone", True), ("CPU", "cpu", True)))
        before = snapshot(p)
        bpy = fake_bpy(p)
        with patch.dict(sys.modules, {"bpy": bpy}):
            with self.assertRaisesRegex(RuntimeError, "no compatible enabled GPU"):
                with cycles_device_scope(document("GPU")):
                    self.fail("must not enter scene construction or output")
            self.assertEqual(bpy.context.scene.render.engine, "OLD")
            with self.assertRaisesRegex(RuntimeError, "no compatible enabled GPU"):
                configure_render(document("GPU"), Path("out"))
        self.assertEqual(snapshot(p), before)

    def test_restore_if_render_fails_do_not_retry_on_cpu_or_other_gpu(self):
        p = Preferences({"OPTIX": ["gpu"], "CUDA": ["gpu2"]}, prior="CUDA",
                        entries=(("CUDA", "gpu2", True), ("CPU", "cpu", True)))
        before = snapshot(p)
        with patch.dict(sys.modules, {"bpy": fake_bpy(p)}):
            with self.assertRaisesRegex(RuntimeError, "synthetic rendering failure"):
                with cycles_device_scope(document("GPU")):
                    raise RuntimeError("synthetic rendering failure")
        self.assertEqual(p.probes, ["OPTIX"])
        self.assertEqual(snapshot(p), before)

    def test_direct_gpu_rejects_cpu_mixed_configuration(self):
        p = Preferences({"CUDA": ["gpu"]}, prior="CUDA",
                        entries=(("CUDA", "gpu", True), ("CPU", "cpu", True)))
        with patch.dict(sys.modules, {"bpy": fake_bpy(p)}):
            with self.assertRaisesRegex(RuntimeError, "GPU-only"):
                configure_render(document("GPU"), Path("out"))

    def test_interactive_gpu_scope_does_not_edit_user_preferences(self):
        p = Preferences({"CUDA": ["gpu"]})
        with patch.dict(sys.modules, {"bpy": fake_bpy(p, background=False)}):
            with self.assertRaisesRegex(RuntimeError, "headless"):
                with cycles_device_scope(document("GPU")):
                    self.fail("no interactive setup")
        self.assertEqual(p.probes, [])
        self.assertEqual(p.assignments, [])

    def test_missing_cycles_addon_and_bad_device_fail_clearly(self):
        p = Preferences()
        with patch.dict(sys.modules, {"bpy": fake_bpy(p, addon=False)}):
            with self.assertRaisesRegex(RuntimeError, "add-on is unavailable"):
                with cycles_device_scope(document("GPU")):
                    self.fail("missing add-on")
            with self.assertRaisesRegex(ValueError, "CPU or GPU"):
                configure_render(document("not-a-device"), Path("out"))


    def test_gpu_frame_rechecks_device_and_cancel_is_error_without_retry(self):
        p = Preferences({"CUDA": ["gpu"]})
        bpy = fake_bpy(p)
        calls = []
        def cancelled(**kwargs):
            calls.append(kwargs)
            return {"CANCELLED"}
        bpy.ops = SimpleNamespace(render=SimpleNamespace(render=cancelled))
        with patch.dict(sys.modules, {"bpy": bpy}):
            with cycles_device_scope(document("GPU")):
                configure_render(document("GPU"), Path("out"))
                with self.assertRaisesRegex(RuntimeError, "did not finish"):
                    render_still(require_gpu=True)
                self.assertEqual(calls, [{"write_still": True}])
                bpy.context.scene.cycles.device = "CPU"
                with self.assertRaisesRegex(RuntimeError, "lost its GPU"):
                    render_still(require_gpu=True)
                self.assertEqual(len(calls), 1)
                bpy.context.scene.cycles.device = "GPU"
                p.available.clear()
                with self.assertRaisesRegex(RuntimeError, "no compatible enabled GPU"):
                    render_still(require_gpu=True)
                self.assertEqual(len(calls), 1)
        self.assertEqual(p.compute_device_type, "NONE")
        self.assertEqual(len(p.devices), 0)

    def test_cpu_frame_keeps_existing_single_render_call_without_gpu_probe(self):
        p = Preferences()
        bpy = fake_bpy(p, addon=False)
        calls = []
        bpy.ops = SimpleNamespace(render=SimpleNamespace(render=lambda **kwargs: calls.append(kwargs)))
        with patch.dict(sys.modules, {"bpy": bpy}):
            render_still()
        self.assertEqual(calls, [{"write_still": True}])
        self.assertEqual(p.probes, [])

    def test_cli_device_preflight_before_job_and_export_bypass(self):
        import morphstage_render as cli

        for fmt, skip, has_gpu, expected_probe, expected_job in (
            ("png_seq", False, False, True, False),
            ("mp4", False, True, True, True),
            ("glb", False, False, False, True),
            ("fbx", False, False, False, True),
            ("png_seq", True, False, False, True),
        ):
            p = Preferences({"CUDA": ["gpu"]} if has_gpu else {})
            before = snapshot(p)
            doc = document("GPU")
            doc["render"]["format"] = fmt
            args = SimpleNamespace(scene="scene.json", out="out", look=None, fps=None,
                                   background=None, skip_render=skip)
            with patch.dict(sys.modules, {"bpy": fake_bpy(p)}), \
                    patch.object(cli, "parse_args", return_value=args), \
                    patch.object(cli, "try_jsonschema"), \
                    patch.object(cli, "load_scene", return_value=doc), \
                    patch.object(cli, "validate_daylight_angular_diameter"), \
                    patch.object(cli.Path, "mkdir") as mkdir, \
                    patch.object(cli, "run_job") as job:
                if expected_job:
                    def check_scope(*args, **kwargs):
                        self.assertEqual(kwargs["will_render"], expected_probe)
                        if expected_probe:
                            self.assertEqual(p.compute_device_type, "CUDA")
                            self.assertTrue(p.has_active_device())
                    job.side_effect = check_scope
                    cli.main()
                    job.assert_called_once()
                    mkdir.assert_called_once()
                else:
                    with self.assertRaisesRegex(RuntimeError, "no compatible enabled GPU"):
                        cli.main()
                    job.assert_not_called()
                    mkdir.assert_not_called()
            self.assertEqual(bool(p.probes), expected_probe)
            self.assertEqual(snapshot(p), before)


if __name__ == "__main__":
    import unittest
    unittest.main()
