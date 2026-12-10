"""Bangun detail Balai (Balai Pangun Jandau) di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_balai.py

Mesh BAL_Balai lama diganti Empty "BAL_Balai" di (-11, 0, 0) + anak mesh
BAL_Tiang, BAL_Lantai, BAL_Pagar, BAL_Tangga, BAL_Atap. Semua koordinat anak
bersatuan meter dan relatif terhadap Empty induknya. Sisi terbuka menghadap +X
(ke tengah arena), tiga sisi lain berpagar. Ukuran berstatus ASUMSI (D-011);
nama Balai Pangun Jandau mengikuti Anjani (2020) lewat docs/CONTENT.md.
Material hanya Principled BSDF dengan Base Color, tanpa tekstur dan tanpa UV.
"""

import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_sandung import BOX_FACES, box, cylinder, footprint, hex_to_linear, triangle_count

COLLECTION_NAME = "02_SARANA"
ROOT_NAME = "BAL_Balai"
ROOT_LOCATION = (-11.0, 0.0, 0.0)
CHILD_NAMES = ("BAL_Tiang", "BAL_Lantai", "BAL_Pagar", "BAL_Tangga", "BAL_Atap")
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_BALAI_TRIANGLES = 1500
ROUGHNESS = 0.8
SPECULAR_LEVEL = 0.2
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_PREFIX = "SKR_"

FOOTPRINT_X = 9.0
FOOTPRINT_Y = 12.0
HALF_X = FOOTPRINT_X / 2
HALF_Y = FOOTPRINT_Y / 2

PALETTE = {
    "kayu": "#4A3526",
    "papan": "#6B4A2E",
    "rumbia": "#7A6A4A",
}

TIANG_RADIUS = 0.10
TIANG_SEGMENTS = 8
TIANG_X = (-3.6, 0.0, 3.6)
TIANG_Y = (-5.1, -1.7, 1.7, 5.1)

LANTAI_Z_TOP = 0.8
LANTAI_TEBAL = 0.08
PAPAN = 11
CELAH_PAPAN = 0.01

PAGAR_Z0 = LANTAI_Z_TOP
PAGAR_TINGGI = 0.6
PAGAR_TIANG = 0.08
PAGAR_REL_TEBAL = 0.05
PAGAR_REL_TINGGI = 0.06
PAGAR_REL_Z = (1.05, 1.30)
PAGAR_TIANG_X = (-5.96, -4.0, -2.0, 0.0, 2.0, 4.0, 5.96)
PAGAR_TIANG_Y = (4.46, 2.25, 0.0, -2.25)

TANGGA_LEBAR = 1.6
TANGGA_JUMLAH = 4
TANGGA_NAIK = 0.16
TANGGA_KEDALAMAN = 1.2
NOTCH_X0 = HALF_X - TANGGA_KEDALAMAN
NOTCH_X1 = HALF_X
NOTCH_HALF_Y = TANGGA_LEBAR / 2

RIDGE_Z = 4.2
EAVE_Z = 2.8
OVERHANG = 0.6
EAVE_X = HALF_X + OVERHANG
SLOPE = (RIDGE_Z - EAVE_Z) / EAVE_X
LAPIS_ATAP = 3
TURUN_LAPIS = 0.05
TONJOL_LAPIS = 0.08
TEBAL_LAPIS = 0.048
PAPAN_GABLE_TEBAL = 0.04

ROOF_UNDER_RIDGE = RIDGE_Z - TURUN_LAPIS * (LAPIS_ATAP - 1) - TEBAL_LAPIS
Z_EAVE_BAWAH = RIDGE_Z - TURUN_LAPIS * (LAPIS_ATAP - 1) - SLOPE * EAVE_X - TEBAL_LAPIS

# Posisi hotspot di web/content/hotspots.json (koordinat glTF) yang diperiksa
# jaraknya ke permukaan mesh Balai; ubah di kedua tempat bila posisi berubah.
HOTSPOT_CANDIDATES = (
    ("balai-upacara", (-11.4, 2.4, 6.3)),
    ("basir", (-7.0, 1.0, -2.0)),
    ("garantung", (-7.0, 1.0, 2.0)),
)
CLOSED_SOLIDS = CHILD_NAMES

MATERIALS = {}


def fail(message):
    print(f"GAGAL: {message}")
    raise RuntimeError(message)


def material(name, palette_key):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        fail(f"Material '{name}' tidak punya node Principled BSDF")
    color = (*hex_to_linear(PALETTE[palette_key]), 1.0)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = ROUGHNESS
    bsdf.inputs["Specular IOR Level"].default_value = SPECULAR_LEVEL
    mat.diffuse_color = color
    return mat


