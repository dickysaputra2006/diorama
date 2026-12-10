"""Polish arena Tiwah. Jalankan headless pada diorama_tiwah.blend."""
import json
import math
import random
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(bpy.data.filepath).resolve().parent.parent
ENV = bpy.data.collections["01_ENV"]
rng = random.Random(20261210)


def linear(rgb):
    return tuple(((int(rgb[i:i+2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*linear(rgb), 1)
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = mat.diffuse_color
    return mat


def smooth():
    bpy.ops.object.select_all(action="DESELECT")
    tags = ("Tiang", "Figur", "Batang", "Cabang", "Naga", "Penari", "Pengusung",
            "Penjaga", "Kerbau", "GRT_", "SPD_Bawi_Tali", "SPD_Hatue_Tali",
            "SND_Atap", "TLG_Usungan", "TLG_Tempayan", "SKR_Kain")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and any(tag in obj.name for tag in tags):
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30), keep_sharp_edges=False)


def texture():
    folder = ROOT / "blender/textures"
    folder.mkdir(exist_ok=True)
    path = folder / "tanah_512.jpg"
    noise = np.random.default_rng(42)
    axis = np.arange(512) / 512
    x, y = np.meshgrid(axis, axis)
    field = np.zeros_like(x)
    for frequency, weight in ((2, .04), (7, .035), (18, .024), (61, .016)):
        for _ in range(3):
            k, l = noise.integers(-frequency, frequency+1, 2)
            field += weight * np.cos(2*np.pi*(k*x + l*y) + noise.uniform(0, 2*np.pi))
    rgba = np.ones((512, 512, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip((.88 + field[:, :, None]) * [1, .98, .95], 0, 1)
    img = bpy.data.images.new("Tanah periodik", 512, 512, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    scene = bpy.context.scene
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 80
    img.save_render(str(path), scene=scene)
    bpy.data.images.remove(img)
    image = bpy.data.images.load(str(path), check_existing=True)
    image.filepath = "//textures/tanah_512.jpg"
    return image


def ground():
    obj = bpy.data.objects["ENV_Tanah"]
    size = 400
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=32, y_subdivisions=32, size=size)
    grid = bpy.context.object
    obj.data = grid.data
    bpy.data.objects.remove(grid, do_unlink=True)
    obj.rotation_euler = (0, 0, 0)
    obj.location = (0, 0, 0)
    obj.scale = (1, 1, 1)
    mesh = obj.data
    spacing = size / 32
    for vertex in mesh.vertices:
        for axis in range(2):
            step = abs(vertex.co[axis]) / spacing
            distance = 2 * min(step, 10) + 30 * max(0, step - 10)
            vertex.co[axis] = math.copysign(distance, vertex.co[axis])
        outer = max(0, vertex.co.xy.length - 32)
        # Tanah melandai di kejauhan agar batas kisi tersembunyi di balik cakrawala.
        vertex.co.z = -0.001 * outer**2
    for loop, uv in zip(mesh.loops, mesh.uv_layers.active.data):
        uv.uv = mesh.vertices[loop.vertex_index].co.xy / 4
    mesh.update()
    attr = mesh.color_attributes.new(name="Arena", type="FLOAT_COLOR", domain="POINT")
    soil, edge, grass = [np.array(linear(c)) for c in ("B89A72","6E8B4E","5C7A40")]
    for v in mesh.vertices:
        r = v.co.xy.length
        t = np.clip((r-15)/4, 0, 1)
        color = grass if r > 19 else soil*(1-t) + edge*t
        attr.data[v.index].color = (*color*rng.uniform(.94, 1.06), 1)
    mat = material("MAT_Tanah_Grid", "FFFFFF")
    mesh.materials.clear()
    mesh.materials.append(mat)
    tree = mat.node_tree
    tree.nodes.clear()
    bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = texture()
    col = tree.nodes.new("ShaderNodeVertexColor")
    col.layer_name = attr.name
    mix = tree.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 1
    for src, dst in ((tex.outputs["Color"], mix.inputs[1]), (col.outputs["Color"], mix.inputs[2]),
                     (mix.outputs[0], bsdf.inputs["Base Color"]), (bsdf.outputs[0], out.inputs["Surface"])):
        tree.links.new(src, dst)


def relink(obj):
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    ENV.objects.link(obj)


def camera_corridors():
    data = ROOT / "web/content"
    spots = {h["id"]: Vector(tuple(float(s[:-1]) for s in h["position"].split())) for h in json.loads((data/"hotspots.json").read_text("utf8"))}
    stages = json.loads((data/"stages.json").read_text("utf8"))
    stages.append(dict(cameraOrbit="30deg 37deg 43m", cameraTarget="-6m 1.5m -3m", hotspots=list(spots)))
    lines = []
    for stage in stages:
        theta = math.radians(float(stage["cameraOrbit"].split()[0][:-3]))
        x, _, z = [float(s[:-1]) for s in stage["cameraTarget"].split()]
        end = Vector((x+100*math.sin(theta), -z-100*math.cos(theta)))
        for start in [Vector((x,-z))]+[Vector((spots[k].x,-spots[k].z)) for k in stage["hotspots"]]:
            lines.append((start,end))
    return lines


def vegetation():
    for obj in list(ENV.objects):
        if obj.name.startswith(("ENV_Rumput","ENV_Pohon")):
            bpy.data.objects.remove(obj, do_unlink=True)
    bounds = []
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name.startswith(("BAL_","SND_","SPD_","SKR_","MNJ_","BSR_","TLG_","HWN_","GRT_","WDH_")):
            corners = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
            bounds.append((min(v.x for v in corners),max(v.x for v in corners),min(v.y for v in corners),max(v.y for v in corners)))
    clumps = []
    blades = []
    for variant, color in enumerate(("5F8A45","648F49","598340")):
        verts, faces = [], []
        for i in range(3):
            angle = i*math.tau/3
            dx, dy = math.cos(angle), math.sin(angle)
            base = len(verts)
            for along, side, z in ((.02,-.05,0),(.02,.05,0),(.08,.03,.18),(.08,-.03,.18),(.15,0,.30),(.105,-.025,.24)):
                verts.append((along*dx-side*dy,along*dy+side*dx,z))
            faces.extend(tuple(base+j for j in f) for f in ((0,1,2),(0,2,3),(3,2,5),(5,2,4)))
        mesh = bpy.data.meshes.new("Bilah")
        mesh.from_pydata(verts,[],faces)
        mesh.materials.append(material("MAT_Rumput_"+str(variant),color))
        blades.append(mesh)
    for i in range(210):
        while True:
            r = rng.uniform(17,20) if i<180 else rng.uniform(6,15)
            a = rng.uniform(0,math.tau)
            x,y = r*math.cos(a),r*math.sin(a)
            if i<180 or all(math.hypot(max(l-x,0,x-h),max(b-y,0,y-t))>=1.2 for l,h,b,t in bounds):
                break
        obj = bpy.data.objects.new(f"ENV_Rumput_{i:03}",blades[i%3])
        ENV.objects.link(obj)
        clumps.append(obj)
        obj.location = (x,y,0)
        obj.rotation_euler.z = a
        obj.scale.z = rng.uniform(2/3,4/3)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in clumps:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = clumps[0]
    bpy.ops.object.join()
    merged = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    merged.name = "ENV_Rumput"
    lines = camera_corridors()
    sites = []
    for i in range(10):
        for attempt in range(10000):
            a, r = rng.uniform(0,math.tau), rng.uniform(19,20)
            p = Vector((r*math.cos(a),r*math.sin(a)))
            if any((p-q).length<3 for q in sites):
                continue
            if all((p-(s+(e-s)*max(0,min(1,(p-s).dot(e-s)/(e-s).length_squared)))).length>1.8 for s,e in lines):
                break
        else:
            raise RuntimeError("Lokasi pohon habis")
        sites.append(p)
        bpy.ops.mesh.primitive_cylinder_add(vertices=6,radius=.16,depth=1.7,location=(*p,.85))
        trunk = bpy.context.object
        trunk.data.materials.append(material("MAT_Batang","61503D"))
        parts = [trunk]
        for j in range(3):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.85,location=(p.x+.34*math.cos(j*2),p.y+.34*math.sin(j*2),1.6+.34*j))
            crown = bpy.context.object
            crown.data.materials.append(material("MAT_Tajuk","385C3B"))
            parts.append(crown)
        for part in parts:
            part.select_set(True)
        bpy.context.view_layer.objects.active = trunk
        bpy.ops.object.join()
        trunk.name = f"ENV_Pohon_{i+1:02}"
        relink(trunk)


if __name__ == "__main__":
    smooth()
    ground()
    vegetation()
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_mainfile()
