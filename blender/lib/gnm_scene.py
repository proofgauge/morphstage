from __future__ import annotations

from pathlib import Path

import numpy as np

from .character import cast_members, evaluate_character
from .groom_controls import native_strand_count, nominal_hair_length
from .hair_strands import prepare_scalp_binding, make_native_hair_object, update_native_hair_object, set_native_hair_color
from .hair_rest_comb import build_scalp_rest_comb
from .scalp_position_refresh_research import attach_position_refresh
from .facial_controls import REGIONS as FACE_REGIONS
from .facial_runtime import FacialRuntime
from .looks import LOOKS, canonical_look
from .materials import hex_to_rgb, photoreal_skin_material, principled, srgb_linear, update_photoreal_skin_material
from .skin_reflectance import bind_skin_attributes
from .eye_materials import eye_material_indices
from .stage import STAGE_LOOK, resolve_stage
from .wardrobe import FABRICS
from .fabric_reflectance import TEXTILES, configure_textile_bsdf


def _clear_scene() -> None:
    import bpy

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, getattr(bpy.data, "hair_curves", ()), bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for item in list(block):
            block.remove(item)
    # Only own unused research groups; never unrelated Geometry Nodes.
    for group in list(bpy.data.node_groups):
        if (group.name.startswith("MS_ScalpPositionRefresh")
                and group.get("morphstage_scalp_position_refresh_research") == True and group.users == 0):
            bpy.data.node_groups.remove(group)


def _yup_to_blender(positions: np.ndarray) -> list[tuple[float, float, float]]:
    # Studio / GNM are Y-up. Blender is Z-up: (x, y, z) -> (x, -z, y)
    return [(float(p[0]), float(-p[2]), float(p[1])) for p in positions]