def new_object(name, parts, collection, parent):
    verts = []
    faces = []
    face_keys = []
    used_keys = []
    for part_verts, part_faces, key in parts:
        offset = len(verts)
        verts.extend(part_verts)
        for face in part_faces:
            faces.append(tuple(offset + index for index in face))
            face_keys.append(key)
        if key not in used_keys:
            used_keys.append(key)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    for key in used_keys:
        mesh.materials.append(MATERIALS[key])
    for index, polygon in enumerate(mesh.polygons):
        polygon.material_index = used_keys.index(face_keys[index])
        polygon.use_smooth = False
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    obj.location = (0.0, 0.0, 0.0)
    return obj


def atap_bawah_z(x):
    """Tinggi sisi bawah lapisan atap terendah pada jarak |x| dari bubungan."""
    return ROOF_UNDER_RIDGE - SLOPE * min(abs(x), EAVE_X)


def bagian_tiang():
    """12 tiang ulin Ø0,20 (grid 3 x 4) dari tanah sampai sisi bawah atap."""
    parts = []
    for x in TIANG_X:
        tinggi = atap_bawah_z(x)
        for y in TIANG_Y:
            verts, faces = cylinder((x, y), 0.0, tinggi, TIANG_RADIUS, TIANG_SEGMENTS)
            parts.append((verts, faces, "kayu"))
    return parts


def bagian_lantai():
    """Papan 0,08 m di z=0,8 dengan 10 alur 0,01 m; lubang tangga di tengah sisi +X."""
    parts = []
    lebar_papan = (FOOTPRINT_X - CELAH_PAPAN * (PAPAN - 1)) / PAPAN
    langkah = lebar_papan + CELAH_PAPAN
    for index in range(PAPAN):
        x0 = -HALF_X + index * langkah
        x1 = x0 + lebar_papan
        segmen = ((-HALF_Y, HALF_Y),)
        if x0 < NOTCH_X1 and x1 > NOTCH_X0:
            segmen = ((-HALF_Y, -NOTCH_HALF_Y), (NOTCH_HALF_Y, HALF_Y))
        for y0, y1 in segmen:
            center = ((x0 + x1) / 2, (y0 + y1) / 2, LANTAI_Z_TOP - LANTAI_TEBAL / 2)
            verts, faces = box(center, (x1 - x0, y1 - y0, LANTAI_TEBAL))
            parts.append((verts, faces, "papan"))
    return parts


def bagian_pagar():
    """Pagar kayu 0,6 m di atas lantai pada sisi -X, +Y, -Y; sisi +X terbuka."""
    parts = []
    sisi_x = -HALF_X + PAGAR_TIANG / 2
    rel_x = -HALF_X + PAGAR_REL_TEBAL / 2
    for y in PAGAR_TIANG_X:
        center = (sisi_x, y, PAGAR_Z0 + PAGAR_TINGGI / 2)
        verts, faces = box(center, (PAGAR_TIANG, PAGAR_TIANG, PAGAR_TINGGI))
        parts.append((verts, faces, "kayu"))
    for z in PAGAR_REL_Z:
        verts, faces = box((rel_x, 0.0, z), (PAGAR_REL_TEBAL, FOOTPRINT_Y, PAGAR_REL_TINGGI))
        parts.append((verts, faces, "kayu"))

    for sign in (-1, 1):
        sisi_y = sign * (HALF_Y - PAGAR_TIANG / 2)
        rel_y = sign * (HALF_Y - PAGAR_REL_TEBAL / 2)
        for x in PAGAR_TIANG_Y:
            center = (x, sisi_y, PAGAR_Z0 + PAGAR_TINGGI / 2)
            verts, faces = box(center, (PAGAR_TIANG, PAGAR_TIANG, PAGAR_TINGGI))
            parts.append((verts, faces, "kayu"))
        for z in PAGAR_REL_Z:
            verts, faces = box((0.0, rel_y, z), (FOOTPRINT_X, PAGAR_REL_TEBAL, PAGAR_REL_TINGGI))
            parts.append((verts, faces, "kayu"))
    return parts


def bagian_tangga():
    """4 anak tangga lebar 1,6 m di tengah sisi +X, naik 0,16 m per anak tangga."""
    parts = []
    kedalaman = TANGGA_KEDALAMAN / TANGGA_JUMLAH
    for index in range(TANGGA_JUMLAH):
        x_luar = NOTCH_X1 - index * kedalaman
        x_dalam = x_luar - kedalaman
        z_atas = TANGGA_NAIK * (index + 1)
        center = ((x_dalam + x_luar) / 2, 0.0, z_atas / 2)
        verts, faces = box(center, (kedalaman, TANGGA_LEBAR, z_atas))
        parts.append((verts, faces, "kayu"))
    return parts


