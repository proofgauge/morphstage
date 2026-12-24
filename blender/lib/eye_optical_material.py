"""Same authored region BSDFs; only the boundary weights are continuous."""
from .eye_optics import expanded_eye_directions, optical_cos_edges


def install_continuous_eye_material(obj, asset):
    import bpy
    optics=asset["eye_optics"]
    local=expanded_eye_directions(optics,asset["masks"])
    attr=obj.data.attributes.new(name="MS_EyeLocalOptical",type="FLOAT_VECTOR",domain="POINT")
    attr.data.foreach_set("vector",local.ravel())
    originals=list(obj.data.materials)
    if len(originals)!=3:raise ValueError("Expected existing three eye materials")
    material=bpy.data.materials.new(obj.name+"_Boundary");material.use_nodes=True
    nodes,links=material.node_tree.nodes,material.node_tree.links;nodes.clear()
    output=nodes.new("ShaderNodeOutputMaterial")
    attr_node=nodes.new("ShaderNodeAttribute");attr_node.attribute_name=attr.name
    normal=nodes.new("ShaderNodeVectorMath");normal.operation="NORMALIZE"
    links.new(attr_node.outputs["Vector"],normal.inputs[0])
    separate=nodes.new("ShaderNodeSeparateXYZ");links.new(normal.outputs["Vector"],separate.inputs[0])
    edges=optical_cos_edges(optics["angles"])
    weights=[]
    for low,high in edges:
        n=nodes.new("ShaderNodeMapRange");n.clamp=True;n.interpolation_type="SMOOTHERSTEP"
        links.new(separate.outputs["Z"],n.inputs["Value"])
        n.inputs["From Min"].default_value=float(low);n.inputs["From Max"].default_value=float(high)
        n.inputs["To Min"].default_value=0.;n.inputs["To Max"].default_value=1.
        weights.append(n.outputs["Result"])
    shaders=[]
    for m in originals:
        prev=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        dst=nodes.new("ShaderNodeBsdfPrincipled")
        for inp in prev.inputs:
            if inp.is_linked:raise ValueError("Unsupported linked eye material input")
            target=dst.inputs.get(inp.name)
            if target is not None and hasattr(inp,"default_value"):
                target.default_value=inp.default_value
        shaders.append(dst.outputs["BSDF"])
    iris=nodes.new("ShaderNodeMixShader");links.new(weights[1],iris.inputs[0])
    links.new(shaders[0],iris.inputs[1]);links.new(shaders[1],iris.inputs[2])
    pupil=nodes.new("ShaderNodeMixShader");links.new(weights[0],pupil.inputs[0])
    links.new(iris.outputs[0],pupil.inputs[1]);links.new(shaders[2],pupil.inputs[2])
    links.new(pupil.outputs[0],output.inputs["Surface"])
    # Keep original material slots for inspection; route only eye faces.
    obj.data.materials.append(material)
    for poly in obj.data.polygons:poly.material_index=len(originals)
