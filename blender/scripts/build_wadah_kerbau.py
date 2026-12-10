"""Bangun peti wadah tulang dan kerbau kurban di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_wadah_kerbau.py

Silinder WDH_Wadah_Tulang lama diganti Empty "WDH_Wadah_Tulang" di lantai Balai
+ anak mesh (Peti, Tutup, Pita, Kain). HWN_Kerbau adalah satu mesh low-poly
yang berdiri tenang tanpa luka/darah/tombak, dengan tali rotan ke tali tambatan
Sapundu Bawi. Ukuran berstatus ASUMSI (D-011, D-033, D-034); material hanya
Principled Base Color, tanpa tekstur dan tanpa UV.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_balai import LANTAI_Z_TOP, ROOT_LOCATION as BALAI_LOCATION, TIANG_RADIUS, TIANG_X, TIANG_Y
from build_sandung import BOX_FACES, box, footprint, hex_to_linear, triangle_count

WDH_COLLECTION = "03_PERLENGKAPAN"
SARANA_COLLECTION = "02_SARANA"
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_PETI_TRIANGLES = 600
MAX_KERBAU_TRIANGLES = 1500
ROUGHNESS = 0.8
SPECULAR_LEVEL = 0.2
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_PREFIX = "SKR_"

PALETTE = {
    "kayu": "#6B4A2E",
    "pita": "#B0302A",
    "kain": "#EDE6D6",
    "kulit": "#3B3633",
    "tanduk": "#CFC6B0",
    "kuku": "#2A2420",
    "rotan": "#8A6A3A",
}

WDH_NAME = "WDH_Wadah_Tulang"
WDH_CHILDREN = ("WDH_Peti", "WDH_Tutup", "WDH_Pita", "WDH_Kain")
WDH_LOCATION = (-8.4, 3.4, 0.88)
PETI = (0.90, 0.45, 0.45)
PETI_BAWAH = LANTAI_Z_TOP - WDH_LOCATION[2]
TUTUP_TEBAL = 0.05
TUTUP_TONJOL = 0.03
PITA_TINGGI = 0.08
PITA_TONJOL = 0.01
KAIN_TEBAL = 0.012
KAIN_JUNTAI = 0.15
MIN_TIANG = 0.5

KERBAU_NAME = "HWN_Kerbau"
KERBAU_LOCATION = (4.2, 8.2, 0.0)
SAPUNDU_BAWI = "SPD_Bawi"
X_RUMP = -1.10
X_MUZZLE = 1.30
TINGGI_BAHU = 1.40
BADAN = (
    ((-1.10, 0.0, 1.06), 0.72, 0.42, (-0.45, 0.0, 1.02), 0.88, 0.50),
    ((-0.45, 0.0, 1.02), 0.88, 0.50, (0.10, 0.0, 0.99), 1.00, 0.58),
    ((0.10, 0.0, 0.99), 1.00, 0.58, (0.55, 0.0, 1.091), 0.90, 0.62),
    ((0.55, 0.0, 1.091), 0.90, 0.62, (0.66, 0.0, 1.08), 0.72, 0.54),
)
LEHER = ((0.60, 0.0, 1.08), 0.70, 0.52, (0.86, 0.0, 1.15), 0.46, 0.42)
KEPALA = ((0.86, 0.0, 1.20), 0.46, 0.34, (1.14, 0.0, 1.17), 0.38, 0.30)
MONCONG = ((1.14, 0.0, 1.19), 0.34, 0.26, (1.30, 0.0, 1.19), 0.26, 0.22)
KAKI = ((0.40, 0.30), (0.40, -0.30), (-0.85, 0.30), (-0.85, -0.30))
KAKI_ATAS, KAKI_BAWAH = 0.86, 0.08
KAKI_RADIUS_ATAS, KAKI_RADIUS_BAWAH = 0.10, 0.075
KAKI_SEGMEN = 6
KUKU_BAWAH, KUKU_ATAS = 0.0, 0.08
KUKU_RADIUS_BAWAH, KUKU_RADIUS_ATAS = 0.085, 0.078
EKOR = (
    ((-1.08, 0.0, 1.20), 0.08, (-1.32, 0.0, 1.00), 0.06),
    ((-1.32, 0.0, 1.00), 0.06, (-1.38, 0.0, 0.74), 0.05),
    ((-1.38, 0.0, 0.74), 0.11, (-1.38, 0.0, 0.60), 0.11),
)
TANDUK = (
    ((1.00, 0.10, 1.34), 0.075, (0.98, 0.26, 1.37), 0.062),
    ((0.98, 0.26, 1.37), 0.062, (0.92, 0.40, 1.42), 0.050),
    ((0.92, 0.40, 1.42), 0.050, (0.85, 0.483, 1.49), 0.039),
    ((0.85, 0.483, 1.49), 0.039, (0.76, 0.532, 1.56), 0.028),
    ((0.76, 0.532, 1.56), 0.028, (0.68, 0.542, 1.63), 0.014),
)
TELINGA = (((0.99, 0.16, 1.27), 0.09, 0.04, (0.93, 0.31, 1.26), 0.07, 0.03),)
LEHER_TALI = (0.74, 0.0, 0.94)
TALI_TEBAL = 0.035
TALI_SAG = 0.06
TALI_SEGMEN = 4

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


def seg(p0, p1, w0, h0, w1, h1):
    """Prisma antara dua titik; penampang persegi w x h, boleh meruncing ke ujung."""
    awal = Vector(p0)
    akhir = Vector(p1)
    arah = akhir - awal
    if arah.length < 1e-6:
        fail("Segmen dengan panjang nol")
    arah.normalize()
    bantu = Vector((0.0, 0.0, 1.0)) if abs(arah.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = bantu.cross(arah).normalized()
    v = arah.cross(u)
    verts = []
    for titik, lebar, tinggi in ((awal, w0, h0), (akhir, w1, h1)):
        verts.extend(
            [
                titik - u * (lebar / 2) - v * (tinggi / 2),
                titik + u * (lebar / 2) - v * (tinggi / 2),
                titik + u * (lebar / 2) + v * (tinggi / 2),
                titik - u * (lebar / 2) + v * (tinggi / 2),
            ]
        )
    return [tuple(vertex) for vertex in verts], BOX_FACES


def putar_z(point, kosinus, sinus):
    x, y, z = point
    return (x * kosinus - y * sinus, x * sinus + y * kosinus, z)


def silinder(p0, p1, r0, r1, segments):
    """Prisma bulat bersegi `segments` antara dua titik, mengecil dari r0 ke r1."""
    awal = Vector(p0)
    akhir = Vector(p1)
    arah = akhir - awal
    if arah.length < 1e-6:
        fail("Silinder dengan panjang nol")
    arah.normalize()
    bantu = Vector((0.0, 0.0, 1.0)) if abs(arah.z) < 0.9 else Vector((1.0, 0.0, 0.0))
    u = bantu.cross(arah).normalized()
    v = arah.cross(u)
    verts = []
    for titik, radius in ((awal, r0), (akhir, r1)):
        for index in range(segments):
            sudut = 2 * math.pi * index / segments
            verts.append(titik + u * (radius * math.cos(sudut)) + v * (radius * math.sin(sudut)))
    faces = []
    for index in range(segments):
        berikut = (index + 1) % segments
        faces.append((index, berikut, segments + berikut, segments + index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(range(segments, 2 * segments)))
    return [tuple(vertex) for vertex in verts], tuple(faces)


def bagian_peti():
    center = (0.0, 0.0, PETI_BAWAH + PETI[2] / 2)
    return [(*box(center, PETI), "kayu")]


def bagian_tutup():
    center = (0.0, 0.0, PETI_BAWAH + PETI[2] + TUTUP_TEBAL / 2)
    ukuran = (PETI[0] + 2 * TUTUP_TONJOL, PETI[1] + 2 * TUTUP_TONJOL, TUTUP_TEBAL)
    return [(*box(center, ukuran), "kayu")]


def bagian_pita():
    center = (0.0, 0.0, PETI_BAWAH + PETI[2] / 2)
    ukuran = (PETI[0] + 2 * PITA_TONJOL, PETI[1] + 2 * PITA_TONJOL, PITA_TINGGI)
    return [(*box(center, ukuran), "pita")]


def bagian_kain():
    """Kain di tengah tutup: menjuntai 0,15 m rata di kedua sisi panjang, ujung pendek tidak menjuntai."""
    atas = PETI_BAWAH + PETI[2] + TUTUP_TEBAL
    bawah = atas - KAIN_JUNTAI
    kain_atas = atas + KAIN_TEBAL
    panjang = PETI[0] - 0.10
    sisi = PETI[1] / 2 + TUTUP_TONJOL + KAIN_TEBAL / 2 + 0.002
    parts = [(*box((0.0, 0.0, atas + KAIN_TEBAL / 2), (panjang, 2 * sisi + KAIN_TEBAL, KAIN_TEBAL)), "kain")]
    for sign in (-1, 1):
        center = (0.0, sign * sisi, (kain_atas + bawah) / 2)
        parts.append((*box(center, (panjang, KAIN_TEBAL, kain_atas - bawah)), "kain"))
    return parts


def bagian_kerbau(kosinus, sinus, tali_awal, tali_akhir):
    parts = []
    ukur = {"badan": [], "moncong": [], "tanduk": []}

    def tambah(verts, faces, key, grup=None, putar=True):
        if grup is not None:
            ukur[grup].extend(verts)
        if putar:
            verts = [putar_z(vertex, kosinus, sinus) for vertex in verts]
        parts.append((verts, faces, key))

    for p0, w0, h0, p1, w1, h1 in BADAN:
        tambah(*seg(p0, p1, w0, h0, w1, h1), "kulit", "badan")
    tambah(*seg(LEHER[0], LEHER[3], LEHER[1], LEHER[2], LEHER[4], LEHER[5]), "kulit", "badan")
    tambah(*seg(KEPALA[0], KEPALA[3], KEPALA[1], KEPALA[2], KEPALA[4], KEPALA[5]), "kulit", "badan")
    tambah(*seg(MONCONG[0], MONCONG[3], MONCONG[1], MONCONG[2], MONCONG[4], MONCONG[5]), "kulit", "moncong")

    for x, y in KAKI:
        tambah(*silinder((x, y, KAKI_ATAS), (x, y, KAKI_BAWAH), KAKI_RADIUS_ATAS, KAKI_RADIUS_BAWAH, KAKI_SEGMEN), "kulit")
        tambah(*silinder((x, y, KUKU_BAWAH), (x, y, KUKU_ATAS), KUKU_RADIUS_BAWAH, KUKU_RADIUS_ATAS, KAKI_SEGMEN), "kuku")

    for p0, w0, p1, w1 in EKOR:
        tambah(*seg(p0, p1, w0, w0, w1, w1), "kulit")

    for sign in (-1, 1):
        for p0, w0, p1, w1 in TANDUK:
            awal = (p0[0], sign * p0[1], p0[2])
            akhir = (p1[0], sign * p1[1], p1[2])
            tambah(*seg(awal, akhir, w0, w0, w1, w1), "tanduk", "tanduk")
        for p0, w0, h0, p1, w1, h1 in TELINGA:
            awal = (p0[0], sign * p0[1], p0[2])
            akhir = (p1[0], sign * p1[1], p1[2])
            tambah(*seg(awal, akhir, w0, h0, w1, h1), "kulit")

    awal = Vector(tali_awal)
    akhir = Vector(tali_akhir)
    posisi = []
    for index in range(TALI_SEGMEN + 1):
        t = index / TALI_SEGMEN
        titik = awal.lerp(akhir, t)
        titik.z -= TALI_SAG * math.sin(math.pi * t)
        posisi.append(titik - Vector(KERBAU_LOCATION))
    for index in range(TALI_SEGMEN):
        tambah(*seg(posisi[index], posisi[index + 1], TALI_TEBAL, TALI_TEBAL, TALI_TEBAL, TALI_TEBAL), "rotan", putar=False)
    return parts, ukur


def clear_previous():
    for name in (WDH_NAME, *WDH_CHILDREN, KERBAU_NAME):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    remaining = [name for name in (WDH_NAME, *WDH_CHILDREN, KERBAU_NAME) if bpy.data.objects.get(name) is not None]
    if remaining:
        fail("Objek lama masih ada setelah pembersihan: " + ", ".join(remaining))


def bounds_world(objects):
    points = [obj.matrix_world @ vertex.co for obj in objects for vertex in obj.data.vertices]
    low = tuple(min(point[index] for point in points) for index in range(3))
    high = tuple(max(point[index] for point in points) for index in range(3))
    return low, high


def jarak_ke_permukaan(point_world, objects):
    terdekat = None
    for obj in objects:
        local = obj.matrix_world.inverted() @ Vector(point_world)
        hit, location, _normal, _index = obj.closest_point_on_mesh(local)
        if not hit:
            continue
        jarak = (obj.matrix_world @ location - Vector(point_world)).length
        if terdekat is None or jarak < terdekat:
            terdekat = jarak
    return terdekat


def di_dalam_solid(point_world, objects):
    for obj in objects:
        local = obj.matrix_world.inverted() @ Vector(point_world)
        hit, location, normal, _index = obj.closest_point_on_mesh(local)
        if not hit:
            continue
        offset = local - location
        if offset.length < 1e-6 or offset.dot(normal) < 0:
            return True
    return False


# Posisi hotspot di web/content/hotspots.json (koordinat glTF) yang diperiksa
# jaraknya ke permukaan objek baru; ubah di kedua tempat bila posisi berubah.
HOTSPOT_CANDIDATES = (
    ("wadah-tulang", (-8.4, 1.42, -3.4)),
    ("hewan-kurban", (4.02, 1.50, -8.36)),
)


def main():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")

    wdh_collection = bpy.data.collections.get(WDH_COLLECTION)
    sarana_collection = bpy.data.collections.get(SARANA_COLLECTION)
    if wdh_collection is None or sarana_collection is None:
        fail(f"Collection '{WDH_COLLECTION}' atau '{SARANA_COLLECTION}' tidak ada di scene")

    clear_previous()
    for key in PALETTE:
        kode = "WDH" if key in ("kayu", "pita", "kain") else "HWN"
        MATERIALS[key] = material(f"MAT_{kode}_{key.capitalize()}", key)

    root = bpy.data.objects.new(WDH_NAME, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = WDH_LOCATION
    wdh_collection.objects.link(root)

    builders = (
        ("WDH_Peti", bagian_peti),
        ("WDH_Tutup", bagian_tutup),
        ("WDH_Pita", bagian_pita),
        ("WDH_Kain", bagian_kain),
    )
    if tuple(name for name, _builder in builders) != WDH_CHILDREN:
        fail("Daftar nama anak tidak cocok dengan WDH_CHILDREN")

    peti_objects = []
    for name, builder in builders:
        obj = new_object(name, builder(), wdh_collection, root)
        peti_objects.append(obj)
        print(f"  {name}: {len(obj.data.vertices)} verteks, {len(obj.data.polygons)} face")

    bawi = bpy.data.objects.get(SAPUNDU_BAWI)
    tali_bawi = bpy.data.objects.get(f"{SAPUNDU_BAWI}_Tali")
    if bawi is None or tali_bawi is None:
        fail(f"Objek '{SAPUNDU_BAWI}' atau talinya tidak ada di scene")

    arah = Vector(bawi.location) - Vector(KERBAU_LOCATION)
    panjang_arah = math.hypot(arah.x, arah.y)
    kosinus = arah.x / panjang_arah
    sinus = arah.y / panjang_arah

    leher = Vector(putar_z(LEHER_TALI, kosinus, sinus)) + Vector(KERBAU_LOCATION)
    hit, lokasi_tali, _normal, _index = tali_bawi.closest_point_on_mesh(tali_bawi.matrix_world.inverted() @ leher)
    if not hit:
        fail("Tali tambatan Sapundu Bawi tidak bisa dibaca")
    tali_akhir = tali_bawi.matrix_world @ lokasi_tali

    parts, ukur = bagian_kerbau(kosinus, sinus, leher, tali_akhir)
    kerbau = new_object(KERBAU_NAME, parts, sarana_collection, None)
    kerbau.location = KERBAU_LOCATION

    bpy.context.view_layer.update()

    peti_triangles = triangle_count(peti_objects)
    kerbau_triangles = triangle_count([kerbau])
    print(f"Peti: {peti_triangles} segitiga (batas {MAX_PETI_TRIANGLES})")
    print(f"Kerbau: {kerbau_triangles} segitiga (batas {MAX_KERBAU_TRIANGLES})")
    if peti_triangles > MAX_PETI_TRIANGLES:
        fail(f"Peti memakai {peti_triangles} segitiga, melebihi {MAX_PETI_TRIANGLES}")
    if kerbau_triangles > MAX_KERBAU_TRIANGLES:
        fail(f"Kerbau memakai {kerbau_triangles} segitiga, melebihi {MAX_KERBAU_TRIANGLES}")

    peti_low, peti_high = bounds_world(peti_objects)
    print(
        "Peti bbox world: "
        f"x {peti_low[0]:.2f}..{peti_high[0]:.2f} | y {peti_low[1]:.2f}..{peti_high[1]:.2f} | "
        f"z {peti_low[2]:.3f}..{peti_high[2]:.3f} (lantai z={LANTAI_Z_TOP})"
    )
    if abs(peti_low[2] - LANTAI_Z_TOP) > 0.001:
        fail(f"Peti tidak menapak lantai ({peti_low[2]:.3f} m)")
    ukuran_peti = tuple(round(value, 3) for value in peti_objects[0].dimensions)
    print(f"Ukuran peti (X x Y x Z): {ukuran_peti} (target {PETI})")
    if ukuran_peti != PETI:
        fail("Ukuran peti tidak sesuai target")
    ukuran_tutup = tuple(round(value, 3) for value in peti_objects[1].dimensions)
    print(f"  tutup {ukuran_tutup} (tonjol {TUTUP_TONJOL} m tiap sisi)")

    kain_low, kain_high = bounds_world([peti_objects[3]])
    tutup_atas = WDH_LOCATION[2] + PETI_BAWAH + PETI[2] + TUTUP_TEBAL
    juntain = tutup_atas - kain_low[2]
    panjang_kain = kain_high[0] - kain_low[0]
    print(
        f"  kain: panjang {panjang_kain:.2f} m di tengah tutup (tutup {PETI[0] + 2 * TUTUP_TONJOL:.2f} m), "
        f"menjuntai {juntain:.3f} m di kedua sisi panjang, ujung pendek tidak menjuntai"
    )
    if abs(juntain - KAIN_JUNTAI) > 0.002:
        fail(f"Kain menjuntai {juntain:.3f} m, seharusnya {KAIN_JUNTAI} m")
    if panjang_kain >= PETI[0] + 2 * TUTUP_TONJOL:
        fail("Kain melewati ujung pendek tutup")

    bawah = Vector((peti_low[0], peti_low[1], 0.0))
    atas = Vector((peti_high[0], peti_high[1], 0.0))
    jarak_sumbu = None
    for x in TIANG_X:
        for y in TIANG_Y:
            tiang = Vector((BALAI_LOCATION[0] + x, BALAI_LOCATION[1] + y, 0.0))
            dx = max(bawah.x - tiang.x, 0.0, tiang.x - atas.x)
            dy = max(bawah.y - tiang.y, 0.0, tiang.y - atas.y)
            jarak = math.hypot(dx, dy)
            if jarak_sumbu is None or jarak < jarak_sumbu:
                jarak_sumbu = jarak
    print(
        f"Jarak peti ke 12 tiang Balai: terdekat {jarak_sumbu:.2f} m ke sumbu, "
        f"{jarak_sumbu - TIANG_RADIUS:.2f} m ke permukaan tiang (batas {MIN_TIANG} m)"
    )
    if jarak_sumbu - TIANG_RADIUS < MIN_TIANG:
        fail("Peti terlalu dekat ke tiang Balai")

    badan = ukur["badan"]
    moncong_ukur = ukur["moncong"]
    tanduk_ukur = ukur["tanduk"]
    panjang = max(point[0] for point in badan + moncong_ukur) - X_RUMP
    bahu = max(point[2] for point in badan if 0.3 <= point[0] <= 0.66)
    pinggul = max(point[2] for point in badan if point[0] <= -0.9)
    tebal = 2 * max(abs(point[1]) for point in badan)
    perut = min(point[2] for point in badan)
    garis_badan = min(point[2] for point in badan if point[0] <= -1.0)
    moncong = max(point[2] for point in moncong_ukur if point[0] >= X_MUZZLE - 0.01)
    bentang = 2 * max(abs(point[1]) for point in tanduk_ukur)
    print(
        f"Kerbau: panjang badan {panjang:.3f} m (target {X_MUZZLE - X_RUMP:.2f}), tinggi bahu {bahu:.3f} m (target {TINGGI_BAHU}), "
        f"pinggul {pinggul:.3f} m, tebal badan {tebal:.3f} m"
    )
    print(
        f"  perut menggantung {garis_badan - perut:.3f} m di bawah garis badan, moncong {bahu - moncong:.3f} m di bawah garis punggung"
    )
    print(
        f"  tanduk {len(TANDUK)} segmen per tanduk, bentang ujung ke ujung {bentang:.3f} m; "
        f"kaki diameter {2 * KAKI_RADIUS_ATAS:.2f} m mengecil ke {2 * KAKI_RADIUS_BAWAH:.2f} m dengan kuku gelap"
    )
    if abs(panjang - (X_MUZZLE - X_RUMP)) > 0.002:
        fail(f"Panjang badan {panjang:.3f} m tidak sesuai target")
    if abs(bahu - TINGGI_BAHU) > 0.002:
        fail(f"Tinggi bahu {bahu:.3f} m tidak sesuai target")
    if pinggul >= bahu - 0.05:
        fail("Punuk/bahu tidak lebih tinggi dari pinggul")
    if abs(tebal - 1.0) > 0.002:
        fail(f"Tebal badan {tebal:.3f} m tidak sesuai target 1,00 m")
    if abs((garis_badan - perut) - 0.15) > 0.01:
        fail(f"Perut menggantung {garis_badan - perut:.3f} m, seharusnya 0,15 m")
    if abs((bahu - moncong) - 0.10) > 0.01:
        fail(f"Moncong {bahu - moncong:.3f} m di bawah garis punggung, seharusnya 0,10 m")
    if abs(bentang - 1.10) > 0.02:
        fail(f"Bentang tanduk {bentang:.3f} m tidak sesuai target 1,10 m")
    if len(TANDUK) != 5:
        fail(f"Tanduk memakai {len(TANDUK)} segmen, seharusnya 5")

    hidung = Vector(putar_z((X_MUZZLE, 0.0, 1.19), kosinus, sinus)) + Vector(KERBAU_LOCATION)
    ekor = Vector(putar_z((X_RUMP, 0.0, 1.06), kosinus, sinus)) + Vector(KERBAU_LOCATION)
    jauh_hidung = (Vector(bawi.location) - hidung).length
    jauh_ekor = (Vector(bawi.location) - ekor).length
    print(
        f"Kerbau di (4.20, 8.20) menghadap Sapundu Bawi (2.60, 9.60): arah {math.degrees(math.atan2(sinus, kosinus)):.1f} derajat, "
        f"moncong {jauh_hidung:.2f} m dan ekor {jauh_ekor:.2f} m dari Sapundu"
    )
    if jauh_hidung >= jauh_ekor:
        fail("Kepala kerbau tidak menghadap Sapundu Bawi")

    jarak_tali = (Vector(leher) - Vector(tali_akhir)).length
    print(f"Tali rotan: panjang rentang {jarak_tali:.2f} m, ujung di tali tambatan {tuple(round(v, 2) for v in tali_akhir)}")
    if jarak_tali > 2.5:
        fail("Tali rotan terlalu panjang")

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
    hotspot_ok = True
    for hotspot_id, point in HOTSPOT_CANDIDATES:
        world = Vector((point[0], -point[2], point[1]))
        if hotspot_id == "wadah-tulang":
            objects = peti_objects
        else:
            objects = [kerbau]
        distance = jarak_ke_permukaan(world, objects)
        sunken = di_dalam_solid(world, objects)
        terbaca = tuple(round(value, 2) for value in world)
        jarak = "n/a" if distance is None else f"{distance:.3f} m"
        print(f"  {hotspot_id}: {point} -> {terbaca} | jarak ke permukaan {jarak} | di dalam solid: {sunken}")
        if sunken or distance is None or distance > 0.35:
            hotspot_ok = False
    if not hotspot_ok:
        fail("Hotspot tidak menempel pada objek baru")

    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)
