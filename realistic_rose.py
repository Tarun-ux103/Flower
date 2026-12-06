import math
import random
from pathlib import Path

import bpy
from mathutils import Vector


def make_material(name, color, roughness=0.42, subsurface=0.0):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Subsurface Weight"].default_value = subsurface
    shader.inputs["Specular IOR Level"].default_value = 0.28

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 16.0
    noise.inputs["Detail"].default_value = 2.0
    noise.inputs["Roughness"].default_value = 0.72
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = tuple(channel * 0.72 for channel in color) + (1.0,)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = tuple(min(channel * 1.16, 1.0) for channel in color) + (1.0,)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.055
    bump.inputs["Distance"].default_value = 0.012
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return material


def make_petal_mesh(name, angle, z_base, length, width, tilt, material, curl=0.0):
    along_steps = 40
    across_steps = 24
    radial = Vector((math.cos(angle), math.sin(angle), 0.0))
    tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
    vertices = []

    for row in range(along_steps + 1):
        v = row / along_steps
        if v <= 0.78:
            section = v / 0.78
            profile = math.sin(section * math.pi * 0.5) ** 0.82
            centerline = length * 0.84 * section
        else:
            cap = (v - 0.78) / 0.22
            profile = max(math.cos(cap * math.pi * 0.5), 0.0) ** 0.82
            centerline = length * 0.84 + width * 0.24 * math.sin(cap * math.pi * 0.5)
        for column in range(across_steps + 1):
            u = column / across_steps * 2.0 - 1.0
            half_width = width * profile
            side = u * half_width
            edge_lift = abs(u) ** 1.8 * (0.025 + curl * 0.16) * math.sin(math.pi * (0.18 + 0.72 * v))
            bowl = -(1.0 - u * u) * 0.045 * math.sin(math.pi * v)
            sweep = 0.025 * math.sin(v * math.pi * 1.4 + angle * 3.0) * v
            distance = 0.02 + centerline + sweep
            z = z_base + tilt * v + edge_lift + bowl + 0.055 * math.sin(v * math.pi)
            point = radial * distance + tangent * side + Vector((0.0, 0.0, z))
            vertices.append(tuple(point))

    faces = []
    row_size = across_steps + 1
    for row in range(along_steps):
        for column in range(across_steps):
            lower_left = row * row_size + column
            faces.append((lower_left, lower_left + row_size, lower_left + row_size + 1, lower_left + 1))

    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    solidify = obj.modifiers.new("Soft petal thickness", "SOLIDIFY")
    solidify.thickness = 0.018
    subdivision = obj.modifiers.new("Petal surface", "SUBSURF")
    subdivision.levels = 1
    return obj


def make_curve(name, points, material, bevel=0.025, radii=None):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = bevel
    curve.bevel_resolution = 4
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for index, (bezier_point, coordinate) in enumerate(zip(spline.bezier_points, points)):
        bezier_point.co = coordinate
        bezier_point.handle_left_type = "AUTO"
        bezier_point.handle_right_type = "AUTO"
        if radii:
            bezier_point.radius = radii[index]
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


def make_leaf(name, origin, angle, length, material, vein_material):
    origin = Vector(origin)
    radial = Vector((math.cos(angle), math.sin(angle), 0.0))
    tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
    vertices = []
    along_steps = 22
    across_steps = 12

    def leaf_half_width(v):
        outline = math.sin(math.pi * v) ** 0.82
        serration = 0.04 * math.sin(v * math.pi * 18.0) * math.sin(math.pi * v) ** 1.2
        return length * 0.24 * max(0.0, outline + serration)

    def surface_point(v, u):
        half_width = leaf_half_width(v)
        side = u * half_width
        rise = 0.12 * math.sin(math.pi * v) + 0.10 * (1.0 - u * u) * math.sin(math.pi * v)
        return origin + radial * (length * v) + tangent * side + Vector((0.0, 0.0, rise + 0.012))

    for row in range(along_steps + 1):
        v = row / along_steps
        half_width = leaf_half_width(v)
        for column in range(across_steps + 1):
            u = column / across_steps * 2.0 - 1.0
            side = u * half_width
            rise = 0.12 * math.sin(math.pi * v) + 0.10 * (1.0 - u * u) * math.sin(math.pi * v)
            point = origin + radial * (length * v) + tangent * side + Vector((0.0, 0.0, rise))
            vertices.append(tuple(point))

    faces = []
    row_size = across_steps + 1
    for row in range(along_steps):
        for column in range(across_steps):
            lower_left = row * row_size + column
            faces.append((lower_left, lower_left + row_size, lower_left + row_size + 1, lower_left + 1))
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    leaf = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(leaf)
    for polygon in mesh.polygons:
        polygon.use_smooth = True
    thickness = leaf.modifiers.new("Leaf thickness", "SOLIDIFY")
    thickness.thickness = 0.025
    smooth = leaf.modifiers.new("Leaf surface", "SUBSURF")
    smooth.levels = 1

    midrib = [surface_point(t, 0.0) + Vector((0.0, 0.0, 0.006)) for t in (0.0, 0.3, 0.68, 0.96)]
    make_curve(name + " midrib", midrib, vein_material, bevel=0.005)
    for fraction in (0.28, 0.43, 0.58, 0.72, 0.84):
        center = surface_point(fraction, 0.0) + Vector((0.0, 0.0, 0.006))
        end_v = min(fraction + 0.08, 0.92)
        for sign in (-1.0, 1.0):
            end = surface_point(end_v, sign * 0.68) + Vector((0.0, 0.0, 0.006))
            middle = surface_point((fraction + end_v) * 0.5, sign * 0.34) + Vector((0.0, 0.0, 0.01))
            make_curve(name + " side vein", [center, middle, end], vein_material, bevel=0.0015)


