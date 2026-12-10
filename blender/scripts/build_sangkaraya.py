"""Bangun detail Sangkaraya (Sangkai Raya) di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_sangkaraya.py

Mesh SKR_Sangkai_Raya lama diganti Empty "SKR_Sangkai_Raya" di (0, 0, 0) beserta
anak mesh SKR_Tiang_Utama, SKR_Tiang_Pendamping, SKR_Kain, SKR_Bendera,
SKR_Lamiang, SKR_Pagar. Semua koordinat anak bersatuan meter dan relatif
terhadap Empty induknya. Bendera berkibar mendatar dari puncak tiang (bukan
menggantung) dengan pinggiran merah 0,04 m dan motif bulan sabit + matahari di
kedua sisi. Seluruh bentuk dan ukuran adalah ASUMSI (D-031) dari brief dan unsur
Anjani (2020); material hanya Principled BSDF dengan Base Color, roughness 0,8,
tanpa tekstur dan tanpa UV.
"""

import math
import sys
from collections import namedtuple
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_sandung import box, cylinder, footprint, hex_to_linear, triangle_count

COLLECTION_NAME = "02_SARANA"
ROOT_NAME = "SKR_Sangkai_Raya"
ROOT_LOCATION = (0.0, 0.0, 0.0)
CHILD_NAMES = (
    "SKR_Tiang_Utama",
    "SKR_Tiang_Pendamping",
    "SKR_Kain",
    "SKR_Bendera",
    "SKR_Lamiang",
    "SKR_Pagar",
)
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_TRIANGLES = 2500
MAX_RADIUS = 2.0
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_PREFIX = "SKR_"
ROUGHNESS = 0.8
SPECULAR_LEVEL = 0.2

TIANG_UTAMA_TINGGI = 10.0
TIANG_UTAMA_RADIUS = 0.07
TIANG_UTAMA_SEGMEN = 8
RUAS_JARAK = 0.5
RUAS_TONJOL = 0.01
RUAS_TINGGI = 0.03
RUAS_SEGMEN = 6

TIANG_PENDAMPING_RADIUS = 0.05
TIANG_PENDAMPING_SEGMEN = 6
# (x, y, tinggi): 4 tiang arah mata angin + 4 tiang diagonal.
TIANG_PENDAMPING = (
    (1.2, 0.0, 6.5),
    (-1.2, 0.0, 6.5),
    (0.0, 1.2, 6.5),
    (0.0, -1.2, 6.5),
    (0.85, 0.85, 5.5),
    (-0.85, 0.85, 5.5),
    (0.85, -0.85, 5.5),
    (-0.85, -0.85, 5.5),
)

KAIN_PROFIL = ((0.0, 0.20), (0.30, 0.155), (0.45, 0.125), (2.5, 0.115))
KAIN_SEGMEN = 12
KAIN_PITA = ((0.3, 0.06), (2.3, 0.06))
KAIN_PITA_TEBAL = 0.008

BENDERA_SEGMEN = 6
BENDERA_LEBAR_BORDER = 0.04
BENDERA_GELOMBANG = 1.5
Bendera = namedtuple("Bendera", "asal arah s_mulai panjang tinggi z_puncak turun amplitudo")
_DIAGONAL = 0.7071067811865476
BENDERA = (
    Bendera((0.0, 0.0), (1.0, 0.0), 0.09, 3.0, 0.45, 9.98, 0.30, 0.15),
    Bendera((1.2, 0.0), (1.0, 0.0), 0.055, 2.0, 0.35, 6.42, 0.20, 0.15),
    Bendera((-1.2, 0.0), (-1.0, 0.0), 0.055, 2.0, 0.35, 6.42, 0.20, 0.15),
    Bendera((0.0, 1.2), (0.0, 1.0), 0.055, 2.0, 0.35, 6.42, 0.20, 0.15),
    Bendera((0.0, -1.2), (0.0, -1.0), 0.055, 2.0, 0.35, 6.42, 0.20, 0.15),
    Bendera((0.85, 0.85), (_DIAGONAL, _DIAGONAL), 0.055, 1.8, 0.30, 5.42, 0.18, 0.15),
    Bendera((-0.85, 0.85), (-_DIAGONAL, _DIAGONAL), 0.055, 1.8, 0.30, 5.42, 0.18, 0.15),
    Bendera((0.85, -0.85), (_DIAGONAL, -_DIAGONAL), 0.055, 1.8, 0.30, 5.42, 0.18, 0.15),
    Bendera((-0.85, -0.85), (-_DIAGONAL, -_DIAGONAL), 0.055, 1.8, 0.30, 5.42, 0.18, 0.15),
)
MOTIF_TINGGI_FAKTOR = 0.6
MOTIF_TEBAL_SABIT = 0.30
MOTIF_RADIUS_CAKRAM = 0.45
MOTIF_JARAK_FAKTOR = 0.40
MOTIF_SEGMEN = 8
MOTIF_CAKRAM_SEGMEN = 10
MOTIF_TEBAL_PELAT = 0.002

