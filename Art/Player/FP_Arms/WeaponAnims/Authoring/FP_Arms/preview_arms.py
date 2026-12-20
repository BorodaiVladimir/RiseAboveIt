# Превью рук: вид из камеры игрока (FOV 90 как в UE) и сбоку.
#   blender.exe -b FP_Arms.blend --python preview_arms.py -- stills <out_dir> [action]
#   blender.exe -b FP_Arms.blend --python preview_arms.py -- anim <out_dir> <action>
# Для масштаба впереди стоит клещ (из ../Tick/Tick.blend), земля на 1.7 м ниже глаз.
import bpy, sys, os, math
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
mode, out = args[0], args[1]
action = args[2] if len(args) > 2 else None
HERE = os.path.dirname(bpy.data.filepath)
scene = bpy.context.scene
arm = bpy.data.objects["Armature"]
if action:
    act = bpy.data.actions[action]
    arm.animation_data.action = act
    scene.frame_start, scene.frame_end = 0, int(act.frame_range[1])
scene.frame_set(0)

with bpy.data.libraries.load(os.path.join(HERE, "..", "Tick", "Tick.blend")) as (src, dst):
    dst.objects = [n for n in src.objects if n in ("Armature", "SK_Tick")]
for o in dst.objects:
    scene.collection.objects.link(o)
    if o.type == "ARMATURE":
        o.location = (0.5, -3.4, -1.7)
        o.rotation_euler = (0, 0, math.radians(-15))
        if "A_Tick_Idle" in bpy.data.actions:
            o.animation_data.action = bpy.data.actions["A_Tick_Idle"]

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_shadows, sh.show_cavity = True, True
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.05, 0.05, 0.06)
scene.render.image_settings.file_format = "PNG"
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -1.7))

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.01

def shoot(name, loc, target, lens, animation):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    if animation:
        scene.render.filepath = os.path.join(out, name, "f_####")
        bpy.ops.render.render(animation=True)
    else:
        scene.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)

scene.render.resolution_x, scene.render.resolution_y = (1280, 720) if mode == "stills" else (854, 480)
anim = mode == "anim"
shoot("fp", (0, 0, 0), (0, -1, 0), 18, anim)                        # 18 мм ≈ 90° по горизонтали
shoot("side", (1.3, -0.35, 0.15), (0, -0.4, -0.25), 35, anim)
if mode == "stills":
    shoot("top", (0.0, -0.35, 1.2), (0, -0.36, -0.25), 35, False)