def bagian_gable(sign):
    """Papan penutup segitiga ujung atap (tebal 0,04 m ke arah dalam)."""
    y_luar = sign * HALF_Y
    y_dalam = y_luar - sign * PAPAN_GABLE_TEBAL
    verts = [
        (-EAVE_X, y_luar, Z_EAVE_BAWAH),
        (EAVE_X, y_luar, Z_EAVE_BAWAH),
        (0.0, y_luar, ROOF_UNDER_RIDGE),
        (-EAVE_X, y_dalam, Z_EAVE_BAWAH),
        (EAVE_X, y_dalam, Z_EAVE_BAWAH),
        (0.0, y_dalam, ROOF_UNDER_RIDGE),
    ]
    if sign > 0:
        faces = ((0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5))
    else:
        faces = ((0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0))
    return verts, faces


def bagian_atap():
    """Atap pelana, bubungan sejajar Y, 3 susun lapisan rumbia per sisi."""
    parts = []
    for sign in (-1, 1):
        for lapis in range(LAPIS_ATAP):
            x_eave = EAVE_X - TONJOL_LAPIS * (LAPIS_ATAP - 1 - lapis)
            z_ridge = RIDGE_Z - TURUN_LAPIS * lapis
            z_eave = z_ridge - SLOPE * x_eave
            x0 = min(0.0, sign * x_eave)
            x1 = max(0.0, sign * x_eave)
            z0 = z_ridge if x0 == 0.0 else z_eave
            z1 = z_ridge if x1 == 0.0 else z_eave
            verts = [
                (x0, -HALF_Y, z0 - TEBAL_LAPIS),
                (x1, -HALF_Y, z1 - TEBAL_LAPIS),
                (x1, HALF_Y, z1 - TEBAL_LAPIS),
                (x0, HALF_Y, z0 - TEBAL_LAPIS),
                (x0, -HALF_Y, z0),
                (x1, -HALF_Y, z1),
                (x1, HALF_Y, z1),
                (x0, HALF_Y, z0),
            ]
            parts.append((verts, BOX_FACES, "rumbia"))
    for sign in (-1, 1):
        verts, faces = bagian_gable(sign)
        parts.append((verts, faces, "papan"))
    return parts


def clear_previous():
    stale = [bpy.data.objects.get(name) for name in (ROOT_NAME, *CHILD_NAMES)]
    for obj in stale:
        if obj is None:
            continue
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    remaining = [name for name in (ROOT_NAME, *CHILD_NAMES) if bpy.data.objects.get(name) is not None]
    if remaining:
        fail("Objek lama masih ada setelah pembersihan: " + ", ".join(remaining))


def bounds_world(objects):
    points = [obj.matrix_world @ vertex.co for obj in objects for vertex in obj.data.vertices]
    low = tuple(min(point[index] for point in points) for index in range(3))
    high = tuple(max(point[index] for point in points) for index in range(3))
    return low, high


def nearest_surface(point_world, objects):
    best = None
    for obj in objects:
        local = obj.matrix_world.inverted() @ Vector(point_world)
        hit, location, _normal, _index = obj.closest_point_on_mesh(local)
        if not hit:
            continue
        distance = (obj.matrix_world @ location - Vector(point_world)).length
        if best is None or distance < best:
            best = distance
    return best


def inside_solid(point_world, objects):
    """Titik dianggap di dalam solid bila berada di belakang bidang permukaan terdekatnya."""
    for obj in objects:
        if not obj.name.startswith(CLOSED_SOLIDS):
            continue
        local = obj.matrix_world.inverted() @ Vector(point_world)
        hit, location, normal, _index = obj.closest_point_on_mesh(local)
        if not hit:
            continue
        offset = local - location
        if offset.length < 1e-6 or offset.dot(normal) < 0:
            return True
    return False