LAMIANG_UNTAI = ((45.0, 0.17), (135.0, 0.17), (225.0, 0.17), (315.0, 0.17))
LAMIANG_BUTIR = 12
LAMIANG_Z_ATAS = 3.37
LAMIANG_Z_BAWAH = 2.43
BUTIR_RADIUS = (0.035, 0.035, 0.032)

PAGAR_SISI = 2.8
PAGAR_TINGGI = 0.6
PAGAR_TIANG = 0.06
PAGAR_SETENGAH = PAGAR_SISI / 2 - PAGAR_TIANG / 2
PAGAR_TIANG_POSISI = tuple(
    (x, y)
    for x in (-PAGAR_SETENGAH, 0.0, PAGAR_SETENGAH)
    for y in (-PAGAR_SETENGAH, 0.0, PAGAR_SETENGAH)
    if not (x == 0.0 and y == 0.0)
)
PAGAR_REL_Z = (0.22, 0.45)
PAGAR_REL = (0.04, 0.05)

PALETTE = {
    "bambu": "#A88B3D",
    "kain": "#F2C230",
    "merah": "#B0302A",
    "putih": "#EDE6D6",
}

# Posisi hotspot di web/content/hotspots.json (koordinat glTF) yang diperiksa
# jaraknya ke permukaan mesh Sangkaraya; ubah di kedua tempat bila berubah.
HOTSPOT_CANDIDATE = ("sangkai-raya", (0.0, 2.6, 0.22))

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
    offset = 0
    for part_verts, part_faces, key in parts:
        if part_verts is not None:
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

    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    obj.location = (0.0, 0.0, 0.0)
    return obj



def bagian_tiang_utama():
    parts = [
        (*cylinder((0.0, 0.0), 0.0, TIANG_UTAMA_TINGGI, TIANG_UTAMA_RADIUS, TIANG_UTAMA_SEGMEN), "bambu")
    ]
    z = RUAS_JARAK
    while z < TIANG_UTAMA_TINGGI - 1e-6:
        verts, faces = cylinder(
            (0.0, 0.0), z - RUAS_TINGGI / 2, z + RUAS_TINGGI / 2, TIANG_UTAMA_RADIUS + RUAS_TONJOL, RUAS_SEGMEN
        )
        parts.append((verts, faces, "bambu"))
        z += RUAS_JARAK
    return parts


def bagian_tiang_pendamping():
    parts = []
    for x, y, tinggi in TIANG_PENDAMPING:
        verts, faces = cylinder((x, y), 0.0, tinggi, TIANG_PENDAMPING_RADIUS, TIANG_PENDAMPING_SEGMEN)
        parts.append((verts, faces, "bambu"))
    return parts


def kain_radius(z):
    """Radius kain pada tinggi z (interpolasi linear profil kain)."""
    for index in range(len(KAIN_PROFIL) - 1):
        z0, r0 = KAIN_PROFIL[index]
        z1, r1 = KAIN_PROFIL[index + 1]
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return KAIN_PROFIL[-1][1]


def kain_band(z, tinggi):
    """Pita melingkar: tabung terbuka 12 sisi sedikit lebih besar dari kain pada tinggi z."""
    verts, faces = cylinder((0.0, 0.0), z - tinggi / 2, z + tinggi / 2, kain_radius(z) + KAIN_PITA_TEBAL, KAIN_SEGMEN)
    return verts, faces[:KAIN_SEGMEN]


