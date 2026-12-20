# Осмотр банки (SM_Ditch_SafeZone) как в UE: материал односторонний → задние грани не рисуются.
# blender -b --factory-startup --python Arena_Ditch/inspect_can.py -- <out.png>
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ditch_shape as S
out = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, "Export", "SM_Ditch_SafeZone.fbx"))
for o in bpy.context.scene.objects:
    if o.name.startswith("UCX_"):
        o.hide_render = True
s = bpy.context.scene
s.render.engine = "BLENDER_WORKBENCH"
sh = s.display.shading
sh.color_type, sh.light, sh.show_backface_culling, sh.show_cavity = "MATERIAL", "STUDIO", True, True
s.render.resolution_x, s.render.resolution_y = 640, 480
s.world = bpy.data.worlds.new("W"); s.world.color = (0.55, 0.7, 0.9)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); s.collection.objects.link(cam); s.camera = cam
cam.data.lens = 24
c = Vector(((S.CAN_X0 + S.CAN_X1) / 2, S.yc(-70), S.CAN_R - S.CAN_SINK))
views = {"open_end": Vector((14, 0, 2)), "closed_end": Vector((-14, 0, 2)), "side": Vector((0, -16, 4)), "top": Vector((0, -3, 16)), "player": Vector((S.START_X - c.x, 0, 1.7 - c.z)), "inside_out": Vector((-2.5, 0, -0.3))}
paths = []
for name, off in views.items():
    cam.location = c + off
    tgt = c if name != "inside_out" else c + Vector((10, 0, 0))
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = os.path.join(os.path.dirname(out), f"can_{name}.png")
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
    paths.append(p)
print("CAN " + ";".join(paths))
