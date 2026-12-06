from pathlib import Path

import bpy
import shutil
from mathutils import Vector


PROJECT_ROOT = Path(__file__).resolve().parent
SOURCE_BLEND = PROJECT_ROOT / "Rose.blend"
PUBLIC_ROOT = PROJECT_ROOT / "public"
TEXTURE_DIRS = (
    PROJECT_ROOT / "rose-flower-realistic-high-poly" / "textures",
    Path.home() / "Downloads" / "rose-flower-realistic-high-poly" / "textures",
)


def point_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_area_light(name, center, offset, energy, size, color):
    bpy.ops.object.light_add(type="AREA", location=Vector(center) + Vector(offset))
    light = bpy.context.object
    light.name = name
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    light.data.color = color
    light.data.use_shadow = True
    point_camera(light, center)


def restore_missing_textures():
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        for slot in obj.material_slots:
            material = slot.material
            if not material or not material.use_nodes:
                continue
            for node in material.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image and not node.image.has_data:
                    filename = Path(node.image.filepath).name
                    for texture_dir in TEXTURE_DIRS:
                        texture_path = texture_dir / filename
                        if texture_path.is_file():
                            loaded_image = bpy.data.images.load(str(texture_path), check_existing=False)
                            loaded_image.pack()
                            node.image = loaded_image
                            break
                    else:
                        raise FileNotFoundError(
                            "Missing texture: {}. Put it in {} or {}.".format(
                                node.image.filepath,
                                TEXTURE_DIRS[0],
                                TEXTURE_DIRS[1],
                            )
                        )


def prepare_rose():
    if not SOURCE_BLEND.is_file():
        raise FileNotFoundError("Put Rose.blend next to this script before running it.")

    PUBLIC_ROOT.mkdir(exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE_BLEND))
    restore_missing_textures()
    scene = bpy.context.scene
    rose_objects = [obj for obj in scene.objects if obj.type == "MESH"]
    if not rose_objects:
        raise RuntimeError("Rose.blend does not contain any mesh objects.")

    world_bounds = [
        obj.matrix_world @ Vector(corner)
        for obj in rose_objects
        for corner in obj.bound_box
    ]
    minimum = Vector(tuple(min(point[axis] for point in world_bounds) for axis in range(3)))
    maximum = Vector(tuple(max(point[axis] for point in world_bounds) for axis in range(3)))
    center = (minimum + maximum) * 0.5
    size = maximum - minimum
    max_dimension = max(size)

    camera = scene.camera
    if camera is None:
        bpy.ops.object.camera_add()
        camera = bpy.context.object
        scene.camera = camera
    camera_direction = camera.location - center
    if camera_direction.length < 0.01:
        camera_direction = Vector((4.0, -6.0, 2.4))
    camera.location = center + camera_direction.normalized() * max_dimension * 2.9
    camera.data.type = "PERSP"
    camera.data.lens = 55
    camera.data.dof.use_dof = False
    camera.data.clip_start = max_dimension * 0.005
    camera.data.clip_end = max_dimension * 30
    point_camera(camera, center)

    floor_material = bpy.data.materials.new("Rose studio shadow floor")
    floor_material.use_nodes = True
    floor_shader = floor_material.node_tree.nodes.get("Principled BSDF")
    floor_shader.inputs["Base Color"].default_value = (0.42, 0.24, 0.25, 1.0)
    floor_shader.inputs["Roughness"].default_value = 0.9
    bpy.ops.mesh.primitive_plane_add(
        size=max_dimension * 40,
        location=(center.x, center.y, minimum.z - max_dimension * 0.012),
    )
    floor = bpy.context.object
    floor.name = "Studio shadow receiver"
    floor.data.materials.append(floor_material)

    add_area_light("Rose key softbox", center, (-3.0, -3.0, 4.0), 360, 3.2, (1.0, 0.76, 0.72))
    add_area_light("Rose fill softbox", center, (3.5, -1.5, 1.2), 190, 2.8, (0.78, 0.84, 1.0))
    add_area_light("Rose rim softbox", center, (0.5, 3.0, 3.2), 420, 2.4, (1.0, 0.88, 0.72))

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1000
    scene.render.resolution_y = 1250
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(PUBLIC_ROOT / "flower.png")
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.camera.data.lens = 55
    bpy.ops.render.render(write_still=True)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in rose_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = rose_objects[0]
    bpy.ops.export_scene.gltf(
        filepath=str(PUBLIC_ROOT / "rose.glb"),
        export_format="GLB",
        use_selection=True,
    )
    shutil.copy2(SOURCE_BLEND, PUBLIC_ROOT / "rose.blend")
    print("Prepared web assets from {}".format(SOURCE_BLEND.name))


if __name__ == "__main__":
    prepare_rose()