def bagian_kain():
    """Kain kuning melilit tiang utama (melebar di bawah seperti rok) + 2 pita merah melingkar."""
    verts = []
    faces = []
    for z, radius in KAIN_PROFIL:
        for index in range(KAIN_SEGMEN):
            angle = 2 * math.pi * index / KAIN_SEGMEN
            verts.append((radius * math.cos(angle), radius * math.sin(angle), z))
    for level in range(len(KAIN_PROFIL) - 1):
        for index in range(KAIN_SEGMEN):
            following = (index + 1) % KAIN_SEGMEN
            faces.append(
                (
                    level * KAIN_SEGMEN + index,
                    level * KAIN_SEGMEN + following,
                    (level + 1) * KAIN_SEGMEN + following,
                    (level + 1) * KAIN_SEGMEN + index,
                )
            )
    faces.append(tuple(range(KAIN_SEGMEN)))
    faces.append(tuple(range((len(KAIN_PROFIL) - 1) * KAIN_SEGMEN, len(KAIN_PROFIL) * KAIN_SEGMEN)))
    parts = [(verts, faces, "kain")]
    for z, tinggi in KAIN_PITA:
        band_verts, band_faces = kain_band(z, tinggi)
        parts.append((band_verts, band_faces, "merah"))
    return parts


def titik_bendera(spec, s, z, geser_normal):
    """Titik pada bidang bendera: s = jarak mendatar dari pangkal, geser_normal = arah tegak lurus bidang."""
    dx, dy = spec.arah
    nx, ny = -dy, dx
    u = (s - spec.s_mulai) / spec.panjang
    gelombang = spec.amplitudo * math.sin(2 * math.pi * BENDERA_GELOMBANG * u)
    jarak = gelombang + geser_normal
    return (
        spec.asal[0] + dx * s + nx * jarak,
        spec.asal[1] + dy * s + ny * jarak,
        z,
    )


def tepi_atas(spec, s):
    """Tinggi tepi atas bendera pada jarak s; ujung luar turun sedikit sebesar spec.turun."""
    return spec.z_puncak - spec.turun * (s - spec.s_mulai) / spec.panjang


def bendera_parts(spec):
    """Bendera berkibar mendatar: bidang 6 segmen + gelombang statis + pinggiran merah 0,04 m."""
    border = BENDERA_LEBAR_BORDER
    dalam_mulai = spec.s_mulai + border
    dalam_akhir = spec.s_mulai + spec.panjang - border
    kolom = [spec.s_mulai, dalam_mulai]
    for index in range(1, BENDERA_SEGMEN):
        kolom.append(dalam_mulai + (dalam_akhir - dalam_mulai) * index / BENDERA_SEGMEN)
    kolom.append(dalam_akhir)
    kolom.append(spec.s_mulai + spec.panjang)

    verts = []
    for s in kolom:
        atas = tepi_atas(spec, s)
        verts.extend(
            (
                titik_bendera(spec, s, atas, 0.0),
                titik_bendera(spec, s, atas - border, 0.0),
                titik_bendera(spec, s, atas - spec.tinggi + border, 0.0),
                titik_bendera(spec, s, atas - spec.tinggi, 0.0),
            )
        )

    kain_faces = []
    merah_faces = []
    for c in range(len(kolom) - 1):
        for r in range(3):
            awal = c * 4 + r
            lanjut = (c + 1) * 4 + r
            quad = (awal, lanjut, lanjut + 1, awal + 1)
            pinggir = c in (0, len(kolom) - 2) or r in (0, 2)
            (merah_faces if pinggir else kain_faces).append(quad)
    parts = [(verts, merah_faces, "merah"), (None, kain_faces, "kain")]

    tinggi_motif = MOTIF_TINGGI_FAKTOR * spec.tinggi
    radius_sabit = tinggi_motif / 2
    tebal_sabit = MOTIF_TEBAL_SABIT * radius_sabit
    radius_cakram = MOTIF_RADIUS_CAKRAM * radius_sabit
    jarak_motif = MOTIF_JARAK_FAKTOR * radius_sabit
    s_tengah = spec.s_mulai + spec.panjang / 2
    z_tengah = tepi_atas(spec, s_tengah) - spec.tinggi / 2
    lebar_motif = 2 * radius_sabit + jarak_motif + 2 * radius_cakram
    s_kiri = s_tengah - lebar_motif / 2
    s_sabit = s_kiri + radius_sabit
    s_cakram = s_kiri + 2 * radius_sabit + jarak_motif + radius_cakram
    dalam = radius_sabit - tebal_sabit
    sudut = [math.radians(38 + (360 - 76) * index / MOTIF_SEGMEN) for index in range(MOTIF_SEGMEN + 1)]
    langkah = MOTIF_SEGMEN + 1
    sabit_faces = [(index, index + 1, langkah + index + 1, langkah + index) for index in range(MOTIF_SEGMEN)]

    for sisi in (1.0, -1.0):
        geser = sisi * MOTIF_TEBAL_PELAT
        sabit_verts = [
            titik_bendera(
                spec, s_sabit + radius_sabit * math.cos(nilai), z_tengah + radius_sabit * math.sin(nilai), geser
            )
            for nilai in sudut
        ]
        sabit_verts += [
            titik_bendera(spec, s_sabit + dalam * math.cos(nilai), z_tengah + dalam * math.sin(nilai), geser)
            for nilai in sudut
        ]
        parts.append((sabit_verts, sabit_faces, "putih"))

        cakram_verts = [
            titik_bendera(
                spec,
                s_cakram + radius_cakram * math.cos(2 * math.pi * index / MOTIF_CAKRAM_SEGMEN),
                z_tengah + radius_cakram * math.sin(2 * math.pi * index / MOTIF_CAKRAM_SEGMEN),
                geser,
            )
            for index in range(MOTIF_CAKRAM_SEGMEN)
        ]
        parts.append((cakram_verts, (tuple(range(MOTIF_CAKRAM_SEGMEN)),), "merah"))
    return parts


