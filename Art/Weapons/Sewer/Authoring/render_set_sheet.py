# Кадры набора локации: blender -b Weapons/<Set>/<W>/<W>_<Set>.blend --python Weapons/render_set_sheet.py -- <out_dir>
# Level0, Level3 и середина/конец намотки каждого улучшения (Workbench FLAT, как render_assembly).
import bpy, sys, os
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
obj = next(o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("SK_"))
tag = obj.name[3:]
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling = "FLAT", "TEXTURE", True
sc.world = sc.world or bpy.data.worlds.new("W"); sc.world.color = (0.16, 0.17, 0.2)
sc.render.resolution_x, sc.render.resolution_y = 800, 500
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 35
def shoot(act, f, name, side=False, tgt=None, dist=2.3):
    arm.animation_data.action = bpy.data.actions[act]; sc.frame_set(f)
    t = Vector((0, -0.2, 0)) if tgt is None else tgt
    d = Vector((1, 0.05, 0.35)) if side else Vector((0.75, -0.45, 0.85))
    cam.location = t + d.normalized() * dist
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, f"{tag}_{name}.png"); bpy.ops.render.render(write_still=True)
shoot(f"A_{tag}_Level0", 0, "L0")
shoot(f"A_{tag}_Level3", 0, "L3")
shoot(f"A_{tag}_Level3", 0, "L3_side", side=True)
for n in (1, 2, 3):
    h = arm.data.bones[f"upg{n}"].head_local
    for f in (12, 60):
        shoot(f"A_{tag}_Upg{n}_Assemble", f, f"Upg{n}_f{f}", tgt=h, dist=1.2)
    shoot(f"A_{tag}_Upg{n}_Crash2", 100, f"Upg{n}_crash", tgt=h, dist=1.6)
