# Проверка мешей по уровням: скелет SK_<W>_LN совпадает с SK_<W> (имена, родители, поза покоя), и лист кадров.
#   blender -b --factory-startup --python Weapons/verify_level_meshes.py
import bpy, os, sys, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SETS = [("Spear", "SK_Spear"), ("Crossbow", "SK_Crossbow"), ("Sewer/Spear", "SK_Spear_Sewer"), ("Sewer/Crossbow", "SK_Crossbow_Sewer")]
fails = []

def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    mesh = next(o for o in new if o.type == "MESH")
    return arm, mesh, new

def skel(arm):
    return {b.name: (b.parent.name if b.parent else None, [round(x, 5) for r in b.matrix_local for x in r]) for b in arm.data.bones}

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
row = 0
for folder, name in SETS:
    ref_arm, ref_mesh, ref_new = load(os.path.join(HERE, folder, name + ".fbx"))
    ref = skel(ref_arm)
    for o in ref_new:
        bpy.data.objects.remove(o)
    for L in range(4):
        arm, mesh, new = load(os.path.join(HERE, folder, f"{name}_L{L}.fbx"))
        ok = skel(arm) == ref
        if not ok:
            fails.append(f"{name}_L{L}")
        print(f"VERIFY {name}_L{L}: skeleton {'same' if ok else 'DIFFERENT'}, verts {len(mesh.data.vertices)}")
        for o in new:
            if o.parent is None:
                o.location = Vector((L * 0.75, -row * 1.5, 0))
    row += 1

# лист: вид сверху-сбоку, workbench
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "SINGLE"
scene.display.shading.single_color = (0.85, 0.8, 0.7)
scene.display.shading.show_cavity = True
scene.display.shading.show_object_outline = True
scene.display.shading.light = "STUDIO"
scene.render.resolution_x, scene.render.resolution_y = 1000, 1400
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.type, cam.data.ortho_scale = "ORTHO", 6.4
cam.location = (1.1, -2.25, 6.0)
cam.rotation_euler = (0, 0, 0)
scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.32, 0.34, 0.33)
scene.render.filepath = os.path.join(HERE, "level_meshes_sheet.png")
bpy.ops.render.render(write_still=True)
print("VERIFY " + ("PASS" if not fails else "FAIL " + ", ".join(fails)))
