"""Bangun figur pion, rak musik, dan rombongan pengangkatan di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_figur_musik.py

Objek baru (semua di collection 03_PERLENGKAPAN):

- MNJ_Manganjan: Empty induk di pusat + 10 mesh MNJ_Penari_01..10, penari bergaya
  "pion" (badan silinder 8 sisi meruncing + kepala bola low-poly tanpa wajah,
  tinggi 1,62 m) melingkar radius 4,0 m mengelilingi Sangkaraya, menghadap arah
  putaran. 5 perempuan berselendang merah-kuning, 5 laki-laki bermandau kecil.
- BSR_Basir: Empty + BSR_Katil (bangku 1,0 x 0,6 x 0,4) + BSR_Figur duduk
  berbaju putih dan ikat kepala kuning, di lantai Balai dekat hotspot basir.
- GRT_Garantung: Empty + GRT_Rak (2 tiang + palang, tinggi 1,4) + GRT_Gong
  (3 gong perunggu) + GRT_Gandang (kayu + kulit) + GRT_Kangkanong (5 gong kecil
  di bingkai rendah), di lantai Balai dekat hotspot garantung.
- TLG_Pengangkatan: Empty + TLG_Usungan (usungan bambu + peti tertutup penuh
  kain putih) + TLG_Tempayan (tempayan air tertutup kain putih) + TLG_Pengusung
  (4 figur pemikul) + TLG_Penjaga (1 figur jongkok), di luar Balai sisi -Y.

Semua bentuk, warna, dan ukuran adalah ASUMSI (D-011). Figur dibuat tanpa wajah
dan peti/tempayan tertutup kain putih dengan sengaja (penyederhanaan dan
sensitifitas, AGENTS.md aturan 7). Material hanya Principled BSDF Base Color,
Roughness 0,8, Specular IOR Level 0,2, tanpa tekstur dan tanpa UV.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_balai import LANTAI_Z_TOP, ROOT_LOCATION as BALAI_LOCATION, TIANG_RADIUS, TIANG_X, TIANG_Y
from build_sandung import BOX_FACES, box, cylinder, footprint, hex_to_linear, triangle_count
from build_wadah_kerbau import seg, silinder

COLLECTION_NAME = "03_PERLENGKAPAN"
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_TOTAL_TRIANGLES = 4000
MAX_PENARI_TRIANGLES = 210
ROUGHNESS = 0.8
SPECULAR_LEVEL = 0.2
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_PREFIX = "SKR_"

PALETTE = {
    "rambut": "#1E1A18",
    "baju0": "#6B5A47",
    "baju1": "#7A5C3E",
    "baju2": "#55606B",
    "baju3": "#7B5B57",
    "baju4": "#4F5C4A",
    "kulit_tubuh": "#B08E6E",
    "selendang_merah": "#B0302A",
    "selendang_kuning": "#E0B43A",
    "mandau": "#2A2420",
    "putih": "#EDE6D6",
    "kuning": "#E0B43A",
    "kayu": "#6B4A2E",
    "bambu": "#C9B37A",
    "perunggu": "#A8823A",
    "kulit_gendang": "#D8C9A3",
    "tempayan": "#7A6A5A",
}

BAJU = ("baju0", "baju1", "baju2", "baju3", "baju4")

TINGGI_FIGUR = 1.62
KEPALA_RADIUS = 0.14
KEPALA_Z = 1.48
SKIRT_Z = 0.60
SKIRT_RADIUS = 0.20
TORSO_TOP = 1.34
BAHU_Z = 1.28
BAHU_X = 0.19
LENGAN = 0.09
TANGAN = 0.07

MNJ_NAME = "MNJ_Manganjan"
MNJ_PENARI_COUNT = 10
MNJ_RADIUS = 4.0
MNJ_MIN_PAGAR = 0.5

BSR_NAME = "BSR_Basir"
BSR_CHILDREN = ("BSR_Katil", "BSR_Figur")
BSR_LOCATION = (-8.4, 2.0, LANTAI_Z_TOP)
BSR_KATIL = (1.0, 0.6, 0.4)

GRT_NAME = "GRT_Garantung"
GRT_CHILDREN = ("GRT_Rak", "GRT_Gong", "GRT_Gandang", "GRT_Kangkanong")
GRT_LOCATION = (-9.2, -3.4, LANTAI_Z_TOP)
GRT_RAK_TINGGI = 1.4
GRT_RAK_TIANG_X = 0.75
GRT_RAK_TIANG_RADIUS = 0.05
GRT_GONG_RADIUS = 0.20
GRT_GONG_SEGMEN = 12
GRT_GONG_POSISI = (-0.50, 0.0, 0.50)
GRT_GONG_Z = 1.02
GRT_GANDANG_RADIUS = 0.20
GRT_GANDANG_PANJANG = 0.60
GRT_GANDANG_POSISI = (1.45, 0.30)
GRT_GANDANG_Z = 0.62
GRT_KANGKANONG_RADIUS = 0.09
GRT_KANGKANONG_POSISI = (-0.52, -0.26, 0.0, 0.26, 0.52)
GRT_KANGKANONG_BINGKAI = (-1.70, 0.10)
GRT_KANGKANONG_Z = 0.34

TLG_NAME = "TLG_Pengangkatan"
TLG_CHILDREN = ("TLG_Usungan", "TLG_Tempayan", "TLG_Pengusung", "TLG_Penjaga")
TLG_LOCATION = (-8.0, -8.0, 0.0)
TLG_USUNGAN_PANJANG = 2.4
TLG_USUNGAN_Z = 1.25
TLG_USUNGAN_Y = 0.35
TLG_PETI = (0.50, 0.40, 0.36)
TLG_TEMPAYAN_RADIUS = 0.30
TLG_TEMPAYAN_POSISI = (-0.20, 1.30)
TLG_PENJAGA_POSISI = (0.55, 1.30)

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


def empty_root(name, location, collection):
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = location
    collection.objects.link(root)
    return root


def bola(center, radius, segments=6, rings=3):
    """Bola low-poly: kipas segitiga di dua kutub + satu lapis segi empat di tengah."""
    verts = [(0.0, 0.0, radius)]
    for ring in range(1, rings):
        sudut_ring = math.pi * ring / rings
        z = radius * math.cos(sudut_ring)
        r = radius * math.sin(sudut_ring)
        for index in range(segments):
            sudut = 2 * math.pi * index / segments
            verts.append((r * math.cos(sudut), r * math.sin(sudut), z))
    verts.append((0.0, 0.0, -radius))
    kutub_bawah = len(verts) - 1
    faces = []
    for index in range(segments):
        berikut = (index + 1) % segments
        faces.append((0, 1 + index, 1 + berikut))
    for lapis in range(rings - 2):
        atas = 1 + lapis * segments
        bawah_lapis = atas + segments
        for index in range(segments):
            berikut = (index + 1) % segments
            faces.append((atas + index, bawah_lapis + index, bawah_lapis + berikut, atas + berikut))
    terakhir = 1 + (rings - 2) * segments
    for index in range(segments):
        berikut = (index + 1) % segments
        faces.append((kutub_bawah, terakhir + berikut, terakhir + index))
    return [(center[0] + x, center[1] + y, center[2] + z) for x, y, z in verts], tuple(faces)


def putar_lokal(vertices, sudut):
    kosinus = math.cos(sudut)
    sinus = math.sin(sudut)
    return [(x * kosinus - y * sinus, x * sinus + y * kosinus, z) for x, y, z in vertices]


def rambut(center, radius, gaya):
    """Tudung rambut terbuka dengan garis rambut lebih rendah di belakang."""
    x, y, z = center
    verts = [(x, y, z + radius * 1.04)]
    faces = []
    for ring in (1, 2):
        for i in range(8):
            a = math.tau * i / 8
            phi = ring * (math.pi / 2 + .34 * math.sin(a)) / 2
            r = radius * 1.08
            verts.append((x + r*math.sin(phi)*math.cos(a), y + r*math.sin(phi)*math.sin(a), z + r*math.cos(phi)))
    for i in range(8):
        j = (i+1) % 8
        faces.extend(((0, 1+i, 1+j), (1+i, 9+i, 9+j, 1+j)))
    parts = [(verts, faces, "rambut")]
    if gaya == "sanggul":
        parts.append((*bola((x,y+radius,z+.025), .075, 6, 3), "rambut"))
    elif gaya == "panjang":
        parts.append((*box((x,y+radius*.75,z-.09), (.18,.07,.24)), "rambut"))
    elif gaya == "ikat":
        parts.append((*cylinder((x,y),z+.012,z+.035,radius*1.10,8), "selendang_merah"))
    return parts


def bagian_figur(baju, selendang=None, mandau=None, lengan=(1, -1), gaya="pendek"):
    """Figur pion: rok 8 sisi, badan meruncing, kepala bola tanpa wajah, dua lengan balok."""
    parts = [
        (*cylinder((0.0, 0.0), 0.0, SKIRT_Z, SKIRT_RADIUS, 8), baju),
        (*silinder((0.0, 0.0, SKIRT_Z), (0.0, 0.0, TORSO_TOP), SKIRT_RADIUS, 0.16, 8), baju),
        (*bola((0.0, 0.0, KEPALA_Z), KEPALA_RADIUS, 6, 3), "kulit_tubuh"),
    ]
    parts.extend(rambut((0, 0, KEPALA_Z), KEPALA_RADIUS, gaya))
    for sisi, arah in zip((1, -1), lengan):
        bahu = (sisi * BAHU_X, 0.0, BAHU_Z)
        ujung = (sisi * 0.30, -0.16, 1.56) if arah > 0 else (sisi * 0.26, -0.10, 0.96)
        parts.append((*seg(bahu, ujung, LENGAN, LENGAN, TANGAN, TANGAN), baju))
    if selendang is not None:
        parts.append((*seg((-0.30, -0.02, 1.36), (0.26, 0.06, 1.02), 0.13, 0.04, 0.13, 0.04), selendang))
        parts.append((*seg((0.30, 0.04, 1.30), (-0.24, -0.06, 1.06), 0.11, 0.03, 0.11, 0.03), "selendang_kuning"))
    if mandau is not None:
        parts.append((*seg((-0.22, 0.12, 1.00), (-0.34, 0.20, 0.74), 0.05, 0.03, 0.04, 0.02), mandau))
    return parts


def bagian_rak():
    """Dua tiang 8 sisi + palang atas; gong tergantung di palang."""
    parts = []
    for x in (-GRT_RAK_TIANG_X, GRT_RAK_TIANG_X):
        parts.append((*cylinder((x, 0.0), 0.0, GRT_RAK_TINGGI, GRT_RAK_TIANG_RADIUS, 8), "kayu"))
    parts.append((*box((0.0, 0.0, GRT_RAK_TINGGI - 0.05), (2 * GRT_RAK_TIANG_X + 0.20, 0.10, 0.10)), "kayu"))
    return parts


def bagian_gong():
    parts = []
    palang_bawah = GRT_RAK_TINGGI - 0.10
    for x in GRT_GONG_POSISI:
        parts.append((*silinder((x, 0.02, GRT_GONG_Z), (x, 0.09, GRT_GONG_Z), GRT_GONG_RADIUS, GRT_GONG_RADIUS, GRT_GONG_SEGMEN), "perunggu"))
        parts.append((*bola((x, -0.02, GRT_GONG_Z), 0.07, 6, 2), "perunggu"))
        atas = GRT_GONG_Z + GRT_GONG_RADIUS
        parts.append((*box((x, 0.055, (atas + palang_bawah) / 2), (0.03, 0.03, palang_bawah - atas)), "kayu"))
    return parts


def bagian_gandang():
    """Gandang: badan kayu 12 sisi dengan dua bidang kulit di ujung, duduk di dua penopang."""
    x, y = GRT_GANDANG_POSISI
    setengah = GRT_GANDANG_PANJANG / 2
    parts = [
        (*silinder((x - setengah, y, GRT_GANDANG_Z), (x + setengah, y, GRT_GANDANG_Z), GRT_GANDANG_RADIUS, GRT_GANDANG_RADIUS, 12), "kayu"),
        (*silinder((x - setengah - 0.04, y, GRT_GANDANG_Z), (x - setengah + 0.01, y, GRT_GANDANG_Z), GRT_GANDANG_RADIUS + 0.01, GRT_GANDANG_RADIUS + 0.01, 12), "kulit_gendang"),
        (*silinder((x + setengah - 0.01, y, GRT_GANDANG_Z), (x + setengah + 0.04, y, GRT_GANDANG_Z), GRT_GANDANG_RADIUS + 0.01, GRT_GANDANG_RADIUS + 0.01, 12), "kulit_gendang"),
        (*box((x - 0.20, y, (GRT_GANDANG_Z - GRT_GANDANG_RADIUS) / 2), (0.10, 0.36, GRT_GANDANG_Z - GRT_GANDANG_RADIUS)), "kayu"),
        (*box((x + 0.20, y, (GRT_GANDANG_Z - GRT_GANDANG_RADIUS) / 2), (0.10, 0.36, GRT_GANDANG_Z - GRT_GANDANG_RADIUS)), "kayu"),
    ]
    return parts


def bagian_kangkanong():
    """Lima kangkanong kecil di bingkai kayu rendah."""
    x, y = GRT_KANGKANONG_BINGKAI
    parts = [
        (*box((x, y, 0.20), (1.25, 0.10, 0.06)), "kayu"),
        (*box((x - 0.55, y, 0.10), (0.10, 0.10, 0.20)), "kayu"),
        (*box((x + 0.55, y, 0.10), (0.10, 0.10, 0.20)), "kayu"),
    ]
    for geser in GRT_KANGKANONG_POSISI:
        parts.append((*silinder((x + geser, y - 0.02, GRT_KANGKANONG_Z), (x + geser, y + 0.03, GRT_KANGKANONG_Z), GRT_KANGKANONG_RADIUS, GRT_KANGKANONG_RADIUS, 8), "perunggu"))
    return parts


def bagian_usungan():
    """Usungan bambu dengan peti kecil yang tertutup penuh kain putih (tanpa isi terlihat)."""
    setengah = TLG_USUNGAN_PANJANG / 2
    parts = []
    for sisi in (-1, 1):
        parts.append((*silinder((-setengah, sisi * TLG_USUNGAN_Y, TLG_USUNGAN_Z), (setengah, sisi * TLG_USUNGAN_Y, TLG_USUNGAN_Z), 0.04, 0.04, 6), "bambu"))
    for x in (-0.60, 0.60):
        parts.append((*silinder((x, -TLG_USUNGAN_Y, TLG_USUNGAN_Z), (x, TLG_USUNGAN_Y, TLG_USUNGAN_Z), 0.035, 0.035, 6), "bambu"))
    pelataran = TLG_USUNGAN_Z - 0.085
    parts.append((*box((0.0, 0.0, pelataran), (1.14, 0.76, 0.05)), "bambu"))
    dasar = pelataran + 0.025
    parts.append((*box((0.0, 0.0, dasar + TLG_PETI[2] / 2), TLG_PETI), "putih"))
    parts.append((*box((0.0, 0.0, dasar + TLG_PETI[2] - 0.03), (TLG_PETI[0] + 0.06, TLG_PETI[1] + 0.06, 0.05)), "putih"))
    for sisi in (-1, 1):
        parts.append((*box((0.0, sisi * (TLG_PETI[1] / 2 + 0.025), dasar + TLG_PETI[2] / 2), (TLG_PETI[0] + 0.06, 0.02, TLG_PETI[2] - 0.02)), "putih"))
        parts.append((*box((sisi * (TLG_PETI[0] / 2 + 0.025), 0.0, dasar + TLG_PETI[2] / 2), (0.02, TLG_PETI[1] + 0.06, TLG_PETI[2] - 0.02)), "putih"))
    return parts


def bagian_tempayan():
    """Tempayan air setinggi ±0,5 m yang tertutup kain putih."""
    x, y = TLG_TEMPAYAN_POSISI
    parts = [
        (*silinder((x, y, 0.0), (x, y, 0.10), 0.24, TLG_TEMPAYAN_RADIUS, 10), "tempayan"),
        (*silinder((x, y, 0.10), (x, y, 0.34), TLG_TEMPAYAN_RADIUS, 0.22, 10), "tempayan"),
        (*silinder((x, y, 0.34), (x, y, 0.46), 0.22, 0.26, 10), "tempayan"),
        (*silinder((x, y, 0.46), (x, y, 0.54), 0.30, 0.05, 10), "putih"),
        (*silinder((x, y, 0.34), (x, y, 0.47), 0.31, 0.27, 10), "putih"),
    ]
    return parts


def bagian_pengusung():
    """Empat figur pion memikul usungan; kedua lengan diangkat ke arah palang."""
    parts = []
    setengah = TLG_USUNGAN_PANJANG / 2
    posisi = [
        (x, y)
        for x in (-setengah - 0.25, setengah + 0.25)
        for y in (-TLG_USUNGAN_Y, TLG_USUNGAN_Y)
    ]
    for indeks, (x, y) in enumerate(posisi):
        for part_verts, part_faces, key in bagian_figur(BAJU[indeks % len(BAJU)], lengan=(1, 1), gaya="ikat" if indeks % 2 else "pendek"):
            parts.append(([(vx + x, vy + y, vz) for vx, vy, vz in part_verts], part_faces, key))
    return parts


def bagian_penjaga():
    """Satu figur pion jongkok di dekat tempayan."""
    x, y = TLG_PENJAGA_POSISI
    parts = [
        (*cylinder((x, y), 0.0, 0.34, 0.24, 8), "baju3"),
        (*silinder((x, y, 0.34), (x, y, 0.78), 0.24, 0.18, 8), "baju3"),
        *rambut((x,y,.90), .13, "pendek"),
        (*bola((x, y, 0.90), 0.13, 6, 3), "kulit_tubuh"),
        (*seg((x + 0.18, y, 0.72), (x + 0.30, y - 0.12, 0.44), 0.08, 0.08, 0.07, 0.07), "baju3"),
        (*seg((x - 0.18, y, 0.72), (x - 0.30, y - 0.12, 0.44), 0.08, 0.08, 0.07, 0.07), "baju3"),
    ]
    return parts


def bagian_basir():
    """Basir duduk di katil, berbaju putih dengan ikat kepala kuning, tanpa wajah."""
    return [
        (*box((0.0, -0.12, 0.46), (0.30, 0.40, 0.14)), "putih"),
        (*box((0.09, -0.30, 0.22), (0.12, 0.14, 0.44)), "putih"),
        (*box((-0.09, -0.30, 0.22), (0.12, 0.14, 0.44)), "putih"),
        (*silinder((0.0, 0.0, 0.50), (0.0, 0.02, 1.06), 0.17, 0.14, 8), "putih"),
        *rambut((0,.02,1.2), .13, "pendek"),
        (*bola((0.0, 0.02, 1.20), 0.13, 6, 3), "kulit_tubuh"),
        (*box((0.0, 0.02, 1.30), (0.25, 0.25, 0.06)), "kuning"),
        (*seg((0.17, 0.0, 1.00), (0.14, -0.30, 0.62), 0.08, 0.08, 0.07, 0.07), "putih"),
        (*seg((-0.17, 0.0, 1.00), (-0.14, -0.30, 0.62), 0.08, 0.08, 0.07, 0.07), "putih"),
    ]


def bagian_katil():
    return [(*box((0.0, 0.0, BSR_KATIL[2] / 2), BSR_KATIL), "kayu")]


def clear_previous():
    names = [MNJ_NAME]
    names.extend(f"MNJ_Penari_{index:02d}" for index in range(1, MNJ_PENARI_COUNT + 1))
    names.extend((BSR_NAME, *BSR_CHILDREN, GRT_NAME, *GRT_CHILDREN, TLG_NAME, *TLG_CHILDREN))
    for name in names:
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    remaining = [name for name in names if bpy.data.objects.get(name) is not None]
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
        if obj.type != "MESH":
            continue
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
        if obj.type != "MESH":
            continue
        local = obj.matrix_world.inverted() @ Vector(point_world)
        hit, location, normal, _index = obj.closest_point_on_mesh(local)
        if not hit:
            continue
        offset = local - location
        if offset.length < 1e-6 or offset.dot(normal) < 0:
            return True
    return False


def bbox_xy(obj):
    world = obj.matrix_world
    corners = [world @ Vector(corner) for corner in obj.bound_box]
    return (
        min(point.x for point in corners),
        max(point.x for point in corners),
        min(point.y for point in corners),
        max(point.y for point in corners),
    )


def jarak_xy_ke_bbox(obj, titik):
    """Jarak horizontal dari titik (x, y) ke kotak bbox objek."""
    kiri, kanan, depan, belakang = bbox_xy(obj)
    dx = max(kiri - titik[0], 0.0, titik[0] - kanan)
    dy = max(depan - titik[1], 0.0, titik[1] - belakang)
    return math.hypot(dx, dy)


def di_dalam_lantai(obj, margin=0.0):
    kiri, kanan, depan, belakang = bbox_xy(obj)
    return (
        kiri >= BALAI_LANTAI[0] + margin
        and kanan <= BALAI_LANTAI[1] - margin
        and depan >= BALAI_LANTAI[2] + margin
        and belakang <= BALAI_LANTAI[3] - margin
    )


# Posisi hotspot di web/content/hotspots.json (koordinat glTF) yang diperiksa
# jaraknya ke permukaan objek baru; ubah di kedua tempat bila posisi berubah.
HOTSPOT_CANDIDATES = (
    ("manganjan", (3.24, 1.75, 2.35)),
    ("basir", (-8.4, 2.25, -2.0)),
    ("garantung", (-9.2, 2.35, 3.4)),
)
HOTSPOT_GROUPS = {
    "manganjan": "MNJ",
    "basir": "BSR",
    "garantung": "GRT",
}
BALAI_LANTAI = (
    BALAI_LOCATION[0] - 4.5,
    BALAI_LOCATION[0] + 4.5,
    BALAI_LOCATION[1] - 6.0,
    BALAI_LOCATION[1] + 6.0,
)
MIN_TIANG = 0.30



def main():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")
    collection = bpy.data.collections.get(COLLECTION_NAME)
    if collection is None:
        fail(f"Collection '{COLLECTION_NAME}' tidak ada di scene")

    clear_previous()
    for key in PALETTE:
        MATERIALS[key] = material(f"MAT_FIG_{key.capitalize()}", key)

    mnj_root = empty_root(MNJ_NAME, (0.0, 0.0, 0.0), collection)
    langkah = 2 * math.pi / MNJ_PENARI_COUNT
    penari = []
    for index in range(MNJ_PENARI_COUNT):
        sudut = langkah * index
        perempuan = index % 2 == 0
        parts = bagian_figur(
            BAJU[index % len(BAJU)],
            gaya=("panjang", "ikat", "sanggul", "pendek")[index % 4],
            selendang="selendang_merah" if perempuan else None,
            mandau=None if perempuan else "mandau",
            lengan=(1, -1) if index % 2 == 0 else (-1, 1),
        )
        parts = [(putar_lokal(verts, sudut + math.pi), faces, key) for verts, faces, key in parts]
        obj = new_object(f"MNJ_Penari_{index + 1:02d}", parts, collection, mnj_root)
        obj.location = (MNJ_RADIUS * math.cos(sudut), MNJ_RADIUS * math.sin(sudut), 0.0)
        penari.append(obj)

    bsr_root = empty_root(BSR_NAME, BSR_LOCATION, collection)
    katil = new_object("BSR_Katil", bagian_katil(), collection, bsr_root)
    basir = new_object("BSR_Figur", bagian_basir(), collection, bsr_root)

    grt_root = empty_root(GRT_NAME, GRT_LOCATION, collection)
    rak = new_object("GRT_Rak", bagian_rak(), collection, grt_root)
    gong = new_object("GRT_Gong", bagian_gong(), collection, grt_root)
    gandang = new_object("GRT_Gandang", bagian_gandang(), collection, grt_root)
    kangkanong = new_object("GRT_Kangkanong", bagian_kangkanong(), collection, grt_root)

    tlg_root = empty_root(TLG_NAME, TLG_LOCATION, collection)
    usungan = new_object("TLG_Usungan", bagian_usungan(), collection, tlg_root)
    tempayan = new_object("TLG_Tempayan", bagian_tempayan(), collection, tlg_root)
    pengusung = new_object("TLG_Pengusung", bagian_pengusung(), collection, tlg_root)
    penjaga = new_object("TLG_Penjaga", bagian_penjaga(), collection, tlg_root)

    bpy.context.view_layer.update()

    grup = {
        "MNJ": penari,
        "BSR": [katil, basir],
        "GRT": [rak, gong, gandang, kangkanong],
        "TLG": [usungan, tempayan, pengusung, penjaga],
    }
    semua = [obj for daftar in grup.values() for obj in daftar]

    total = 0
    for nama in ("MNJ", "BSR", "GRT", "TLG"):
        subtotal = triangle_count(grup[nama])
        total += subtotal
        print(f"{nama}: {subtotal} segitiga ({len(grup[nama])} objek)")
    print(f"Total objek baru: {total} segitiga (batas {MAX_TOTAL_TRIANGLES})")
    if total > MAX_TOTAL_TRIANGLES:
        fail(f"Objek baru memakai {total} segitiga, melebihi {MAX_TOTAL_TRIANGLES}")

    tris_penari = []
    for obj in penari:
        tris = triangle_count([obj])
        low, high = bounds_world([obj])
        tinggi = high[2] - low[2]
        tris_penari.append(tris)
        if tris > MAX_PENARI_TRIANGLES:
            fail(f"{obj.name} memakai {tris} segitiga, melebihi {MAX_PENARI_TRIANGLES}")
        if not 1.6 <= tinggi <= 1.7:
            fail(f"{obj.name} setinggi {tinggi:.3f} m, di luar 1,6-1,7 m")
        if abs(low[2]) > 0.001:
            fail(f"{obj.name} tidak menapak tanah (z {low[2]:.3f} m)")
        if math.hypot(obj.location.x, obj.location.y) < MNJ_RADIUS - 0.001:
            fail(f"{obj.name} tidak berada di lingkar radius {MNJ_RADIUS} m")
    print(f"Penari: {max(tris_penari)} segitiga maksimum/penari (batas {MAX_PENARI_TRIANGLES}), tinggi {bounds_world([penari[0]])[1][2]:.3f} m")

    pagar = bpy.data.objects.get("SKR_Pagar")
    bendera = bpy.data.objects.get("SKR_Bendera")
    if pagar is None or bendera is None:
        fail("Objek SKR_Pagar atau SKR_Bendera tidak ada di scene")
    bendera_bawah = min((bendera.matrix_world @ vertex.co).z for vertex in bendera.data.vertices)
    jarak_pagar = min(
        math.hypot((pagar.matrix_world @ vertex.co).x - obj.location.x, (pagar.matrix_world @ vertex.co).y - obj.location.y)
        for obj in penari
        for vertex in pagar.data.vertices
    )
    penari_atas = bounds_world(penari)[1][2]
    print(f"Penari vs Sangkaraya: jarak horizontal ke pagar {jarak_pagar:.2f} m, puncak penari {penari_atas:.2f} m, pita bendera terendah {bendera_bawah:.2f} m")
    if jarak_pagar < MNJ_MIN_PAGAR:
        fail("Penari menabrak pagar Sangkaraya")
    if penari_atas >= bendera_bawah:
        fail("Penari menabrak bendera Sangkaraya")


    for obj in (katil, basir):
        if not di_dalam_lantai(obj, 0.05):
            fail(f"{obj.name} keluar dari lantai Balai")
    low, high = bounds_world([katil, basir])
    print(f"{BSR_NAME} bbox: x {low[0]:.2f}..{high[0]:.2f} | y {low[1]:.2f}..{high[1]:.2f} | z {low[2]:.3f}..{high[2]:.3f}")
    if abs(low[2] - LANTAI_Z_TOP) > 0.001:
        fail("Basir tidak menapak lantai Balai")

    for obj in (rak, gong, gandang, kangkanong):
        if not di_dalam_lantai(obj, 0.05):
            fail(f"{obj.name} keluar dari lantai Balai")
    low, high = bounds_world([rak, gong, gandang, kangkanong])
    print(f"{GRT_NAME} bbox: x {low[0]:.2f}..{high[0]:.2f} | y {low[1]:.2f}..{high[1]:.2f} | z {low[2]:.3f}..{high[2]:.3f}")
    if abs(low[2] - LANTAI_Z_TOP) > 0.001:
        fail("Garantung tidak menapak lantai Balai")
    if abs((high[2] - LANTAI_Z_TOP) - GRT_RAK_TINGGI) > 0.001:
        fail("Tinggi rak Garantung tidak 1,4 m")

    jarak_tiang = None
    for x in TIANG_X:
        for y in TIANG_Y:
            for obj in (katil, basir, rak, gong, gandang, kangkanong):
                jarak = jarak_xy_ke_bbox(obj, (BALAI_LOCATION[0] + x, BALAI_LOCATION[1] + y)) - TIANG_RADIUS
                if jarak_tiang is None or jarak < jarak_tiang:
                    jarak_tiang = jarak
    print(f"Jarak objek Balai baru ke permukaan 12 tiang: terdekat {jarak_tiang:.2f} m (batas {MIN_TIANG} m)")
    if jarak_tiang < MIN_TIANG:
        fail("Objek baru menabrak tiang Balai")

    low, high = bounds_world([usungan, tempayan, pengusung, penjaga])
    print(f"{TLG_NAME} bbox: x {low[0]:.2f}..{high[0]:.2f} | y {low[1]:.2f}..{high[1]:.2f} | z {low[2]:.3f}..{high[2]:.3f}")
    if abs(low[2]) > 0.001:
        fail("Rombongan pengangkatan tidak menapak tanah")
    if high[1] > BALAI_LANTAI[2]:
        fail("Rombongan pengangkatan masuk ke dalam Balai")
    for obj in (usungan, tempayan, pengusung, penjaga):
        if max((obj.matrix_world @ vertex.co).z for vertex in obj.data.vertices) > 2.4:
            fail(f"{obj.name} terlalu tinggi untuk rombongan pejalan")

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
        if name.startswith(CENTER_PREFIX):
            nearest_ok = True
            nearest_text = "dikecualikan (poros di pusat)"
        elif name.startswith("MNJ_"):
            nearest_ok = True
            nearest_text = "dikecualikan (lingkar Manganjan r 4 m)"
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
        objects = grup[HOTSPOT_GROUPS[hotspot_id]]
        distance = jarak_ke_permukaan(world, objects)
        sunken = di_dalam_solid(world, objects)
        terbaca = tuple(round(value, 2) for value in world)
        jarak = "n/a" if distance is None else f"{distance:.3f} m"
        print(f"  {hotspot_id}: {point} -> {terbaca} | jarak ke permukaan {jarak} | di dalam solid: {sunken}")
        if sunken or distance is None or distance > 0.35:
            hotspot_ok = False
    if not hotspot_ok:
        fail("Hotspot tidak menempel pada objek baru")

    print(f"Objek diperiksa: {len(semua)} mesh baru")
    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)

