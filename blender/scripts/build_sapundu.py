"""Bangun detail Sapundu Hatue, Bawi, dan Rahu Nyampang di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_sapundu.py

Mesh lama SPD_Hatue, SPD_Bawi, dan SPD_Rahu_Nyampang diganti Empty + anak mesh.
Figur menghadap -Y sesuai konvensi scene (D-012). Ukuran dan gaya ukiran adalah
ASUMSI (D-030, D-040); material hanya Principled Base Color, tanpa tekstur dan
tanpa UV.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_sandung import BOX_FACES, box, cylinder, footprint, hex_to_linear, triangle_count

COLLECTION_NAME = "02_SARANA"
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_SAPUNDU_TRIANGLES = 1500
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_OBJECT = "SKR_Sangkai_Raya"

TIANG_RADIUS = 0.20
TIANG_SEGMENTS = 8
CINCIN_TONJOL = 0.03
CINCIN_TINGGI = 0.06
CINCIN_POSISI = (0.25, 0.55, 0.85)
TALI_Z = 0.35
TALI_MAJOR = 0.21
TALI_MINOR = 0.02
ALAS_PATUNG = (0.44, 0.44, 0.10)

FIGUR_TINGGI = 1.0
FIGUR_KEPALA = 0.30
KEPALA_LEBAR = 0.26
TOPI_TINGGI = 0.06
KAKI_LEBAR = 0.14
KAKI_DALAM = 0.18
BETIS_DALAM = 0.16
LUTUT_MAJU = 0.03
HOTSPOT_CANDIDATE = ("sapundu", (-2.6, 1.2, -9.33))

# Sapundu Rahu Nyampang (D-040): satu tiang, dua cabang Y, figur sepasang,
# figur tengah, dan naga melilit. Semua ukuran ASUMSI dari brief.
RAHU_BATANG_TINGGI = 2.6
RAHU_BATANG_RADIUS = 0.175
RAHU_BATANG_SEGMENTS = 8
RAHU_CABANG_Z = 2.6
RAHU_CABANG_MIRING = 35.0
RAHU_CABANG_PANJANG = 1.0
RAHU_CABANG_RADIUS = 0.10
RAHU_CABANG_UJUNG_RADIUS = 0.085
RAHU_NAGA_Z0 = 0.2
RAHU_NAGA_Z1 = 1.4
RAHU_NAGA_PUTARAN = 2.0
RAHU_NAGA_RADIUS = 0.08
RAHU_NAGA_UJUNG_RADIUS = 0.03
RAHU_NAGA_LANGKAH = 36
RAHU_NAGA_SISIK = 24
RAHU_NAGA_SISIK_UKURAN = 0.045
RAHU_TOLERANSI_TINGGI = 0.10

SAPUNDU = (
    ("SPD_Hatue", (-2.6, 9.6, 0.0), 2.7, "hatue"),
    ("SPD_Bawi", (2.6, 9.6, 0.0), 2.5, "bawi"),
    ("SPD_Rahu_Nyampang", (-4.2, 12.0, 0.0), 3.4, "rahu_nyampang"),
)

PALETTE = {
    "kayu": "#4A3526",
    "mata": "#EDE6D6",
    "merah": "#B0302A",
    "rotan": "#8A6A3A",
    "kayu_tua": "#5A4E44",
    "aksen": "#4F8A8B",
    "naga": "#3D7A45",
    "sisik": "#CFC6B0",
}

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
    bsdf.inputs["Roughness"].default_value = 0.8
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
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


def frustum(z0, z1, bottom, top):
    """Kotak terpancung: bottom dan top = (lebar_x, lebar_y)."""
    bx, by = bottom[0] / 2, bottom[1] / 2
    tx, ty = top[0] / 2, top[1] / 2
    verts = [
        (-bx, -by, z0),
        (bx, -by, z0),
        (bx, by, z0),
        (-bx, by, z0),
        (-tx, -ty, z1),
        (tx, -ty, z1),
        (tx, ty, z1),
        (-tx, ty, z1),
    ]
    return verts, BOX_FACES


def cone(center_xy, z0, z1, radius, segments=8):
    cx, cy = center_xy
    verts = [
        (cx + radius * math.cos(2 * math.pi * index / segments), cy + radius * math.sin(2 * math.pi * index / segments), z0)
        for index in range(segments)
    ]
    verts.append((cx, cy, z1))
    faces = []
    for index in range(segments):
        faces.append((index, (index + 1) % segments, segments))
    faces.append(tuple(range(segments - 1, -1, -1)))
    return verts, faces


def torus(center_xy, z, major_radius, minor_radius, major_segments=12, minor_segments=4):
    cx, cy = center_xy
    verts = []
    for index in range(major_segments):
        major = 2 * math.pi * index / major_segments
        for step in range(minor_segments):
            minor = 2 * math.pi * step / minor_segments
            radius = major_radius + minor_radius * math.cos(minor)
            verts.append(
                (
                    cx + radius * math.cos(major),
                    cy + radius * math.sin(major),
                    z + minor_radius * math.sin(minor),
                )
            )
    faces = []
    for index in range(major_segments):
        following = (index + 1) % major_segments
        for step in range(minor_segments):
            next_step = (step + 1) % minor_segments
            faces.append(
                (
                    index * minor_segments + step,
                    following * minor_segments + step,
                    following * minor_segments + next_step,
                    index * minor_segments + next_step,
                )
            )
    return verts, faces


def kerangka(arah):
    """Dua sumbu tegak lurus terhadap `arah` untuk menyusun ring tube."""
    d = Vector(arah).normalized()
    u = Vector((0.0, 0.0, 1.0)).cross(d)
    if u.length < 1e-6:
        u = Vector((1.0, 0.0, 0.0))
    u.normalize()
    v = d.cross(u).normalized()
    return d, u, v


def tube(start, end, radius_start, radius_end, segments=8):
    """Tabung 8 sisi antara dua titik, dengan penutup di kedua ujung."""
    a = Vector(start)
    b = Vector(end)
    _d, u, v = kerangka(b - a)
    verts = []
    for center, radius in ((a, radius_start), (b, radius_end)):
        for index in range(segments):
            angle = 2 * math.pi * index / segments
            verts.append(tuple(center + u * (radius * math.cos(angle)) + v * (radius * math.sin(angle))))
    faces = []
    for index in range(segments):
        following = (index + 1) % segments
        faces.append((index, following, segments + following, segments + index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(range(segments, 2 * segments)))
    return verts, faces


def sweep(points, radii, segments=8):
    """Tabung mengikuti daftar titik (dipakai untuk badan naga yang melilit)."""
    count = len(points)
    verts = []
    for index, point in enumerate(points):
        if index == 0:
            tangent = points[1] - points[0]
        elif index == count - 1:
            tangent = points[-1] - points[-2]
        else:
            tangent = points[index + 1] - points[index - 1]
        _d, u, v = kerangka(tangent)
        for step in range(segments):
            angle = 2 * math.pi * step / segments
            verts.append(
                tuple(point + u * (radii[index] * math.cos(angle)) + v * (radii[index] * math.sin(angle)))
            )
    faces = []
    for index in range(count - 1):
        for step in range(segments):
            following = (step + 1) % segments
            faces.append(
                (
                    index * segments + step,
                    index * segments + following,
                    (index + 1) * segments + following,
                    (index + 1) * segments + step,
                )
            )
    faces.append(tuple(range(segments - 1, -1, -1)))
    last = (count - 1) * segments
    faces.append(tuple(range(last, last + segments)))
    return verts, faces


def kerangka_bagian(sign, miring):
    """Sumbu bagian pada bidang XZ: d memanjang (miring derajat dari vertikal),
    w tegak lurus dengan komponen +z."""
    tilt = math.radians(miring)
    d = Vector((sign * math.sin(tilt), 0.0, math.cos(tilt)))
    w = Vector((-sign * math.cos(tilt), 0.0, math.sin(tilt)))
    return d, w


def box_bagian(sign, miring, u, y, w, size):
    """Kotak pada kerangka bagian: size = (panjang u, lebar y, tebal w)."""
    d, w_axis = kerangka_bagian(sign, miring)
    center = Vector((0.0, 0.0, RAHU_CABANG_Z)) + d * u + w_axis * w + Vector((0.0, y, 0.0))
    axes = Matrix((d, Vector((0.0, 1.0, 0.0)), w_axis)).transposed().to_3x3()
    verts = []
    for sx, sy, sz in (
        (-1, -1, -1),
        (1, -1, -1),
        (1, 1, -1),
        (-1, 1, -1),
        (-1, -1, 1),
        (1, -1, 1),
        (1, 1, 1),
        (-1, 1, 1),
    ):
        offset = Vector((sx * size[0] / 2, sy * size[1] / 2, sz * size[2] / 2))
        verts.append(tuple(center + axes @ offset))
    return verts, BOX_FACES


def titik_naga(t):
    """Titik sumbu naga yang melilit batang 2 putaran, dari bawah ke atas; ujung
    atas berhenti di sisi -Y supaya kepala menghadap depan."""
    belit = -math.pi / 2 - 2 * math.pi * RAHU_NAGA_PUTARAN * t
    radius = RAHU_BATANG_RADIUS + radius_naga(t) * 0.9
    return Vector(
        (
            radius * math.cos(belit),
            radius * math.sin(belit),
            RAHU_NAGA_Z0 + (RAHU_NAGA_Z1 - RAHU_NAGA_Z0) * t,
        )
    )


def radius_naga(t):
    """Ekor (bagian bawah) paling kecil, badan menebal ke arah kepala di atas."""
    return RAHU_NAGA_UJUNG_RADIUS + (RAHU_NAGA_RADIUS - RAHU_NAGA_UJUNG_RADIUS) * t


def bagian_batang():
    return [
        (
            *cylinder((0.0, 0.0), 0.0, RAHU_BATANG_TINGGI, RAHU_BATANG_RADIUS, RAHU_BATANG_SEGMENTS),
            "kayu_tua",
        )
    ]


def bagian_cabang():
    parts = []
    tilt = math.radians(RAHU_CABANG_MIRING)
    for sign in (-1, 1):
        ujung = (
            sign * RAHU_CABANG_PANJANG * math.sin(tilt),
            0.0,
            RAHU_CABANG_Z + RAHU_CABANG_PANJANG * math.cos(tilt),
        )
        parts.append(
            (
                *tube(
                    (0.0, 0.0, RAHU_CABANG_Z),
                    ujung,
                    RAHU_CABANG_RADIUS,
                    RAHU_CABANG_UJUNG_RADIUS,
                    RAHU_BATANG_SEGMENTS,
                ),
                "kayu_tua",
            )
        )
    return parts


def bagian_figur_atas():
    """Sepasang figur berhadapan yang menyatu di lekuk cabang (D-040): masing-masing
    ±0,9 m terbaring sepanjang cabangnya, badan menempel cabang, kepala di ujung
    cabang, pinggul bertemu di lekuk Y. Laki-laki berikat kepala aksen, perempuan
    bersanggul. Menghadap -Y, tanpa detail anatomi."""
    parts = [(*frustum(2.48, 2.78, (0.30, 0.22), (0.16, 0.14)), "kayu_tua")]
    for sign in (-1, 1):
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.12, 0.0, 0.13, (0.16, 0.20, 0.20)), "kayu_tua"))
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.41, 0.0, 0.14, (0.38, 0.22, 0.22)), "kayu_tua"))
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.41, 0.0, 0.14, (0.07, 0.235, 0.235)), "aksen"))
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.63, 0.0, 0.145, (0.06, 0.12, 0.14)), "kayu_tua"))
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.78, 0.0, 0.15, (0.24, 0.22, 0.24)), "kayu_tua"))
        parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.78, -0.12, 0.15, (0.12, 0.02, 0.10)), "kayu_tua"))
        for side in (-1, 1):
            parts.append(
                (*box_bagian(sign, RAHU_CABANG_MIRING, 0.46, side * 0.125, 0.11, (0.26, 0.05, 0.08)), "kayu_tua")
            )
        if sign > 0:
            parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.70, 0.0, 0.15, (0.05, 0.245, 0.245)), "aksen"))
        else:
            parts.append((*box_bagian(sign, RAHU_CABANG_MIRING, 0.82, 0.145, 0.12, (0.10, 0.08, 0.10)), "kayu_tua"))
    return parts


def bagian_figur_tengah():
    """Figur kecil menempel di tengah batang: tinggi 0,7 m (z 1,40-2,10), lebar
    0,30 m, menonjol 0,15 m ke -Y. Kepala dengan mata putih dan garis mulut
    seperti figur Sapundu Hatue/Bawi."""
    parts = [
        (*box((0.0, -0.25, 1.50), (0.22, 0.16, 0.20)), "kayu_tua"),
        (*box((0.0, -0.25, 1.72), (0.26, 0.16, 0.24)), "kayu_tua"),
        (*box((0.0, -0.25, 1.66), (0.27, 0.17, 0.05)), "aksen"),
        (*box((0.0, -0.25, 1.87), (0.30, 0.16, 0.06)), "kayu_tua"),
        (*box((0.0, -0.25, 1.895), (0.10, 0.13, 0.05)), "kayu_tua"),
        (*box((0.0, -0.25, 2.01), (0.20, 0.18, 0.18)), "kayu_tua"),
        (*box((0.0, -0.25, 2.055), (0.21, 0.19, 0.03)), "aksen"),
        (*box((0.0, -0.345, 1.965), (0.10, 0.015, 0.018)), "merah"),
    ]
    for side in (-1, 1):
        parts.append((*box((side * 0.125, -0.25, 1.72), (0.05, 0.14, 0.22)), "kayu_tua"))
        parts.append((*box((side * 0.05, -0.345, 2.03), (0.045, 0.02, 0.035)), "mata"))
    return parts


def bagian_naga():
    """Naga melilit batang 2 putaran (z 0,2-1,4): satu tabung 8 sisi tanpa putus,
    badan Ø0,16 mengecil ke ekor Ø0,06 di bawah, 24 tonjolan sisik, kepala Ø0,22
    menyatu dengan ujung atas tabung di sisi -Y dan bermoncong."""
    titik = []
    radii = []
    for index in range(RAHU_NAGA_LANGKAH):
        t = index / (RAHU_NAGA_LANGKAH - 1)
        titik.append(titik_naga(t))
        radii.append(radius_naga(t))
    parts = [(*sweep(titik, radii, 8), "naga")]
    for index in range(RAHU_NAGA_SISIK):
        t = (index + 0.5) / RAHU_NAGA_SISIK
        pusat = titik_naga(t)
        arah = Vector((pusat.x, pusat.y, 0.0)).normalized()
        tonjol = pusat + arah * (radius_naga(t) + 0.01)
        ukuran = RAHU_NAGA_SISIK_UKURAN
        parts.append((*box((tonjol.x, tonjol.y, tonjol.z), (ukuran, ukuran, ukuran)), "sisik"))
    parts.append((*box((0.0, -0.30, 1.29), (0.22, 0.22, 0.22)), "naga"))
    parts.append((*box((0.0, -0.43, 1.28), (0.10, 0.12, 0.10)), "naga"))
    return parts


def bagian_rahu(nama, collection, root):
    builders = (
        (f"{nama}_Batang", bagian_batang),
        (f"{nama}_Cabang", bagian_cabang),
        (f"{nama}_Figur_Atas", bagian_figur_atas),
        (f"{nama}_Figur_Tengah", bagian_figur_tengah),
        (f"{nama}_Naga", bagian_naga),
    )
    return [new_object(name, builder(), collection, root) for name, builder in builders]


def bagian_tiang(tinggi_tiang):
    parts = [(*cylinder((0.0, 0.0), 0.0, tinggi_tiang, TIANG_RADIUS, TIANG_SEGMENTS), "kayu")]
    for fraction in CINCIN_POSISI:
        tengah = tinggi_tiang * fraction
        verts, faces = cylinder(
            (0.0, 0.0),
            tengah - CINCIN_TINGGI / 2,
            tengah + CINCIN_TINGGI / 2,
            TIANG_RADIUS + CINCIN_TONJOL,
            TIANG_SEGMENTS,
        )
        parts.append((verts, faces, "kayu"))
    return parts


def bagian_tali():
    return [(*torus((0.0, 0.0), TALI_Z, TALI_MAJOR, TALI_MINOR), "rotan")]


def bagian_alas(z_dasar_figur):
    return [(*box((0.0, 0.0, z_dasar_figur - ALAS_PATUNG[2] / 2), ALAS_PATUNG), "kayu")]


def bagian_figur(z0, jenis):
    """Figur ±1,0 m menghadap -Y: kaki rapat, badan tebal meruncing ke bawah, lengan menempel, kepala besar."""
    parts = []
    atap_kepala = TOPI_TINGGI if jenis == "hatue" else 0.0
    kepala_atas = z0 + FIGUR_TINGGI - atap_kepala
    kepala_bawah = kepala_atas - FIGUR_KEPALA
    tinggi_kaki = tinggi_badan = (kepala_bawah - z0) / 2
    pinggang = z0 + tinggi_kaki
    pundak = pinggang + tinggi_badan
    tengah_kaki = z0 + tinggi_kaki / 2

    for sign in (-1, 1):
        parts.append(
            (
                *box(
                    (sign * KAKI_LEBAR / 2, 0.0, z0 + tinggi_kaki * 0.75),
                    (KAKI_LEBAR, KAKI_DALAM, tinggi_kaki / 2 + 0.01),
                ),
                "kayu",
            )
        )
        parts.append(
            (
                *box(
                    (sign * KAKI_LEBAR / 2, -LUTUT_MAJU, tengah_kaki - 0.01),
                    (KAKI_LEBAR, BETIS_DALAM, tinggi_kaki / 2 + 0.03),
                ),
                "kayu",
            )
        )
    parts.append((*frustum(pinggang, pundak, (0.28, 0.22), (0.42, 0.28)), "kayu"))

    for sign in (-1, 1):
        parts.append(
            (
                *box((sign * 0.235, 0.0, pinggang + 0.20), (0.09, 0.16, 0.24)),
                "kayu",
            )
        )
        parts.append(
            (
                *box((sign * 0.11, -0.10, pinggang + 0.06), (0.22, 0.10, 0.10)),
                "kayu",
            )
        )
    parts.append((*box((0.0, -0.16, pinggang + 0.06), (0.12, 0.06, 0.11)), "kayu"))

    parts.append(
        (
            *box(
                (0.0, 0.0, (kepala_bawah + kepala_atas) / 2),
                (KEPALA_LEBAR, KEPALA_LEBAR, FIGUR_KEPALA),
            ),
            "kayu",
        )
    )
    parts.append((*box((0.0, -KEPALA_LEBAR / 2 - 0.01, kepala_bawah + 0.05), (0.18, 0.06, 0.10)), "kayu"))
    for sign in (-1, 1):
        parts.append(
            (*box((sign * 0.055, -KEPALA_LEBAR / 2 - 0.012, kepala_atas - 0.10), (0.06, 0.03, 0.05)), "mata")
        )
        parts.append(
            (*box((sign * (KEPALA_LEBAR / 2 + 0.015), 0.0, kepala_atas - 0.12), (0.03, 0.06, 0.07)), "kayu")
        )
    parts.append(
        (*box((0.0, -KEPALA_LEBAR / 2 - 0.041, kepala_bawah + 0.05), (0.10, 0.012, 0.018)), "merah")
    )

    if jenis == "hatue":
        parts.append(
            (*cylinder((0.0, 0.0), kepala_atas - 0.05, kepala_atas, KEPALA_LEBAR / 2 + 0.012, 8), "merah")
        )
        parts.append((*cone((0.0, 0.0), kepala_atas, kepala_atas + atap_kepala, 0.16), "kayu"))
    else:
        parts.append(
            (*box((0.0, KEPALA_LEBAR / 2 + 0.05, kepala_atas - 0.09), (0.12, 0.10, 0.12)), "kayu")
        )
        parts.append((*frustum(z0 + 0.17, pinggang + 0.01, (0.30, 0.20), (0.28, 0.20)), "merah"))
    return parts


def buat_sapundu(nama, lokasi, tinggi_total, jenis):
    """Ganti mesh Sapundu lama dengan Empty + anak mesh."""
    if jenis not in ("hatue", "bawi", "rahu_nyampang"):
        fail(f"Jenis Sapundu '{jenis}' tidak dikenal")
    collection = bpy.data.collections.get(COLLECTION_NAME)
    if collection is None:
        fail(f"Collection '{COLLECTION_NAME}' tidak ada di scene")

    lama = bpy.data.objects.get(nama)
    anak_lama = [obj for obj in bpy.data.objects if obj.parent is not None and obj.parent.name == nama]
    for obj in (*anak_lama, lama):
        if obj is None:
            continue
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if isinstance(data, bpy.types.Mesh) and data.users == 0:
            bpy.data.meshes.remove(data)

    root = bpy.data.objects.new(nama, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = lokasi
    collection.objects.link(root)

    if jenis == "rahu_nyampang":
        return root, bagian_rahu(nama, collection, root)

    tinggi_tiang = tinggi_total - 1.1
    if tinggi_tiang <= 0:
        fail(f"Tinggi total {tinggi_total} m terlalu pendek untuk {nama}")
    z_figur = tinggi_tiang + ALAS_PATUNG[2]

    dibuat = [
        new_object(f"{nama}_Tiang", bagian_tiang(tinggi_tiang), collection, root),
        new_object(f"{nama}_Tali", bagian_tali(), collection, root),
        new_object(f"{nama}_Alas", bagian_alas(z_figur), collection, root),
        new_object(f"{nama}_Figur", bagian_figur(z_figur, jenis), collection, root),
    ]
    return root, dibuat


def puncak_world(objects):
    return max(
        (obj.matrix_world @ vertex.co).z for obj in objects for vertex in obj.data.vertices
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


def main():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")

    for key in PALETTE:
        MATERIALS[key] = material(f"MAT_SPD_{key.capitalize()}", key)

    semua_anak = []
    for nama, lokasi, tinggi_total, jenis in SAPUNDU:
        _root, dibuat = buat_sapundu(nama, lokasi, tinggi_total, jenis)
        semua_anak.extend(dibuat)
        tris = triangle_count(dibuat)
        puncak = puncak_world(dibuat)
        print(
            f"{nama} ({jenis}, target {tinggi_total} m): {len(dibuat)} mesh anak, "
            f"{tris} segitiga (batas {MAX_SAPUNDU_TRIANGLES}), tinggi terukur {puncak:.3f} m"
        )
        if tris > MAX_SAPUNDU_TRIANGLES:
            fail(f"{nama} memakai {tris} segitiga, melebihi batas {MAX_SAPUNDU_TRIANGLES}")
        toleransi = RAHU_TOLERANSI_TINGGI if jenis == "rahu_nyampang" else 0.01
        if abs(puncak - tinggi_total) > toleransi:
            fail(f"{nama} tingginya {puncak:.3f} m, seharusnya {tinggi_total} m")

    bpy.context.view_layer.update()

    exported = []
    for name in EXPORT_COLLECTIONS:
        export_collection = bpy.data.collections.get(name)
        if export_collection is None:
            fail(f"Collection '{name}' tidak ada di scene")
        exported.extend(export_collection.objects)
    print(f"Scene (01_ENV + 02_SARANA + 03_PERLENGKAPAN): {triangle_count(exported)} segitiga, {len(exported)} objek")

    print("Clearance XY (radius bbox <= 17.5 m, titik terdekat >= 6.0 m dari pusat):")
    center_root = bpy.data.objects.get(CENTER_OBJECT)
    center_names = {CENTER_OBJECT}
    if center_root is not None:
        center_names.update(obj.name for obj in bpy.data.objects if obj.parent is center_root)
    clearance_ok = True
    for name, radius, nearest in footprint(exported):
        if name.startswith(CLEARANCE_SKIP_PREFIX):
            continue
        radius_ok = radius <= MAX_RADII
        if name.startswith("MNJ_"):
            print(f"  {name}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat dikecualikan (lingkar Manganjan r 4 m)")
            clearance_ok = clearance_ok and radius_ok
            continue
        if name in center_names:
            nearest_ok = True
            nearest_text = "dikecualikan (poros di pusat)"
        else:
            nearest_ok = nearest >= MIN_NEAREST
            nearest_text = f"{nearest:.2f} m {'PASS' if nearest_ok else 'FAIL'}"
        clearance_ok = clearance_ok and radius_ok and nearest_ok
        print(f"  {name}: radius {radius:.2f} m {'PASS' if radius_ok else 'FAIL'} | terdekat {nearest_text}")
    if not clearance_ok:
        fail("Clearance tidak memenuhi kriteria")

    hotspot_id, point = HOTSPOT_CANDIDATE
    world = Vector((point[0], -point[2], point[1]))
    jarak = jarak_ke_permukaan(world, semua_anak)
    terbaca = tuple(round(value, 2) for value in world)
    print(f"Hotspot {hotspot_id}: glTF {point} -> Blender {terbaca} | jarak ke permukaan {jarak:.3f} m")
    if jarak is None or jarak > 0.35:
        fail(f"Hotspot {hotspot_id} tidak menempel pada objek Sapundu")

    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)