def butir(center, radius):
    """Satu butir lamiang: belah ketupat low-poly 8 segitiga."""
    cx, cy, cz = center
    rx, ry, rz = radius
    verts = [
        (cx + rx, cy, cz),
        (cx, cy + ry, cz),
        (cx - rx, cy, cz),
        (cx, cy - ry, cz),
        (cx, cy, cz + rz),
        (cx, cy, cz - rz),
    ]
    faces = [(4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0), (5, 1, 0), (5, 2, 1), (5, 3, 2), (5, 0, 3)]
    return verts, faces


def bagian_lamiang():
    parts = []
    langkah = (LAMIANG_Z_ATAS - LAMIANG_Z_BAWAH) / (LAMIANG_BUTIR - 1)
    for sudut_derajat, radius in LAMIANG_UNTAI:
        sudut = math.radians(sudut_derajat)
        for index in range(LAMIANG_BUTIR):
            z = LAMIANG_Z_ATAS - langkah * index
            center = (radius * math.cos(sudut), radius * math.sin(sudut), z)
            verts, faces = butir(center, BUTIR_RADIUS)
            parts.append((verts, faces, "merah"))
    return parts


def bagian_pagar():
    """Pagar bambu persegi 2,8 x 2,8 m: 8 tiang + 2 rel per sisi."""
    parts = []
    for x, y in PAGAR_TIANG_POSISI:
        verts, faces = box((x, y, PAGAR_TINGGI / 2), (PAGAR_TIANG, PAGAR_TIANG, PAGAR_TINGGI))
        parts.append((verts, faces, "bambu"))
    panjang_rel = 2 * PAGAR_SETENGAH
    for z in PAGAR_REL_Z:
        for sisi in (-1, 1):
            verts, faces = box((0.0, sisi * PAGAR_SETENGAH, z), (panjang_rel, PAGAR_REL[0], PAGAR_REL[1]))
            parts.append((verts, faces, "bambu"))
            verts, faces = box((sisi * PAGAR_SETENGAH, 0.0, z), (PAGAR_REL[0], panjang_rel, PAGAR_REL[1]))
            parts.append((verts, faces, "bambu"))
    return parts


def puncak_world(objects):
    return max((obj.matrix_world @ vertex.co).z for obj in objects for vertex in obj.data.vertices)


def radius_world(objects):
    return max(
        math.hypot(*(obj.matrix_world @ vertex.co).xy) for obj in objects for vertex in obj.data.vertices
    )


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


def bersihkan_sebelumnya():
    lama = [
        obj
        for obj in bpy.data.objects
        if obj.name == ROOT_NAME
        or obj.name in CHILD_NAMES
        or (obj.parent is not None and obj.parent.name == ROOT_NAME)
    ]
    for obj in lama:
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)
    sisa = [nama for nama in (ROOT_NAME, *CHILD_NAMES) if bpy.data.objects.get(nama) is not None]
    if sisa:
        fail("Objek lama masih ada setelah pembersihan: " + ", ".join(sisa))


