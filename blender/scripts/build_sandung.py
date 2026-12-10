"""Bangun detail mesh Sandung (T3.1) di blender/diorama_tiwah.blend.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend --python blender/scripts/build_sandung.py

Mesh SND_Sandung lama dihapus, diganti Empty "SND_Sandung" di (0, 12, 0)
beserta anak mesh (SND_Alas, SND_Tiang, SND_Lantai, SND_Badan, SND_Panel,
SND_Pintu, SND_Atap, SND_Gable_Matahari, SND_Gable_Bulan, SND_Burung). Semua
koordinat anak bersatuan meter dan relatif terhadap Empty induknya.

Cakram matahari di sisi -Y dan bulan sabit di sisi +Y adalah ASUMSI tata letak
untuk kebutuhan modeling, bukan klaim budaya (lihat D-012 dan D-028).
Material hanya Principled BSDF dengan Base Color, tanpa tekstur dan tanpa UV.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

COLLECTION_NAME = "02_SARANA"
ROOT_NAME = "SND_Sandung"
ROOT_LOCATION = (0.0, 12.0, 0.0)
CHILD_NAMES = (
    "SND_Alas",
    "SND_Tiang",
    "SND_Lantai",
    "SND_Badan",
    "SND_Panel",
    "SND_Pintu",
    "SND_Atap",
    "SND_Gable_Matahari",
    "SND_Gable_Bulan",
    "SND_Burung",
)
EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
MAX_SANDUNG_TRIANGLES = 3500
ROUGHNESS = 0.8
SPECULAR_LEVEL = 0.2
MAX_RADII = 17.5
MIN_NEAREST = 6.0
CLEARANCE_SKIP_PREFIX = "ENV_"
CENTER_OBJECT = "SKR_Sangkai_Raya"

PALETTE = {
    "putih": "#EDE6D6",
    "merah": "#B0302A",
    "kuning": "#E0B43A",
    "biru": "#2F5D8A",
    "hijau": "#3D7A45",
    "atap": "#2A2420",
    "kayu": "#6B4A2E",
    "semen": "#9A968E",
}

BOX_FACES = (
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (1, 2, 6, 5),
    (2, 3, 7, 6),
    (3, 0, 4, 7),
)


def fail(message):
    print(f"GAGAL: {message}")
    raise RuntimeError(message)


def srgb_to_linear(channel):
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def hex_to_linear(value):
    raw = value.lstrip("#")
    channels = [int(raw[index : index + 2], 16) / 255 for index in (0, 2, 4)]
    return tuple(srgb_to_linear(channel) for channel in channels)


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
    atur_permukaan(bsdf)
    mat.diffuse_color = color
    return mat


def atur_permukaan(bsdf):
    """Roughness 0,8 dan Specular IOR Level 0,2 supaya permukaan tidak memantulkan kilau putih."""
    bsdf.inputs["Roughness"].default_value = ROUGHNESS
    bsdf.inputs["Specular IOR Level"].default_value = SPECULAR_LEVEL


def box(center, size, tilt_degrees=0.0, axis="X", pivot=None):
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    verts = [
        (cx - hx, cy - hy, cz - hz),
        (cx + hx, cy - hy, cz - hz),
        (cx + hx, cy + hy, cz - hz),
        (cx - hx, cy + hy, cz - hz),
        (cx - hx, cy - hy, cz + hz),
        (cx + hx, cy - hy, cz + hz),
        (cx + hx, cy + hy, cz + hz),
        (cx - hx, cy + hy, cz + hz),
    ]
    if tilt_degrees:
        rotation = Matrix.Rotation(math.radians(tilt_degrees), 4, axis)
        origin = Vector(pivot) if pivot is not None else Vector(center)
        verts = [tuple(rotation @ (Vector(vertex) - origin) + origin) for vertex in verts]
    return verts, BOX_FACES


def cylinder(center_xy, z0, z1, radius, segments=8):
    cx, cy = center_xy
    verts = []
    for z in (z0, z1):
        for index in range(segments):
            angle = 2 * math.pi * index / segments
            verts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle), z))
    faces = []
    for index in range(segments):
        following = (index + 1) % segments
        faces.append((index, following, segments + following, segments + index))
    faces.append(tuple(range(segments - 1, -1, -1)))
    faces.append(tuple(range(segments, 2 * segments)))
    return verts, faces


def plane_quad(axis, sign, plane, u0, u1, v0, v1):
    if axis == "Y":
        verts = [(u0, plane, v0), (u1, plane, v0), (u1, plane, v1), (u0, plane, v1)]
        reverse = sign > 0
    else:
        verts = [(plane, u0, v0), (plane, u1, v0), (plane, u1, v1), (plane, u0, v1)]
        reverse = sign < 0
    if reverse:
        verts.reverse()
    return verts, (tuple(range(len(verts))),)


def face_polygon(axis, sign, plane, points):
    """Poligon bersisi bebas pada bidang datar; urutan titik dinormalkan agar normalnya keluar."""
    ordered = list(points)
    area = 0.0
    for index, point in enumerate(ordered):
        following = ordered[(index + 1) % len(ordered)]
        area += point[0] * following[1] - following[0] * point[1]
    if area < 0:
        ordered.reverse()
    if axis == "Y":
        verts = [(u, plane, v) for u, v in ordered]
        reverse = sign > 0
    else:
        verts = [(plane, u, v) for u, v in ordered]
        reverse = sign < 0
    if reverse:
        verts.reverse()
    return verts, (tuple(range(len(verts))),)


def disc_xz(center, radius, y, segments=16, facing=-1):
    cx, cz = center
    verts = [
        (
            cx + radius * math.cos(2 * math.pi * index / segments),
            y,
            cz + radius * math.sin(2 * math.pi * index / segments),
        )
        for index in range(segments)
    ]
    if facing > 0:
        verts.reverse()
    return verts, (tuple(range(segments)),)


def rays_xz(center, inner, outer, y, count=8, facing=-1):
    cx, cz = center
    half_width = math.radians(11)
    verts = []
    faces = []
    for index in range(count):
        angle = 2 * math.pi * index / count
        low = (cx + inner * math.cos(angle - half_width), y, cz + inner * math.sin(angle - half_width))
        high = (cx + inner * math.cos(angle + half_width), y, cz + inner * math.sin(angle + half_width))
        tip = (cx + outer * math.cos(angle), y, cz + outer * math.sin(angle))
        start = len(verts)
        verts.extend([high, low, tip] if facing < 0 else [low, high, tip])
        faces.append((start, start + 1, start + 2))
    return verts, faces


def crescent_xz(center, y, outer_radius, thickness, start_deg, end_deg, segments=8, facing=-1):
    cx, cz = center
    inner_radius = outer_radius - thickness
    angles = [
        math.radians(start_deg + (end_deg - start_deg) * index / segments) for index in range(segments + 1)
    ]
    verts = [(cx + outer_radius * math.cos(angle), y, cz + outer_radius * math.sin(angle)) for angle in angles]
    verts += [(cx + inner_radius * math.cos(angle), y, cz + inner_radius * math.sin(angle)) for angle in angles]
    stride = segments + 1
    faces = []
    for index in range(segments):
        quad = (index, index + 1, stride + index + 1, stride + index)
        faces.append(quad[::-1] if facing > 0 else quad)
    return verts, faces


def star_xz(center, y, outer_radius, inner_radius, points=5, facing=-1):
    cx, cz = center
    verts = []
    for index in range(points * 2):
        radius = outer_radius if index % 2 == 0 else inner_radius
        angle = math.pi / 2 + math.pi * index / points
        verts.append((cx + radius * math.cos(angle), y, cz + radius * math.sin(angle)))
    if facing > 0:
        verts.reverse()
    return verts, (tuple(range(len(verts))),)


def horn(anchor, direction_sign):
    """Tanduk melengkung di ujung bubungan/lisplang: 4 segmen, total 0,5 m, mengecil ke ujung."""
    step_length = HORN_LENGTH / HORN_SEGMENTS
    point = Vector(anchor)
    parts = []
    for index in range(HORN_SEGMENTS):
        fraction = (index + 0.5) / HORN_SEGMENTS
        angle = HORN_START_DEG + (HORN_END_DEG - HORN_START_DEG) * fraction
        radians = math.radians(angle)
        step = Vector((0.0, direction_sign * step_length * math.cos(radians), step_length * math.sin(radians)))
        center = point + step / 2
        width = HORN_WIDTH[0] + (HORN_WIDTH[1] - HORN_WIDTH[0]) * fraction
        thickness = HORN_THICKNESS[0] + (HORN_THICKNESS[1] - HORN_THICKNESS[0]) * fraction
        verts, faces = box(
            (center.x, center.y, center.z),
            (width, step_length * 1.15, thickness),
            tilt_degrees=angle if direction_sign > 0 else 180 - angle,
            axis="X",
            pivot=(center.x, center.y, center.z),
        )
        parts.append((verts, faces, "atap"))
        point += step
    return parts


ALAS = (3.0, 3.4, 0.2)
TIANG_Z0 = 0.2
TIANG_Z1 = 1.8
TIANG_RADIUS = 0.11
TIANG_POSITIONS = ((-0.8, -0.6), (0.8, -0.6), (0.8, 0.6), (-0.8, 0.6))
TIANG_BEAM_Z = 0.8
TIANG_BEAM_SIZE = (0.10, 0.10)
LANTAI = (2.0, 1.6, 0.12)
LANTAI_Z0 = 1.6
BADAN = (1.6, 1.2, 1.2)
BADAN_Z0 = 1.72
PANEL_V0 = 1.82
PANEL_V1 = 2.82
PANEL_OFFSET = 0.010
PANEL_LAYERS = (0.0, 0.0012, 0.0024, 0.0036)
PANEL_BAR = 0.08
TUMPAL_COUNT = 8
TUMPAL_HEIGHT = 0.10
PINTU_SIZE = (0.5, 0.6)
PINTU_PROTRUDE = 0.02
PINTU_FRAME = 0.05
BURUNG_SCALE = 1.6
ATAP_BAWAH_EAVE_X = 1.2
ATAP_BAWAH_EAVE_Z = BADAN_Z0 + BADAN[2]
ATAP_BAWAH_RIDGE_Z = 3.55
ATAP_BAWAH_HALF_Y = 1.0
SLAB_THICKNESS = 0.06


def atap_bawah_z(x):
    """Tinggi permukaan atas atap susun bawah pada jarak |x| dari bubungan."""
    ratio = min(abs(x), ATAP_BAWAH_EAVE_X) / ATAP_BAWAH_EAVE_X
    return ATAP_BAWAH_RIDGE_Z - (ATAP_BAWAH_RIDGE_Z - ATAP_BAWAH_EAVE_Z) * ratio


ATAP_ATAS_EAVE_X = 0.45
ATAP_ATAS_OVERLAP = 0.10
ATAP_ATAS_EAVE_Z = atap_bawah_z(ATAP_ATAS_EAVE_X) - ATAP_ATAS_OVERLAP + SLAB_THICKNESS
ATAP_ATAS_APEX_Z = 3.90
ATAP_ATAS_HALF_Y = 0.65
HORN_SEGMENTS = 4
HORN_LENGTH = 0.5
HORN_START_DEG = 12
HORN_END_DEG = 60
HORN_WIDTH = (0.07, 0.018)
HORN_THICKNESS = (0.06, 0.018)
BURUNG_BASE_Z = 3.86
GABLE_DECOR_Z = (ATAP_BAWAH_EAVE_Z + ATAP_BAWAH_RIDGE_Z) / 2

MATERIALS = {}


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


def build_alas():
    return [(*box((0.0, 0.0, ALAS[2] / 2), ALAS), "semen")]


def build_tiang():
    parts = []
    for x, y in TIANG_POSITIONS:
        verts, faces = cylinder((x, y), TIANG_Z0, TIANG_Z1, TIANG_RADIUS)
        parts.append((verts, faces, "kayu"))
    post_x = max(abs(x) for x, _y in TIANG_POSITIONS)
    post_y = max(abs(y) for _x, y in TIANG_POSITIONS)
    for sign_x in (-1, 1):
        verts, faces = box(
            (sign_x * post_x, 0.0, TIANG_BEAM_Z),
            (TIANG_BEAM_SIZE[0], 2 * (post_y + TIANG_RADIUS), TIANG_BEAM_SIZE[1]),
        )
        parts.append((verts, faces, "kayu"))
    return parts


def build_lantai():
    return [(*box((0.0, 0.0, LANTAI_Z0 + LANTAI[2] / 2), LANTAI), "kayu")]


def build_badan():
    return [(*box((0.0, 0.0, BADAN_Z0 + BADAN[2] / 2), BADAN), "putih")]


def panel_face(axis, sign, base, u_half, with_door=False):
    parts = []
    inner = u_half - PANEL_BAR
    v0 = PANEL_V0 + PANEL_BAR
    v1 = PANEL_V1 - PANEL_BAR
    middle = (PANEL_V0 + PANEL_V1) / 2

    def add_quad(u0, u1, w0, w1, layer_index, palette_key):
        plane = sign * (base + PANEL_OFFSET + PANEL_LAYERS[layer_index])
        verts, faces = plane_quad(axis, sign, plane, u0, u1, w0, w1)
        parts.append((verts, faces, palette_key))

    def add_shape(points, layer_index, palette_key):
        plane = sign * (base + PANEL_OFFSET + PANEL_LAYERS[layer_index])
        verts, faces = face_polygon(axis, sign, plane, points)
        parts.append((verts, faces, palette_key))

    add_quad(-u_half, u_half, v1, PANEL_V1, 0, "merah")
    add_quad(-u_half, u_half, PANEL_V0, v0, 0, "merah")
    add_quad(-u_half, -inner, v0, v1, 0, "merah")
    add_quad(inner, u_half, v0, v1, 0, "merah")
    add_quad(-inner, inner, v0, v1, 1, "putih")

    tumpal_width = 2 * inner / TUMPAL_COUNT
    for index in range(TUMPAL_COUNT):
        left = -inner + index * tumpal_width
        right = left + tumpal_width
        apex = left + tumpal_width / 2
        palette_key = "hijau" if index % 2 == 0 else "biru"
        add_shape([(left, v1), (right, v1), (apex, v1 - TUMPAL_HEIGHT)], 2, palette_key)
        add_shape([(left, v0), (right, v0), (apex, v0 + TUMPAL_HEIGHT)], 2, palette_key)

    def rhombus(center_u, half_u, half_v):
        add_shape(
            [
                (center_u, middle + half_v),
                (center_u + half_u, middle),
                (center_u, middle - half_v),
                (center_u - half_u, middle),
            ],
            2,
            "merah",
        )
        add_shape(
            [
                (center_u, middle + half_v * 0.68),
                (center_u + half_u * 0.68, middle),
                (center_u, middle - half_v * 0.68),
                (center_u - half_u * 0.68, middle),
            ],
            3,
            "kuning",
        )

    if with_door:
        rhombus(-0.44, 0.12, 0.15)
        rhombus(0.44, 0.12, 0.15)
    else:
        rhombus(0.0, 0.22, 0.16)
    return parts


def build_panel():
    parts = []
    for sign in (-1, 1):
        parts.extend(panel_face("Y", sign, BADAN[1] / 2, BADAN[0] / 2 - 0.1, with_door=sign < 0))
        parts.extend(panel_face("X", sign, BADAN[0] / 2, BADAN[1] / 2 - 0.1))
    return parts


def build_pintu():
    base = BADAN[1] / 2
    middle = BADAN_Z0 + BADAN[2] / 2
    parts = [
        (
            *box((0.0, -base - PINTU_PROTRUDE / 2, middle), (PINTU_SIZE[0], PINTU_PROTRUDE, PINTU_SIZE[1])),
            "kayu",
        )
    ]
    half_u = PINTU_SIZE[0] / 2
    v0 = middle - PINTU_SIZE[1] / 2
    v1 = middle + PINTU_SIZE[1] / 2
    frame_plane = -base - PINTU_PROTRUDE - 0.001
    for u0, u1, w0, w1 in (
        (-half_u, half_u, v1 - PINTU_FRAME, v1),
        (-half_u, half_u, v0, v0 + PINTU_FRAME),
        (-half_u, -half_u + PINTU_FRAME, v0, v1),
        (half_u - PINTU_FRAME, half_u, v0, v1),
    ):
        verts, faces = plane_quad("Y", -1, frame_plane, u0, u1, w0, w1)
        parts.append((verts, faces, "merah"))
    return parts


def slope_slab(x_eave, x_ridge, z_eave, z_ridge, half_y):
    middle_x = (x_eave + x_ridge) / 2
    middle_z = (z_eave + z_ridge) / 2 - SLAB_THICKNESS / 2
    length = math.hypot(x_ridge - x_eave, z_ridge - z_eave)
    angle = math.degrees(math.atan2(z_ridge - z_eave, x_ridge - x_eave))
    return box(
        (middle_x, 0.0, middle_z),
        (length, 2 * half_y, SLAB_THICKNESS),
        tilt_degrees=-angle,
        axis="Y",
        pivot=(middle_x, 0.0, middle_z),
    )


def build_atap():
    parts = []
    for x_eave in (-ATAP_BAWAH_EAVE_X, ATAP_BAWAH_EAVE_X):
        verts, faces = slope_slab(x_eave, 0.0, ATAP_BAWAH_EAVE_Z, ATAP_BAWAH_RIDGE_Z, ATAP_BAWAH_HALF_Y)
        parts.append((verts, faces, "atap"))
    for x_eave in (-ATAP_ATAS_EAVE_X, ATAP_ATAS_EAVE_X):
        verts, faces = slope_slab(x_eave, 0.0, ATAP_ATAS_EAVE_Z, ATAP_ATAS_APEX_Z, ATAP_ATAS_HALF_Y)
        parts.append((verts, faces, "atap"))

    parts.append((*box((0.0, 0.0, ATAP_ATAS_APEX_Z), (0.08, 2 * ATAP_ATAS_HALF_Y, SLAB_THICKNESS)), "atap"))

    for sign in (-1, 1):
        lower = [
            (-ATAP_BAWAH_EAVE_X, sign * ATAP_BAWAH_HALF_Y, ATAP_BAWAH_EAVE_Z),
            (ATAP_BAWAH_EAVE_X, sign * ATAP_BAWAH_HALF_Y, ATAP_BAWAH_EAVE_Z),
            (0.0, sign * ATAP_BAWAH_HALF_Y, ATAP_BAWAH_RIDGE_Z),
        ]
        upper = [
            (-ATAP_ATAS_EAVE_X, sign * ATAP_ATAS_HALF_Y, ATAP_ATAS_EAVE_Z),
            (ATAP_ATAS_EAVE_X, sign * ATAP_ATAS_HALF_Y, ATAP_ATAS_EAVE_Z),
            (0.0, sign * ATAP_ATAS_HALF_Y, ATAP_ATAS_APEX_Z),
        ]
        if sign > 0:
            lower.reverse()
            upper.reverse()
        parts.append((lower, ((0, 1, 2),), "putih"))
        parts.append((upper, ((0, 1, 2),), "atap"))

    for sign in (-1, 1):
        parts.extend(horn((0.0, sign * ATAP_ATAS_HALF_Y, ATAP_ATAS_APEX_Z), sign))

    for sign_x in (-1, 1):
        for sign_y in (-1, 1):
            parts.extend(
                horn((sign_x * ATAP_BAWAH_EAVE_X, sign_y * ATAP_BAWAH_HALF_Y, ATAP_BAWAH_EAVE_Z), sign_y)
            )
    return parts


def build_matahari():
    plane = -ATAP_BAWAH_HALF_Y - 0.01
    parts = [(*disc_xz((0.0, GABLE_DECOR_Z), 0.175, plane, segments=16), "kuning")]
    parts.append((*rays_xz((0.0, GABLE_DECOR_Z), 0.19, 0.245, plane - 0.002, count=8), "merah"))
    return parts


def build_bulan():
    plane = ATAP_BAWAH_HALF_Y + 0.01
    parts = [(*crescent_xz((0.0, GABLE_DECOR_Z), plane, 0.18, 0.045, 40, 320, segments=8, facing=1), "kuning")]
    for star_x, star_z, radius in ((0.10, 2.99, 0.045), (0.13, 3.20, 0.04), (0.04, 3.43, 0.035)):
        verts, faces = star_xz((star_x, star_z), plane + 0.002, radius, radius * 0.42, facing=1)
        parts.append((verts, faces, "kuning"))
    return parts


def build_burung():
    base = BURUNG_BASE_Z
    scale = BURUNG_SCALE
    parts = [
        (*box((0.0, 0.0, base + 0.085 * scale), (0.09 * scale, 0.18 * scale, 0.09 * scale)), "kuning"),
        (*box((0.0, 0.105 * scale, base + 0.175 * scale), (0.065 * scale, 0.07 * scale, 0.07 * scale)), "kuning"),
        (*box((0.0, 0.155 * scale, base + 0.165 * scale), (0.022 * scale, 0.055 * scale, 0.022 * scale)), "merah"),
        (
            *box(
                (0.0, -0.14 * scale, base + 0.06 * scale),
                (0.045 * scale, 0.10 * scale, 0.018 * scale),
                tilt_degrees=-25,
                axis="X",
            ),
            "merah",
        ),
    ]
    for sign in (-1, 1):
        verts, faces = box(
            (sign * 0.095 * scale, 0.0, base + 0.12 * scale),
            (0.13 * scale, 0.08 * scale, 0.018 * scale),
            tilt_degrees=sign * 18,
            axis="Y",
        )
        parts.append((verts, faces, "kuning"))
    return parts


# Posisi hotspot di web/content/hotspots.json (koordinat glTF) yang diperiksa
# jaraknya ke permukaan mesh Sandung; ubah di kedua tempat bila posisi berubah.
HOTSPOT_CANDIDATES = (("sandung", (0.0, 2.2, -11.32)), ("sandung-atap", (0.0, 3.3, -10.9)))
CLOSED_SOLIDS = ("SND_Alas", "SND_Tiang", "SND_Lantai", "SND_Badan", "SND_Pintu")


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


def triangle_count(objects):
    total = 0
    for obj in objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        total += len(obj.data.loop_triangles)
    return total


def footprint(objects):
    rows = []
    for obj in objects:
        if obj.type != "MESH" or not obj.data.vertices:
            continue
        world = obj.matrix_world
        distances = []
        for vertex in obj.data.vertices:
            point = world @ vertex.co
            distances.append(math.hypot(point.x, point.y))
        rows.append((obj.name, max(distances), min(distances)))
    return rows


def nearest_surface(point_world, objects):
    best = None
    for obj in objects:
        if obj.type != "MESH":
            continue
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
        if obj.type != "MESH" or not obj.name.startswith(CLOSED_SOLIDS):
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
        MATERIALS[key] = material(f"MAT_SND_{key.capitalize()}", key)

    diatur = 0
    for mat in bpy.data.materials:
        if mat.node_tree is None:
            continue
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        atur_permukaan(bsdf)
        diatur += 1
    print(f"Material diatur (roughness {ROUGHNESS}, specular {SPECULAR_LEVEL}): {diatur}")

    root = bpy.data.objects.new(ROOT_NAME, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.2
    root.location = ROOT_LOCATION
    collection.objects.link(root)

    builders = (
        ("SND_Alas", build_alas),
        ("SND_Tiang", build_tiang),
        ("SND_Lantai", build_lantai),
        ("SND_Badan", build_badan),
        ("SND_Panel", build_panel),
        ("SND_Pintu", build_pintu),
        ("SND_Atap", build_atap),
        ("SND_Gable_Matahari", build_matahari),
        ("SND_Gable_Bulan", build_bulan),
        ("SND_Burung", build_burung),
    )
    if tuple(name for name, _builder in builders) != CHILD_NAMES:
        fail("Daftar nama anak tidak cocok dengan CHILD_NAMES")

    created = []
    for name, builder in builders:
        obj = new_object(name, builder(), collection, root)
        created.append(obj)
        print(f"  {name}: {len(obj.data.vertices)} verteks, {len(obj.data.polygons)} face")

    bpy.context.view_layer.update()

    sandung_triangles = triangle_count(created)
    print(f"Sandung: {sandung_triangles} segitiga (batas {MAX_SANDUNG_TRIANGLES})")
    if sandung_triangles > MAX_SANDUNG_TRIANGLES:
        fail(f"Segitiga Sandung {sandung_triangles} melebihi batas {MAX_SANDUNG_TRIANGLES}")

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
        if name == CENTER_OBJECT:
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
    for hotspot_id, point in HOTSPOT_CANDIDATES:
        world = Vector((point[0], -point[2], point[1]))
        distance = nearest_surface(world, created)
        sunken = inside_solid(world, created)
        readable = tuple(round(value, 2) for value in world)
        print(f"  {hotspot_id}: {point} -> {readable} | jarak ke permukaan {distance:.3f} m | di dalam solid: {sunken}")
        if sunken or distance is None or distance > 0.35:
            fail(f"Hotspot {hotspot_id} tidak menempel pada objek")

    bpy.ops.wm.save_mainfile()
    print(f"Disimpan: {blend_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Build dibatalkan: {error}")
        sys.exit(1)