def _make_mesh(name: str, positions: np.ndarray, indices: np.ndarray, material, colors: np.ndarray | None = None):
    import bpy

    mesh = bpy.data.meshes.new(name)
    verts = _yup_to_blender(positions)
    faces = [tuple(indices[i : i + 3]) for i in range(0, len(indices), 3)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if colors is not None and len(colors) == len(positions):
        attr = mesh.color_attributes.new(name="Anatomy", type="FLOAT_COLOR", domain="POINT")
        for i, col in enumerate(colors):
            attr.data[i].color = (float(col[0]), float(col[1]), float(col[2]), 1.0)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if material is not None:
        obj.data.materials.append(material)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj["morphstage_part"] = name
    return obj


def _update_mesh(obj, positions: np.ndarray) -> None:
    verts = _yup_to_blender(positions)
    mesh = obj.data
    if len(mesh.vertices) != len(verts):
        return
    for i, co in enumerate(verts):
        mesh.vertices[i].co = co
    mesh.update()


def _update_evaluated_surface(obj, positions: np.ndarray, indices: np.ndarray) -> None:
    """Refresh an existing evaluated surface, including topology changes.

    A pose-corrected wardrobe or scalp may select different source faces as
    the actor moves. A vertex-count guard alone leaves the previous surface
    in world space and can conceal an evaluator/renderer mismatch. Preserve
    the scene object and its material, but rebuild its mesh when needed.
    """
    import bpy

    mesh = obj.data
    wanted = np.asarray(indices, dtype=np.int64).reshape(-1)
    if len(wanted) % 3 or (len(wanted) and (wanted.min() < 0 or wanted.max() >= len(positions))):
        raise ValueError(f"Invalid evaluated surface topology for {obj.name}")
    same = len(mesh.vertices) == len(positions) and len(mesh.polygons) * 3 == len(wanted)
    if same:
        old = np.empty(len(wanted), dtype=np.int32)
        mesh.polygons.foreach_get("vertices", old)
        same = np.array_equal(old, wanted)
    if same:
        _update_mesh(obj, positions)
        return

    verts = _yup_to_blender(positions)
    faces = wanted.reshape(-1, 3).tolist()
    replacement = bpy.data.meshes.new(mesh.name + "_evaluated")
    try:
        replacement.from_pydata(verts, [], faces)
        replacement.update()
        for mat in mesh.materials:
            replacement.materials.append(mat)
        for poly in replacement.polygons:
            poly.use_smooth = True
    except Exception:
        bpy.data.meshes.remove(replacement)
        raise
    obj.data = replacement
    if mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def _configure_textile_material(mat, evaluated: dict, layer: dict) -> None:
    """Keep wetness updates on the existing material, with authored colors."""
    wardrobe = evaluated["wardrobe"]
    key = layer["color_key"]
    authored_key = {"accessory": "accessory_color", "leather": "leather_color"}.get(key, key)
    authored_color = wardrobe.get(authored_key, wardrobe["primary"])
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    configure_textile_bsdf(bsdf, authored_color, key in {"primary", "secondary"},
                           layer["fabric"], FABRICS[layer["fabric"]],
                           float((evaluated.get("weather") or {}).get("wetness", 0.0)))


def _fabric_material(name: str, color: str, fabric: str):
    spec = FABRICS.get(fabric, FABRICS["cotton"])
    return principled(name, color, float(spec["roughness"]), float(spec["metalness"]), 0.0)


def _skin_material(color: str, look: str):
    import bpy

    if look == "ecorche":
        mat = bpy.data.materials.new("MS_Ecorche")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        output = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Anatomy"
        bsdf.inputs["Roughness"].default_value = 0.46
        links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
        links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
        return mat
    return principled("MS_Skin", color, 0.42, 0.0, 0.18)


def _anatomy_colors(asset: dict, look: str) -> np.ndarray | None:
    if look != "ecorche":
        return None
    anatomy = asset["anatomy"]
    n = asset["positions"].shape[0]
    colors = np.zeros((n, 3), dtype=np.float32)
    bone = anatomy["bone"]
    muscle = anatomy["muscle"]
    for key in ("pectoralis", "deltoid", "rectus", "oblique", "biceps", "triceps", "quadriceps", "gastrocnemius", "trapezius", "scm"):
        if key in anatomy:
            muscle = np.maximum(muscle, anatomy[key])
    fat = anatomy["fat"]
    # Classical écorché: ivory bone, crimson muscle, warm fat, residual skin.
    colors[:, 0] = 0.72 * muscle + 0.86 * bone + 0.78 * fat + 0.55 * (1.0 - np.clip(bone + muscle + fat, 0, 1))
    colors[:, 1] = 0.22 * muscle + 0.80 * bone + 0.62 * fat + 0.38 * (1.0 - np.clip(bone + muscle + fat, 0, 1))
    colors[:, 2] = 0.18 * muscle + 0.70 * bone + 0.38 * fat + 0.30 * (1.0 - np.clip(bone + muscle + fat, 0, 1))
    # Accent landmarks
    landmark = anatomy["landmark"]
    colors[:, 0] = colors[:, 0] * (1 - 0.25 * landmark) + 0.93 * 0.25 * landmark
    colors[:, 1] = colors[:, 1] * (1 - 0.25 * landmark) + 0.90 * 0.25 * landmark
    colors[:, 2] = colors[:, 2] * (1 - 0.25 * landmark) + 0.82 * 0.25 * landmark
    return np.clip(colors, 0, 1)


def _part_indices(asset: dict, part: str) -> np.ndarray:
    parts = asset["parts"]
    if part in parts:
        return parts[part]
    return parts[f"idx_{part}"]


def _rain_cards(pairs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    verts = []
    faces = []
    cursor = 0
    width = 0.004
    for i in range(0, pairs.shape[0], 2):
        a = pairs[i]
        b = pairs[i + 1]
        side = np.array([width, 0.0, 0.0], dtype=np.float32)
        verts.extend([a - side, a + side, b + side, b - side])
        faces.extend([cursor, cursor + 1, cursor + 2, cursor, cursor + 2, cursor + 3])
        cursor += 4
    return np.asarray(verts, dtype=np.float32), np.asarray(faces, dtype=np.uint32)


class GnmScene:
    def __init__(self):
        self.objects = {}
        self.look = "photoreal"
        self.cast = []
        self._root = None
        self._hair_modes = {}
        self._hair_bindings = {}
        self._hair_colors = {}
        self._scalp_refresh = {}
        self.hair_diagnostics = {}
        self._facial_runtime = FacialRuntime()

    def _prefix(self, member_id: str, name: str) -> str:
        return name if member_id == "hero" and len(self.cast) <= 1 else f"{member_id}_{name}"

    def _drop_scalp(self, key: str) -> None:
        import bpy

        obj = self.objects.get(key)
        mode = self._hair_modes.get(key, "legacy")
        refresh = self._scalp_refresh.pop(key, None)
        if obj is not None:
            data = obj.data
            materials = list(data.materials)
            bpy.data.objects.remove(obj, do_unlink=True)
            if data.users == 0:
                if mode == "native_strands":
                    bpy.data.hair_curves.remove(data)
                else:
                    bpy.data.meshes.remove(data)
            for material in materials:
                if material is not None and material.users == 0:
                    bpy.data.materials.remove(material)
            self.objects.pop(key, None)
        if refresh is not None and refresh.users == 0:
            bpy.data.node_groups.remove(refresh)
        self._hair_modes.pop(key, None)
        self._hair_bindings.pop(key, None)
        self._hair_colors.pop(key, None)
        self.hair_diagnostics.pop(key, None)

    def _install_scalp(self, key, obj, mode, color, binding=None, refresh=None):
        # Build replacement before dropping the old owned object; on failure
        # the renderer raises rather than recording/saving a stale success.
        if self._root is not None:
            obj.parent = self._root
            obj.pass_index = 1
        self._drop_scalp(key)
        self.objects[key] = obj
        self._hair_modes[key] = mode
        self._hair_colors[key] = color
        if binding is not None:
            self._hair_bindings[key] = binding
        if refresh is not None:
            self._scalp_refresh[key] = refresh

    def _sync_scalp(self, evaluated):
        member_id = evaluated.get("id") or "hero"
        key = self._prefix(member_id, "hair")
        controls = evaluated.get("hair_controls") or {"detail":"legacy","present":True,"density":1.,"length_m":None}
        hidden = self.look in {"ecorche","sculpture_marble","sculpture_bronze"}
        obj = self.objects.get(key)
        mode = self._hair_modes.get(key, "legacy")
        if hidden or not controls["present"]:
            if obj is not None:
                self._drop_scalp(key)
            self.hair_diagnostics[key] = {"detail":controls["detail"],"native_strands":0,"visible":False}
            return
        color = (evaluated.get("colors") or {}).get("hair")
        authored_color = evaluated.get("hair_authored_color", color)
        if controls["detail"] == "legacy":
            if not len(evaluated["hair"]):
                if obj is not None:
                    self._drop_scalp(key)
                self.hair_diagnostics[key] = {"detail":"legacy","native_strands":0,"visible":False}
                return
            if obj is None or mode != "legacy":
                wet = evaluated.get("wet_hair") or {}
                mat = principled(f"MS_Hair_{member_id}", color, float(wet.get("roughness", .48)), .04, 0., float(wet.get("clearcoat",0.)))
                obj = _make_mesh(f"MS_Hair_{member_id}", evaluated["hair"], evaluated["hair_indices"], mat)
                self._install_scalp(key,obj,"legacy",authored_color)
            else:
                _update_evaluated_surface(obj,evaluated["hair"],evaluated["hair_indices"])
                # Existing legacy material behaviour is unchanged except an
                # explicitly edited authored color must not leave stale hair.
                if color is not None and authored_color != self._hair_colors.get(key,authored_color):
                    bsdf = obj.data.materials[0].node_tree.nodes.get("Principled BSDF")
                    bsdf.inputs["Base Color"].default_value = (*hex_to_rgb(color),1.)
                    self._hair_colors[key]=authored_color
            self.hair_diagnostics[key] = {"detail":"legacy","native_strands":0,"visible":True,
                                          "card_count":len(evaluated["hair"])//4}
            return
        asset = evaluated["asset"]
        wanted = native_strand_count(controls)
        binding = self._hair_bindings.get(key)
        rebuild = (obj is None or mode != "native_strands" or binding is None
                   or binding.source_positions_id != id(asset["positions"])
                   or len(binding.strand_ids) != wanted)
        if rebuild:
            binding = prepare_scalp_binding(asset, controls["density"])
        result = build_scalp_rest_comb(
            asset, evaluated["rest"], evaluated["body"], style=evaluated["hair_style"],
            length_m=controls["length_m"], binding=binding, wind=evaluated["wind_force"],
        )
        if (result.guide_inside_count or result.child_radius_gap_failures
                or result.guide_arc_min_ratio < .90 or result.guide_arc_max_ratio > 1.18):
            raise ValueError(
                "Experimental native scalp failed its local head-contact control-point check "
                f"({result.guide_inside_count} guide points, {result.child_radius_gap_failures} native radius-gap failures; "
                f"guide arc ratios {result.guide_arc_min_ratio:.3f}–{result.guide_arc_max_ratio:.3f}). "
                "No stale or fallback hair is rendered; choose legacy detail explicitly or revise the groom."
            )
        if rebuild:
            obj = make_native_hair_object(f"MS_NativeHair_{member_id}",result.bundle,color)
            try:
                refresh = attach_position_refresh(obj)
            except Exception:
                import bpy
                data = obj.data
                mat = data.materials[0]
                bpy.data.objects.remove(obj, do_unlink=True)
                if data.users == 0:
                    bpy.data.hair_curves.remove(data)
                if mat.users == 0:
                    bpy.data.materials.remove(mat)
                raise
            self._install_scalp(key,obj,"native_strands",authored_color,binding,refresh)
        else:
            refresh = self._scalp_refresh.get(key)
            if (refresh is None or len(obj.modifiers) != 1 or obj.modifiers[0].node_group != refresh
                    or not obj.modifiers[0].show_viewport or not obj.modifiers[0].show_render):
                self._drop_scalp(key)
                raise ValueError("Native scalp evaluated-position refresh is missing")
            update_native_hair_object(obj,result.bundle)
            obj.update_tag(refresh={"DATA"})
            set_native_hair_color(obj,color)
        actual = len(obj.data.curves)
        if actual != wanted:
            raise ValueError("Native hair curve count differs from requested groom")
        self.hair_diagnostics[key] = {
            "detail":"native_strands","visible":True,"native_strands":actual,
            "native_control_points":len(obj.data.points),"nominal_length_m":nominal_hair_length(controls,evaluated["hair_style"]),
            "near_head_controls":result.child_near_count,
            "local_radius_gap_failures":result.child_radius_gap_failures,
            "guide_repaired_points":result.guide_repaired_points,
            "guide_arc_ratio":[result.guide_arc_min_ratio,result.guide_arc_max_ratio],
            "head_contact_checked":"local nearest-vertex normal control-point proxy only",
        }

    @property
    def facial_diagnostics(self):
        return self._facial_runtime.diagnostics

    def _face_keys(self, member_id):
        return {r:self._prefix(member_id, "facial_"+r) for r in FACE_REGIONS}

    def _drop_legacy_beard(self, key):
        obj = self.objects.pop(key, None)
        if obj is None:
            return
        import bpy
        data = obj.data
        materials = list(data.materials)
        bpy.data.objects.remove(obj,do_unlink=True)
        if data.users == 0:
            bpy.data.meshes.remove(data)
        for mat in materials:
            if mat is not None and mat.users == 0:
                bpy.data.materials.remove(mat)

    def _sync_face(self, evaluated):
        member_id = evaluated.get("id") or "hero"
        hidden = self.look in {"ecorche","sculpture_marble","sculpture_bronze"}
        key = self._prefix(member_id,"beard")
        controls = evaluated.get("facial_controls") or {"detail":"legacy"}
        if controls["detail"] == "native_strands" or hidden:
            self._drop_legacy_beard(key)
        else:
            beard = self.objects.get(key)
            if not len(evaluated["beard"]):
                self._drop_legacy_beard(key)
            elif beard is None:
                wet = evaluated.get("wet_hair") or {}
                mat = principled(f"MS_Beard_{member_id}", evaluated["colors"]["beard"],float(wet.get("roughness",.55)),.03,0.,float(wet.get("clearcoat",0.)))
                obj = _make_mesh(f"MS_Beard_{member_id}",evaluated["beard"],evaluated["beard_indices"],mat)
                self.objects[key]=obj
                if self._root is not None:
                    obj.parent=self._root
                    obj.pass_index=1
            else:
                _update_evaluated_surface(beard,evaluated["beard"],evaluated["beard_indices"])
        self._facial_runtime.sync(evaluated,keys=self._face_keys(member_id),objects=self.objects,root=self._root,hidden=hidden)

    def _build_member(self, evaluated: dict) -> None:
        asset = evaluated["asset"]
        colors = evaluated["colors"]
        member_id = evaluated.get("id") or "hero"
        hide_clothes = self.look in {"ecorche", "sculpture_marble", "sculpture_bronze"}
        wet_skin = evaluated.get("wet_skin") or {}
        wet_hair = evaluated.get("wet_hair") or {}
        wet_fabric = evaluated.get("wet_fabric") or {}
        tag = member_id
        if self.look == "photoreal":
            skin_mat = photoreal_skin_material(
                f"MS_Skin_{tag}", colors["skin"],
                float((evaluated.get("weather") or {}).get("wetness", 0.0)),
            )
        else:
            skin_mat = _skin_material(colors["skin"], self.look)
            if self.look == "sculpture_marble":
                skin_mat = principled(f"MS_Marble_{tag}", "#e6e1d6", 0.38, 0.02, 0.08)
            elif self.look == "sculpture_bronze":
                skin_mat = principled(f"MS_Bronze_{tag}", "#6e7a62", 0.42, 0.78, 0.0)
            elif self.look != "ecorche" and wet_skin:
                skin_mat = principled(
                    f"MS_Skin_{tag}",
                    colors["skin"],
                    float(wet_skin.get("roughness", 0.42)),
                    0.0,
                    0.18,
                    float(wet_skin.get("clearcoat", 0.0)),
                )
        eye_mat = principled(f"MS_Eye_{tag}", "#f4f1ea", 0.18, 0.0, 0.05)
        iris_mat = principled(f"MS_Iris_{tag}", colors["iris"], 0.22, 0.0, 0.0)
        cornea_mat = principled(f"MS_Cornea_{tag}", "#dfe7ef", 0.04, 0.0, 0.0)
        if self.look == "photoreal":
            # The official exterior eye is an enclosing surface, not an
            # opaque blue eyeball. This is a simple clear dielectric
            # approximation; physical eye optics still need close-up QA.
            cornea_bsdf = next(n for n in cornea_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
            cornea_bsdf.inputs["Base Color"].default_value = (1.0, 1.0, 1.0, 1.0)
            cornea_bsdf.inputs["IOR"].default_value = 1.376
            transmission = cornea_bsdf.inputs.get("Transmission Weight")
            if transmission is None:
                transmission = cornea_bsdf.inputs.get("Transmission")
            if transmission is None:
                raise RuntimeError("Blender does not expose a transmissive Principled eye shader")
            transmission.default_value = 1.0
            pupil_mat = principled(f"MS_Pupil_{tag}", "#050505", 0.28, 0.0, 0.0)
            for material, color in ((eye_mat, "#f4f1ea"), (iris_mat, colors["iris"]), (pupil_mat, "#050505")):
                bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
                bsdf.inputs["Base Color"].default_value = (*srgb_linear(hex_to_rgb(color)), 1.0)
        elif hasattr(cornea_mat, "blend_method"):
            cornea_mat.blend_method = "BLEND"
        teeth_mat = principled(f"MS_Teeth_{tag}", "#f3efe4", 0.28, 0.0, 0.04)
        tongue_mat = principled(f"MS_Tongue_{tag}", "#b85b62", 0.4, 0.0, 0.12)

        body = evaluated["body"]
        anatomy = _anatomy_colors(asset, self.look)
        skin_object = _make_mesh(f"MS_Skin_{tag}", body, _part_indices(asset, "skin"), skin_mat, anatomy)
        if self.look == "photoreal":
            bind_skin_attributes(skin_object.data, asset)
        self.objects[self._prefix(member_id, "skin")] = skin_object
        eye_object = _make_mesh(
            f"MS_Eye_{tag}", body, _part_indices(asset, "eye"),
            eye_mat if self.look in {"photoreal", "ecorche"} else iris_mat,
        )
        if self.look == "photoreal":
            eye_object.data.materials.append(iris_mat)
            eye_object.data.materials.append(pupil_mat)
            labels = eye_material_indices(_part_indices(asset, "eye"), asset["masks"]["iris"], asset["masks"].get("pupil"))
            for poly, label in zip(eye_object.data.polygons, labels, strict=True):
                poly.material_index = int(label)
        self.objects[self._prefix(member_id, "eye")] = eye_object
        self.objects[self._prefix(member_id, "cornea")] = _make_mesh(f"MS_Cornea_{tag}", body, _part_indices(asset, "cornea"), cornea_mat)
        self.objects[self._prefix(member_id, "teeth")] = _make_mesh(f"MS_Teeth_{tag}", body, _part_indices(asset, "teeth"), teeth_mat)
        self.objects[self._prefix(member_id, "tongue")] = _make_mesh(f"MS_Tongue_{tag}", body, _part_indices(asset, "tongue"), tongue_mat)

        self._sync_scalp(evaluated)
        self._sync_face(evaluated)

        if not hide_clothes:
            for layer in evaluated["layers"]:
                key = layer["color_key"]
                color = colors.get(key, colors["primary"])
                layer_name = self._prefix(member_id, layer["name"])
                if layer["material"] == "metal":
                    mat = principled(f"MS_{layer_name}", color, 0.28, 0.9)
                elif layer["material"] == "leather":
                    mat = principled(f"MS_{layer_name}", colors["leather"], 0.42, 0.08)
                elif self.look == "photoreal" and layer["fabric"] in TEXTILES:
                    mat = principled(f"MS_{layer_name}", color, float(FABRICS[layer["fabric"]]["roughness"]))
                    _configure_textile_material(mat, evaluated, layer)
                else:
                    spec = FABRICS.get(layer["fabric"], FABRICS["cotton"])
                    marble = layer["fabric"] == "marble"
                    mat = principled(
                        f"MS_{layer_name}",
                        color,
                        float(wet_fabric.get("roughness", spec["roughness"])),
                        float(spec["metalness"]),
                        0.16 if marble else 0.0,
                        float(wet_fabric.get("clearcoat", 0.0)),
                    )
                self.objects[layer_name] = _make_mesh(f"MS_{layer_name}", layer["posed"], layer["indices"], mat)

    def build(self, scene: dict, time: float = 0.0):
        import bpy

        _clear_scene()
        self.objects = {}
        self._root = None
        self._hair_modes = {}
        self._hair_bindings = {}
        self._hair_colors = {}
        self._scalp_refresh = {}
        self.hair_diagnostics = {}
        self._facial_runtime = FacialRuntime()
        self.look = canonical_look(scene.get("look") or scene.get("character", {}).get("look") or scene.get("render", {}).get("look") or "photoreal")
        if self.look not in LOOKS:
            self.look = "photoreal"
        self.cast = cast_members(scene)
        first = None
        for member in self.cast:
            evaluated = evaluate_character(scene, time, member)
            if first is None:
                first = evaluated
            self._build_member(evaluated)

        rain_pos, _rain_idx = (first or {}).get("rain") or (None, None)
        if rain_pos is not None and getattr(rain_pos, "shape", (0,))[0] > 0:
            rain_mat = principled("MS_Rain", "#c5d7ea", 0.12, 0.0, 0.0, 0.4)
            cards, card_idx = _rain_cards(rain_pos)
            self.objects["rain"] = _make_mesh("MS_Rain", cards, card_idx, rain_mat)

        root = bpy.data.objects.new("morphstage_character", None)
        bpy.context.collection.objects.link(root)
        self._root = root
        for obj in self.objects.values():
            obj.parent = root
            obj.pass_index = 1
        return root, list(self.objects.values()), first

    def update(self, scene: dict, time: float) -> None:
        self.cast = cast_members(scene)
        active = {self._prefix(m.get("id") or "hero","hair") for m in self.cast}
        for key in list(self._hair_modes):
            if key not in active:
                self._drop_scalp(key)
        active_faces = {k for member in self.cast for k in self._face_keys(member.get("id") or "hero").values()}
        self._facial_runtime.prune(active_faces,self.objects)
        first = None
        for member in self.cast:
            evaluated = evaluate_character(scene, time, member)
            if first is None:
                first = evaluated
            member_id = evaluated.get("id") or "hero"
            body = evaluated["body"]
            for key in ("skin", "eye", "cornea", "teeth", "tongue"):
                obj = self.objects.get(self._prefix(member_id, key))
                if obj is not None:
                    _update_mesh(obj, body)
                    if key == "skin" and self.look == "photoreal":
                        update_photoreal_skin_material(
                            obj.data.materials[0], evaluated["colors"]["skin"],
                            float((evaluated.get("weather") or {}).get("wetness", 0.0)),
                        )
            self._sync_scalp(evaluated)
            self._sync_face(evaluated)
            for layer in evaluated["layers"]:
                obj = self.objects.get(self._prefix(member_id, layer["name"]))
                if obj is not None:
                    _update_evaluated_surface(obj, layer["posed"], layer["indices"])
                    if self.look == "photoreal" and layer["material"] == "fabric" and layer["fabric"] in TEXTILES:
                        _configure_textile_material(obj.data.materials[0], evaluated, layer)
        rain_pos, _rain_idx = (first or {}).get("rain") or (None, None)
        if "rain" in self.objects and rain_pos is not None and rain_pos.shape[0] > 0:
            cards, _idx = _rain_cards(rain_pos)
            if cards.shape[0] == len(self.objects["rain"].data.vertices):
                _update_mesh(self.objects["rain"], cards)


def add_ground(scene: dict | None = None) -> None:
    import bpy

    bpy.ops.mesh.primitive_cylinder_add(radius=16.0, depth=0.02, location=(0.0, 0.0, -0.01))
    ground = bpy.context.active_object
    ground.name = "MS_Ground"
    mat = bpy.data.materials.new("MS_Ground")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    stage = resolve_stage(scene or {})
    color = STAGE_LOOK.get(stage, STAGE_LOOK["clean_studio"])["ground"]
    wet = stage == "rainy_cobblestone"
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.28 if wet else 0.9
    ground.data.materials.append(mat)
    ground.pass_index = 0
    stage_doc = (scene or {}).get("stage") or {}
    if stage_doc.get("background"):
        ground.is_shadow_catcher = True
        if hasattr(ground, "cycles"):
            ground.cycles.is_shadow_catcher = True
    presentation = stage_doc.get("presentation") or "normal"
    if presentation in {"shadow_only", "silhouette"}:
        if presentation == "shadow_only" and bsdf:
            bsdf.inputs["Base Color"].default_value = (0.62, 0.56, 0.48, 1.0)
        if presentation == "silhouette" and bsdf:
            bsdf.inputs["Base Color"].default_value = (0.18, 0.16, 0.14, 1.0)
        bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0.0, 2.35, 2.05))
        wall = bpy.context.active_object
        wall.name = "MS_Wall"
        wall.rotation_euler = (1.57079632679, 0.0, 0.0)
        wall_mat = bpy.data.materials.new("MS_Wall")
        wall_mat.use_nodes = True
        wall_bsdf = wall_mat.node_tree.nodes.get("Principled BSDF")
        wall_color = (0.94, 0.90, 0.82) if presentation == "silhouette" else (0.86, 0.80, 0.70)
        if wall_bsdf:
            wall_bsdf.inputs["Base Color"].default_value = (wall_color[0], wall_color[1], wall_color[2], 1.0)
            wall_bsdf.inputs["Roughness"].default_value = 0.92
        wall.data.materials.append(wall_mat)
        wall.pass_index = 0