def main():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")

    collection = bpy.data.collections.get(COLLECTION_NAME)
    if collection is None:
        fail(f"Collection '{COLLECTION_NAME}' tidak ada di scene")

    clear_previous()
    for key in PALETTE:
        MATERIALS[key] = material(f"MAT_BAL_{key.capitalize()}", key)

    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = ROOT_LOCATION
    collection.objects.link(root)

    builders = (
        ("BAL_Tiang", bagian_tiang),
        ("BAL_Lantai", bagian_lantai),
        ("BAL_Pagar", bagian_pagar),
        ("BAL_Tangga", bagian_tangga),
        ("BAL_Atap", bagian_atap),
    )
    if tuple(name for name, _builder in builders) != CHILD_NAMES:
        fail("Daftar nama anak tidak cocok dengan CHILD_NAMES")

    created = []
    for name, builder in builders:
        obj = new_object(name, builder(), collection, root)
        created.append(obj)
        print(f"  {name}: {len(obj.data.vertices)} verteks, {len(obj.data.polygons)} face")

    bpy.context.view_layer.update()

    triangles = triangle_count(created)
    print(f"Balai: {triangles} segitiga (batas {MAX_BALAI_TRIANGLES})")
    if triangles > MAX_BALAI_TRIANGLES:
        fail(f"Segitiga Balai {triangles} melebihi batas {MAX_BALAI_TRIANGLES}")

    objek_rencana = [obj for obj in created if obj.name != "BAL_Atap"]
    plan_low, plan_high = bounds_world(objek_rencana)
    ukuran = (plan_high[0] - plan_low[0], plan_high[1] - plan_low[1])
    print(
        f"Footprint lantai/tiang/pagar/tangga: {ukuran[0]:.2f} x {ukuran[1]:.2f} m "
        f"(target {FOOTPRINT_X:.2f} x {FOOTPRINT_Y:.2f})"
    )
    if abs(ukuran[0] - FOOTPRINT_X) > 0.001 or abs(ukuran[1] - FOOTPRINT_Y) > 0.001:
        fail("Footprint rencana tidak sesuai target")

    low, high = bounds_world(created)
    print(
        "BBox termasuk overhang atap: "
        f"{high[0] - low[0]:.2f} x {high[1] - low[1]:.2f} x {high[2] - low[2]:.2f} m "
        f"(puncak target {RIDGE_Z})"
    )
    if abs(high[2] - low[2] - RIDGE_Z) > 0.001:
        fail(f"Puncak {high[2] - low[2]:.3f} m tidak sama dengan {RIDGE_Z} m")
    if abs((low[0] + high[0]) / 2 - ROOT_LOCATION[0]) > 0.001:
        fail("Balai tidak terpusat di root (sumbu X)")
    if abs((low[1] + high[1]) / 2 - ROOT_LOCATION[1]) > 0.001:
        fail("Balai tidak terpusat di root (sumbu Y)")

    tiang = next(obj for obj in created if obj.name == "BAL_Tiang")
    selisih = 0.0
    for x in TIANG_X:
        for y in TIANG_Y:
            pusat = Vector((x, y, 0.0))
            puncak = max(
                vertex.co.z
                for vertex in tiang.data.vertices
                if (Vector((vertex.co.x, vertex.co.y, 0.0)) - pusat).length < TIANG_RADIUS + 0.001
            )
            selisih = max(selisih, abs(atap_bawah_z(x) - puncak))
    print(f"Tiang {len(TIANG_X) * len(TIANG_Y)} buah, puncak menyentuh sisi bawah atap (selisih maks {selisih:.3f} m)")
    if selisih > 0.001:
        fail(f"Puncak tiang tidak menyentuh atap (selisih {selisih:.3f} m)")

    exported = []
    for name in EXPORT_COLLECTIONS:
        export_collection = bpy.data.collections.get(name)
        if export_collection is None:
            fail(f"Collection '{name}' tidak ada di scene")
        exported.extend(export_collection.objects)
    print(f"Scene (01_ENV + 02_SARANA + 03_PERLENGKAPAN): {triangle_count(exported)} segitiga, {len(exported)} objek")

    print("Clearance XY (radius bbox <= 17.5 m, titik terdekat >= 6.0 m dari pusat):")
    clearance_ok = True
    for name, radius, nearest in footprint(exported):
        if name.startswith(CLEARANCE_SKIP_PREFIX):
            continue
        radius_ok = radius <= MAX_RADII
        if name.startswith("MNJ_"):
            print(f"  {name}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat dikecualikan (lingkar Manganjan r 4 m)")
            clearance_ok = clearance_ok and radius_ok
            continue
        if name.startswith(CENTER_PREFIX):
            nearest_ok = True
            nearest_text = "dikecualikan (poros di pusat)"
        else:
            nearest_ok = nearest >= MIN_NEAREST
            nearest_text = f"{nearest:.2f} m {'PASS' if nearest_ok else 'FAIL'}"
        clearance_ok = clearance_ok and radius_ok and nearest_ok
        print(f"  {name}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat {nearest_text}")
    if not clearance_ok:
        fail("Clearance tidak memenuhi kriteria")

    print("Hotspot (glTF x, y, z -> Blender x, -z, y):")
    tenggelam = []
    for hotspot_id, point in HOTSPOT_CANDIDATES:
        world = Vector((point[0], -point[2], point[1]))
        distance = nearest_surface(world, created)
        sunken = inside_solid(world, created)
        terbaca = tuple(round(value, 2) for value in world)
        jarak = "n/a" if distance is None else f"{distance:.3f} m"
        print(f"  {hotspot_id}: {point} -> {terbaca} | jarak ke permukaan {jarak} | di dalam solid: {sunken}")
        if sunken:
            tenggelam.append(hotspot_id)
    if tenggelam:
        fail("Hotspot tenggelam di dalam mesh: " + ", ".join(tenggelam))

    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)
