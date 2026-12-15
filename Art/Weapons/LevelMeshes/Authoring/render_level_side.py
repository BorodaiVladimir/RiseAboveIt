# Вид сбоку на SK_<W>_L0..L3 (уровни сверху вниз) — для глаз. blender -b --factory-startup --python ... -- <folder> <name> <out.png>
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
folder, name, out = sys.argv[sys.argv.index("--") + 1:][:3]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
lo, hi = Vector((9, 9, 9)), Vector((-9, -9, -9))
for L in range(4):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, folder, f"{name}_L{L}.fbx"))
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.location.z -= L * 0.32
bpy.context.view_layer.update()
for o in bpy.data.objects:
    if o.type == "MESH":
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
s = bpy.context.scene
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.color_type, sh.single_color, sh.show_cavity, sh.show_object_outline, sh.light = "SINGLE", (0.85, 0.8, 0.7), True, True, "STUDIO"
s.render.resolution_x, s.render.resolution_y = 1400, 900
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
s.collection.objects.link(cam); s.camera = cam
c = (lo + hi) / 2
size = hi - lo
cam.data.type = "ORTHO"
cam.data.ortho_scale = max(size.y, size.z * 1400 / 900) * 1.08
cam.location = (c.x + 5, c.y, c.z)
cam.rotation_euler = (math.radians(90), 0, math.radians(90))
s.world = bpy.data.worlds.new("W"); s.world.color = (0.3, 0.32, 0.31)
s.render.filepath = out
bpy.ops.render.render(write_still=True)
print("SIDE ok", out)
