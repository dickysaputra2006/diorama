"""Ekspor blockout P0 Diorama Tiwah ke web/models/diorama_tiwah.glb.

Dijalankan headless dari root proyek:
    blender -b blender/diorama_tiwah.blend -P blender/scripts/export_glb.py

Hanya collection 01_ENV, 02_SARANA, 03_PERLENGKAPAN yang diekspor.
90_HOTSPOTS dan 99_REF tidak pernah masuk ke .glb.
"""

import sys
from pathlib import Path

import bpy

EXPORT_COLLECTIONS = ("01_ENV", "02_SARANA", "03_PERLENGKAPAN")
OUTPUT_RELATIVE = Path("web") / "models" / "diorama_tiwah.glb"
MAX_TRIANGLES = 20_000
MAX_BYTES = 2_000_000
COPYRIGHT = (
    "Model 3D, desain, dan kode © 2026 Kelompok 2, "
    "Institut Agama Hindu Negeri Tampung Penyang Palangka Raya / Teknologi Informasi"
)


def fail(message):
    print(f"GAGAL: {message}")
    raise RuntimeError(message)


def output_path():
    blend_file = Path(bpy.data.filepath)
    if not blend_file.is_file():
        fail("File .blend belum dibuka; jalankan skrip dengan -b <file>.blend")
    return blend_file.resolve().parent.parent / OUTPUT_RELATIVE


def collect_objects():
    objects = []
    for name in EXPORT_COLLECTIONS:
        collection = bpy.data.collections.get(name)
        if collection is None:
            fail(f"Collection '{name}' tidak ada di scene")
        objects.extend(collection.objects)
    if not objects:
        fail("Tidak ada objek di collection yang akan diekspor")

    not_identity = [
        f"{obj.name} (scale {tuple(round(v, 3) for v in obj.scale)})"
        for obj in objects
        if any(abs(v - 1.0) > 1e-4 for v in obj.scale)
    ]
    if not_identity:
        print("PERINGATAN: scale bukan 1,1,1 -> " + ", ".join(not_identity))
    return objects


def count_triangles(objects):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in objects:
        if obj.type != "MESH":
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        mesh.calc_loop_triangles()
        total += len(mesh.loop_triangles)
        evaluated.to_mesh_clear()
    return total


def export(objects, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]

    bpy.ops.export_scene.gltf(
        filepath=str(destination),
        check_existing=False,
        export_format="GLB",
        export_copyright=COPYRIGHT,
        use_selection=True,
        use_active_collection=False,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_extras=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_texcoords=True,
        export_normals=True,
        export_vertex_color="NAME",
        export_vertex_color_name="Arena",
        export_all_vertex_colors=False,
        export_tangents=False,
        export_attributes=False,
        export_unused_images=False,
        export_unused_textures=False,
    )


def main():
    destination = output_path()
    objects = collect_objects()
    triangles = count_triangles(objects)

    print(f"Objek diekspor ({len(objects)}): " + ", ".join(sorted(o.name for o in objects)))
    print(f"Total segitiga: {triangles}")

    export(objects, destination)

    if not destination.is_file():
        fail(f"File hasil ekspor tidak ada: {destination}")
    size = destination.stat().st_size
    if size == 0:
        fail(f"File hasil ekspor kosong: {destination}")

    print(f"File: {destination}")
    print(f"Ukuran: {size} byte ({size / (1024 * 1024):.2f} MB)")

    if triangles > MAX_TRIANGLES:
        fail(f"Segitiga {triangles} melebihi budget {MAX_TRIANGLES}")
    if size > MAX_BYTES:
        fail(f"Ukuran {size} byte melebihi budget {MAX_BYTES} byte")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Ekspor dibatalkan: {error}")
        sys.exit(1)
