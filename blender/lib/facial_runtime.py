"""Experimental native curve lifecycle. Never substitute legacy cards on failure."""
from __future__ import annotations

from .gnm_io import groom_source_asset
from .facial_controls import REGIONS, facial_active
from .facial_groom import (prepare_facial_binding, build_facial_strands,
                           eyebrow_eye_surface_check, oral_surface_centerline_check)
from .hair_strands import make_native_hair_object, update_native_hair_object, set_native_hair_color
from .facial_position_refresh_research import attach_position_refresh


def _release_facial_object(obj, refresh=None):
    import bpy
    data=obj.data
    materials=list(data.materials)
    bpy.data.objects.remove(obj,do_unlink=True)
    if refresh is not None and refresh.users==0:
        bpy.data.node_groups.remove(refresh)
    if data.users==0:
        bpy.data.hair_curves.remove(data)
    for mat in materials:
        if mat is not None and mat.users==0:
            bpy.data.materials.remove(mat)


class FacialRuntime:
    def __init__(self):
        self.states = {}
        self.diagnostics = {}

    def drop(self, key, objects):
        state = self.states.pop(key, None)
        self.diagnostics.pop(key, None)
        if state is None:
            return
        obj = objects.pop(key, None)
        if obj is None:
            import bpy
            refresh=state["position_refresh"]
            if refresh.users==0:
                bpy.data.node_groups.remove(refresh)
            return
        _release_facial_object(obj,state["position_refresh"])

    def prune(self, active, objects):
        for key in list(self.states):
            if key not in active:
                self.drop(key, objects)
        for key in list(self.diagnostics):
            if key not in active:
                self.diagnostics.pop(key, None)

    def sync(self, evaluated, *, keys, objects, root, hidden=False):
        controls = evaluated.get('facial_controls')
        if controls is None or controls['detail'] == 'legacy' or hidden:
            for key in keys.values():
                self.drop(key, objects)
            return
        try:
            asset = groom_source_asset(evaluated)
            groups = asset.get('facial_groom_groups')
            # Preflight every region before changing any region's visible object.
            planned = {}
            for region,key in keys.items():
                if not facial_active(controls, region):
                    planned[key] = None
                    continue
                if groups is None:
                    raise ValueError('Native facial groom requires compatible semantic pack; no fallback')
                value = controls['regions'][region]
                state = self.states.get(key)
                rebuild = (state is None or key not in objects or state['source_asset'] is not asset
                           or state['density'] != value['density'])
                binding = (prepare_facial_binding(asset,groups,region,density=value['density'],present=True)
                           if rebuild else state['binding'])
                bundle = build_facial_strands(asset,evaluated['rest'],evaluated['body'],binding,length_m=value['length_m'])
                # Actual existing region-specific contact diagnostics. They do
                # not imply skin/cloth/finite-radius continuous collision safety.
                if region == 'brows':
                    contact = eyebrow_eye_surface_check(asset,evaluated['body'],bundle)
                    if contact['roots_inside'] or contact['segments_intersecting']:
                        raise ValueError('Native eyebrow intersects the actual cornea; no fallback')
                else:
                    oral = oral_surface_centerline_check(asset,groups,evaluated['body'],bundle)
                    if oral:
                        raise ValueError(f'Native {region} intersects the actual oral surface; no fallback')
                    contact = {'oral_centerline_intersections':oral}
                planned[key] = (value,binding,bundle,rebuild,contact)
            for region,key in keys.items():
                plan = planned[key]
                if plan is None:
                    self.drop(key,objects)
                    self.diagnostics[key] = {'region':region,'visible':False,'native_strands':0}
                    continue
                value,binding,bundle,rebuild,contact = plan
                if rebuild:
                    obj = make_native_hair_object('MS_NativeFacial_'+key,bundle,value['color'])
                    try:
                        refresh = attach_position_refresh(obj)
                    except Exception:
                        _release_facial_object(obj)
                        raise
                    self.drop(key,objects)
                    objects[key] = obj
                    if root is not None:
                        obj.parent = root
                        obj.pass_index = 1
                    self.states[key] = {'source_asset':asset,'density':value['density'],'binding':binding,
                                        'position_refresh':refresh}
                else:
                    obj = objects[key]
                    refresh=self.states[key]['position_refresh']
                    if (len(obj.modifiers)!=1 or obj.modifiers[0].node_group!=refresh
                            or not obj.modifiers[0].show_viewport or not obj.modifiers[0].show_render):
                        raise ValueError("Native facial evaluated-position refresh is missing")
                    update_native_hair_object(obj,bundle)
                    obj.update_tag(refresh={'DATA'})
                    set_native_hair_color(obj,value['color'])
                count = len(obj.data.curves)
                if count != bundle.strand_count:
                    raise ValueError('Native facial curve count differs from bound roots')
                self.diagnostics[key] = {'region':region,'visible':True,'native_strands':count,
                                         'native_control_points':len(obj.data.points),'nominal_length_m':value['length_m'],
                                         'area_requested_count':bundle.strand_count,'contact':contact,
                                         'contact_scope':'cornea/oral centerline diagnostics, not full skin/cloth or finite-radius safety'}
        except Exception:
            for key in keys.values():
                self.drop(key,objects)
            raise
