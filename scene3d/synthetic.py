"""Blender-only reproducible CPU benchmark. No project assets or dependencies."""
import json, math, resource, sys, time
from pathlib import Path

import bpy
from mathutils import Vector

clock = time.perf_counter
start = clock()
variant, first, last, output = sys.argv[sys.argv.index("--") + 1:]
count, movers, cols = {"small": (200, 30, 20), "medium": (84000, 1400, 350),
                       "heavy": (84000, 14700, 350)}[variant]
out = Path(output)
out.mkdir(parents=True, exist_ok=True)
if bpy.app.version != (4, 3, 2):
    raise RuntimeError("Expected Blender 4.3.2")
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 4
scene.cycles.max_bounces = 2
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = False
scene.render.threads_mode = 'FIXED'
scene.render.threads = 4
scene.render.use_persistent_data = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.world = bpy.data.worlds.new("Ambient")
scene.world.color = (.28, .32, .42)
link = scene.collection.objects.link
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
link(cam)
scene.camera = cam
cam.data.type = 'ORTHO'
cam.data.ortho_scale = cols * 1.11
cam.location = (cols*.22, -cols, cols*.81)
cam.rotation_euler = (-cam.location).to_track_quat('-Z','Y').to_euler()
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
link(sun)
sun.data.energy = 3.5
sun.rotation_euler = (.55, -.35, .22)
bpy.ops.mesh.primitive_cube_add(size=.9)
cube = bpy.context.object
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=.46, depth=.95)
cylinder = bpy.context.object
meshes = []
for i, color in enumerate(((.85,.21,.06,1),(.04,.42,.74,1),(.08,.62,.48,1),(.99,.68,.13,1))):
    mesh = (cylinder if i == 3 else cube).data.copy()
    mat = bpy.data.materials.new("Paint")
    mat.diffuse_color = color
    mesh.materials.append(mat)
    meshes.append(mesh)
for ob in (cube, cylinder):
    bpy.data.objects.remove(ob, do_unlink=True)
moving = []
for i in range(count):
    x, y = i % cols, i // cols
    obj = bpy.data.objects.new(f"Piece{i}", meshes[(x // 3 + y // 2) % 4])
    obj.location = (x - (cols-1)/2, y - (count//cols-1)/2, .23*math.sin(x*.4+y*.3))
    link(obj)
    if i * movers // count != (i+1) * movers // count:
        moving.append(obj)
bpy.context.view_layer.update()
setup = clock() - start
times = []
for width in ([320] if variant == 'small' else [640,1920]):
    scene.render.resolution_x = width
    scene.render.resolution_y = width * 9 // 16
    for frame in range(int(first), int(last)+1):
        t = clock()
        for i, obj in enumerate(moving):
            obj.location.z = .7 + .7*math.sin(frame*.47+i*.2)
            obj.rotation_euler.z = frame*.09
        scene.cycles.seed = frame
        scene.render.filepath = str(out / f"{width}-{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        row = dict(width=width, frame=frame, seconds=round(clock()-t,3))
        times.append(row)
        print("TIMING", row, flush=True)
peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
report = dict(variant=variant, objects=count, moving=len(moving), setup=round(setup,3),
              peak_mib=round(peak/(1048576 if sys.platform=='darwin' else 1024)),
              threads=4, samples=4, blender=bpy.app.version_string, times=times)
(out/'metrics.json').write_text(json.dumps(report,indent=2))
print("RESULT",json.dumps(report),flush=True)