def main():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")

    collection = bpy.data.collections.get(COLLECTION_NAME)
    if collection is None:
        fail(f"Collection '{COLLECTION_NAME}' tidak ada di scene")

    bersihkan_sebelumnya()
    for key in PALETTE:
        MATERIALS[key] = material(f"MAT_SKR_{key.capitalize()}", key)

    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = ROOT_LOCATION
    collection.objects.link(root)

    builders = (
        ("SKR_Tiang_Utama", bagian_tiang_utama),
        ("SKR_Tiang_Pendamping", bagian_tiang_pendamping),
        ("SKR_Kain", bagian_kain),
        ("SKR_Bendera", bagian_bendera),
        ("SKR_Lamiang", bagian_lamiang),
        ("SKR_Pagar", bagian_pagar),
    )
    if tuple(nama for nama, _builder in builders) != CHILD_NAMES:
        fail("Daftar nama anak tidak cocok dengan CHILD_NAMES")

    dibuat = []
    for nama, builder in builders:
        obj = new_object(nama, builder(), collection, root)
        dibuat.append(obj)
        print(f"  {nama}: {len(obj.data.vertices)} verteks, {len(obj.data.polygons)} face")

    bpy.context.view_layer.update()

    total = triangle_count(dibuat)
    print(f"Sangkaraya: {len(dibuat)} mesh anak, {total} segitiga (batas {MAX_TRIANGLES})")
    if total > MAX_TRIANGLES:
        fail(f"Sangkaraya memakai {total} segitiga, melebihi batas {MAX_TRIANGLES}")

    puncak = puncak_world(dibuat)
    tanpa_bendera = [obj for obj in dibuat if obj.name != "SKR_Bendera"]
    footprint_radius = radius_world(tanpa_bendera)
    rentang_bendera = radius_world([obj for obj in dibuat if obj.name == "SKR_Bendera"])
    print(
        f"Tinggi terukur: {puncak:.3f} m | radius footprint {footprint_radius:.3f} m (batas {MAX_RADIUS}, "
        f"bendera tidak dihitung; ujung bendera {rentang_bendera:.3f} m)"
    )
    if abs(puncak - TIANG_UTAMA_TINGGI) > 0.01:
        fail(f"Tinggi Sangkaraya {puncak:.3f} m, seharusnya {TIANG_UTAMA_TINGGI} m")
    if footprint_radius > MAX_RADIUS:
        fail(f"Radius footprint {footprint_radius:.3f} m melebihi batas {MAX_RADIUS} m")
    for obj in dibuat:
        print(f"  {obj.name}: radius {radius_world([obj]):.3f} m")

    exported = []
    for nama in EXPORT_COLLECTIONS:
        export_collection = bpy.data.collections.get(nama)
        if export_collection is None:
            fail(f"Collection '{nama}' tidak ada di scene")
        exported.extend(export_collection.objects)
    print(f"Scene (01_ENV + 02_SARANA + 03_PERLENGKAPAN): {triangle_count(exported)} segitiga, {len(exported)} objek")

    print("Clearance XY (radius bbox <= 17.5 m, titik terdekat >= 6.0 m dari pusat):")
    clearance_ok = True
    for nama, radius, nearest in footprint(exported):
        if nama.startswith(CLEARANCE_SKIP_PREFIX):
            continue
        radius_ok = radius <= MAX_RADII
        if nama.startswith("MNJ_"):
            print(f"  {nama}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat dikecualikan (lingkar Manganjan r 4 m)")
            clearance_ok = clearance_ok and radius_ok
            continue
        if nama.startswith(CENTER_PREFIX):
            nearest_ok = True
            nearest_text = "dikecualikan (poros di pusat)"
        else:
            nearest_ok = nearest >= MIN_NEAREST
            nearest_text = f"{nearest:.2f} m {'PASS' if nearest_ok else 'FAIL'}"
        clearance_ok = clearance_ok and radius_ok and nearest_ok
        print(f"  {nama}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat {nearest_text}")
    if not clearance_ok:
        fail("Clearance tidak memenuhi kriteria")

    hotspot_id, point = HOTSPOT_CANDIDATE
    world = Vector((point[0], -point[2], point[1]))
    jarak = jarak_ke_permukaan(world, dibuat)
    terbaca = tuple(round(nilai, 2) for nilai in world)
    print(f"Hotspot {hotspot_id}: glTF {point} -> Blender {terbaca} | jarak ke permukaan {jarak:.3f} m")
    if jarak is None or not 0.03 <= jarak <= 0.35:
        fail(f"Hotspot {hotspot_id} tidak menempel pada objek Sangkaraya")

    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


def bagian_bendera():
    parts = []
    for spec in BENDERA:
        parts.extend(bendera_parts(spec))
    return parts


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)