def make_uv_sphere(name, location, scale, material, segments=24, rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    return obj


def point_camera(camera, target):
    direction = Vector(target) - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_scene():
    random.seed(18)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)

    rose_outer = make_material("Velvet rose | outer petals", (0.36, 0.008, 0.045), 0.46, 0.14)
    rose_inner = make_material("Velvet rose | inner petals", (0.53, 0.018, 0.075), 0.42, 0.16)
    rose_deep = make_material("Velvet rose | heart", (0.22, 0.003, 0.025), 0.48, 0.12)
    leaf_green = make_material("Leaf | deep living green", (0.035, 0.19, 0.055), 0.43, 0.04)
    vein_green = make_material("Leaf veins", (0.08, 0.24, 0.07), 0.54)
    stem_green = make_material("Stem", (0.055, 0.24, 0.065), 0.5)
    sepal_green = make_material("Sepals", (0.08, 0.29, 0.075), 0.44)
    backdrop = make_material("Backdrop", (0.045, 0.065, 0.052), 0.82)

    stem_points = [(0.0, 0.0, 0.0), (0.07, 0.015, 1.15), (-0.05, 0.025, 2.25), (0.04, 0.0, 3.42)]
    make_curve("Gracefully curved rose stem", stem_points, stem_green, bevel=0.055, radii=(0.8, 0.9, 0.76, 0.62))
    for height, side in ((0.38, -1.0), (0.92, 1.0), (1.58, -1.0), (2.18, 1.0), (2.72, -1.0)):
        stem_x = 0.07 * (height / 1.15) if height < 1.15 else -0.05 * ((height - 1.15) / 1.1)
        thorn_location = (stem_x, side * 0.025, height)
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.038, radius2=0.001, depth=0.16, location=thorn_location)
        thorn = bpy.context.object
        thorn.name = "Small stem prickle"
        thorn.rotation_euler = Vector((side * 0.55, -0.25, 0.8)).to_track_quat("Z", "Y").to_euler()
        thorn.data.materials.append(stem_green)
        for polygon in thorn.data.polygons:
            polygon.use_smooth = True

    for index, (height, angle, length) in enumerate(((0.75, 2.55, 0.92), (1.35, -0.5, 0.82), (2.05, 2.72, 0.88))):
        base = (0.02 * math.sin(height), 0.0, height)
        radial = Vector((math.cos(angle), math.sin(angle), 0.0))
        tangent = Vector((-math.sin(angle), math.cos(angle), 0.0))
        rachis_end = Vector(base) + radial * 0.42 + Vector((0.0, 0.0, 0.08))
        make_curve("Compound leaf rachis", [base, Vector(base) + radial * 0.2 + Vector((0.0, 0.0, 0.04)), rachis_end], stem_green, bevel=0.018)
        make_leaf("Terminal rose leaflet " + str(index + 1), rachis_end, angle, length * 0.54, leaf_green, vein_green)
        for pair_index, fraction in enumerate((0.36, 0.68)):
            leaflet_origin = Vector(base) + radial * (0.42 * fraction) + Vector((0.0, 0.0, 0.08 * fraction))
            leaflet_length = length * (0.27 if pair_index == 0 else 0.23)
            for side in (-1.0, 1.0):
                side_origin = leaflet_origin + tangent * (side * 0.025)
                leaflet_angle = angle + side * (0.85 + pair_index * 0.08)
                make_leaf("Lateral rose leaflet " + str(index + 1), side_origin, leaflet_angle, leaflet_length, leaf_green, vein_green)

    bloom_z = 3.42
    petal_index = 0
    layers = (
        (5, 0.29, 0.21, 0.01, 0.32, rose_deep, 0.2),
        (9, 0.49, 0.27, 0.09, 0.18, rose_deep, 0.26),
        (13, 0.68, 0.31, 0.2, -0.06, rose_inner, 0.3),
        (17, 0.86, 0.31, 0.31, -0.26, rose_outer, 0.34),
    )
    for layer_index, (count, length, width, base_radius, tilt, material, curl) in enumerate(layers):
        offset = layer_index * 0.72
        for petal in range(count):
            angle = 2.0 * math.pi * petal / count + offset + random.uniform(-0.16, 0.16)
            z_base = bloom_z + random.uniform(-0.035, 0.035) - layer_index * 0.045
            petal_obj = make_petal_mesh(
                "Rose petal {:02d}".format(petal_index + 1),
                angle,
                z_base,
                length * random.uniform(0.92, 1.08),
                width * random.uniform(0.92, 1.1),
                tilt + random.uniform(-0.055, 0.055),
                material,
                curl,
            )
            petal_obj.location.x = math.cos(angle) * base_radius
            petal_obj.location.y = math.sin(angle) * base_radius
            petal_index += 1

    make_uv_sphere("Small rose heart", (0.0, 0.0, bloom_z + 0.025), (0.042, 0.042, 0.055), rose_deep, 32, 16)

    for index in range(5):
        angle = 2.0 * math.pi * index / 5.0 + 0.25
        make_petal_mesh("Pointed green sepal", angle, bloom_z - 0.2, 0.54, 0.095, -0.1, sepal_green, 0.05)

    bpy.ops.mesh.primitive_plane_add(size=200, location=(0.0, 0.0, -0.04))
    ground = bpy.context.object
    ground.name = "Matte studio floor"
    ground.data.materials.append(backdrop)

    bpy.ops.object.camera_add(location=(4.8, -7.8, 6.8))
    camera = bpy.context.object
    camera.name = "Rose portrait camera"
    camera.data.lens = 62
    point_camera(camera, (0.0, 0.0, 2.4))
    bpy.context.scene.camera = camera

    light_specs = (
        ((-3.8, -4.5, 7.2), 850, 4.2, (1.0, 0.78, 0.66)),
        ((4.2, -1.0, 5.4), 620, 3.2, (1.0, 0.91, 0.78)),
        ((0.8, 4.0, 6.1), 1050, 3.4, (0.75, 0.84, 1.0)),
    )
    for index, (location, power, size, color) in enumerate(light_specs):
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.name = "Softbox " + str(index + 1)
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        light.data.color = color
        point_camera(light, (0.0, 0.0, 2.7))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 96
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = "//realistic_rose.png"
    scene.world.color = (0.055, 0.055, 0.055)
    scene.view_settings.view_transform = "AgX"
    scene.render.film_transparent = False
    scene.camera.data.dof.use_dof = True
    scene.camera.data.dof.focus_object = bpy.data.objects.get("Rose petal 20")
    scene.camera.data.dof.aperture_fstop = 8.0
    scene.camera.data.lens = 62

    bpy.ops.wm.save_as_mainfile(filepath="//realistic_rose.blend")
    bpy.ops.render.render(write_still=True)

    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        shader = material.node_tree.nodes.get("Principled BSDF")
        if not shader:
            continue
        base_color = material.diffuse_color[:]
        for link in list(material.node_tree.links):
            if link.to_node == shader and link.to_socket.name == "Base Color":
                material.node_tree.links.remove(link)
        shader.inputs["Base Color"].default_value = base_color

    export_objects = [
        obj for obj in bpy.context.scene.objects
        if obj.type not in {"CAMERA", "LIGHT"} and obj.name != "Matte studio floor"
    ]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = export_objects[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.export_scene.gltf(
        filepath=str(Path(__file__).resolve().with_name("realistic_rose.glb")),
        export_format="GLB",
        use_selection=True,
    )


if __name__ == "__main__":
    build_scene()