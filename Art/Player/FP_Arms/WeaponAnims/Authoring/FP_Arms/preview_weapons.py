# Превью рук с оружием: вид из камеры игрока (FOV 90) и сбоку. Оружие — из Weapons/<W>/<W>_Assembly.blend,
# каждый кадр ставится на кость weapon (как крепление к кости в UE).
#   blender.exe -b FP_Arms.blend --python preview_weapons.py -- <out_dir> <arms_action> [кадры через запятую] [уровень]
# Без кадров — вся анимация в <out_dir>/<action>_{fp,side}/f_####.png, с кадрами — <out_dir>/<action>_<f>_{fp,side}.png.
# Виды: fp, side, close_l/close_r (неподвижные), hand_l/hand_r/under_l/under_r (крупно следят за кистью).
# Тетива и болт арбалета: для Fire/Reload берётся A_Crossbow_<Fire|Reload>_L<уровень>, иначе поза A_<W>_Level<уровень>.
import bpy, sys, os, math
from mathutils import Matrix, Vector

args = sys.argv[sys.argv.index("--") + 1:]
out, action = args[0], args[1]
frames = [int(x) for x in args[2].split(",")] if len(args) > 2 and args[2] else None
level = int(args[3]) if len(args) > 3 else 3
views = args[4].split(",") if len(args) > 4 else ["fp", "side"]
HERE = os.path.dirname(bpy.data.filepath)
scene = bpy.context.scene
arm = bpy.data.objects["Armature"]
act = bpy.data.actions[action]
arm.animation_data.action = act
weapon = action.split("_")[2]                       # A_FP_<W>_...

w_arm, K = None, 1.0
if weapon != "Fists":
    sys.path.insert(0, os.path.join(HERE, "..", "Weapons"))
    import weapon_parts
    K = weapon_parts.WEAPON_SCALE[weapon]                               # кулаки — без оружия
    path = os.path.join(HERE, "..", "Weapons", weapon, f"{weapon}_Assembly.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Armature", f"SK_{weapon}")]
        dst.actions = [n for n in src.actions if n.startswith(f"A_{weapon}_")]
    w_arm = next(o for o in dst.objects if o.type == "ARMATURE")
    for o in dst.objects:
        scene.collection.objects.link(o)
    kind = action.split("_")[-1]
    w_act = f"A_{weapon}_{kind}_L{level}" if kind in ("Fire", "Reload") else f"A_{weapon}_Level{level}"
    w_arm.animation_data_create()
    w_arm.animation_data.action = bpy.data.actions[w_act]

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_shadows, sh.show_cavity = False, False
sh.show_backface_culling = True                    # контур оружия — вывернутая оболочка
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.05, 0.05, 0.06)
scene.render.image_settings.file_format = "PNG"
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, -1.7))
scene.render.resolution_x, scene.render.resolution_y = 854, 480

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.01
VIEWS = {"fp": ((0, 0, 0), (0, -1, 0), 18), "side": ((1.6, -0.5, 0.25), (0, -0.55, -0.25), 30),
         "close_l": ((0.5, -0.75, 0.1), (-0.1, -0.5, -0.27), 50), "close_r": ((-0.6, -0.55, -0.05), (-0.2, -0.3, -0.37), 50)}

def place(f):
    scene.frame_set(f)
    if w_arm is None:
        return
    w_arm.matrix_world = arm.matrix_world @ arm.pose.bones["weapon"].matrix @ Matrix.Scale(K, 4)   # как в FBX
    bpy.context.view_layer.update()

HAND_VIEWS = {"hand_l": (Vector((0.22, 0.14, 0.17)), 30), "hand_r": (Vector((-0.22, 0.14, 0.17)), 30),   # крупно кисть,
              "under_l": (Vector((0.14, 0.07, -0.24)), 30), "under_r": (Vector((-0.14, 0.07, -0.24)), 30)}  # сверху и снизу

def shoot(view, filepath):
    if view in HAND_VIEWS:                          # камера следит за центром кисти на этом кадре
        off, lens = HAND_VIEWS[view]
        target = arm.matrix_world @ arm.pose.bones["hand_" + view[-1]].tail
        loc = target + off
    else:
        loc, target, lens = VIEWS[view]
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)

end = int(act.frame_range[1])
for f in (frames if frames is not None else range(end + 1)):
    place(f)
    for view in views:
        if frames is not None:
            shoot(view, os.path.join(out, f"{action}_{f:03d}_{view}.png"))
        else:
            shoot(view, os.path.join(out, f"{action}_{view}", f"f_{f:04d}.png"))
