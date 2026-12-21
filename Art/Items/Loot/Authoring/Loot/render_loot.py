# Превью лута: blender.exe -b Loot/Loot.blend --python Loot/render_loot.py  →  Loot/Loot_sheet.png
import bpy, os
from mathutils import Vector
HERE = os.path.dirname(bpy.data.filepath)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_backface_culling = "FLAT", "TEXTURE", True
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.16, 0.17, 0.2)
sc.render.resolution_x, sc.render.resolution_y = 1600, 800
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -0.004))
m = bpy.data.materials.new("M_Ground"); m.diffuse_color = (0.32, 0.22, 0.14, 1)
bpy.context.object.data.materials.append(m)
for o in bpy.data.objects:                       # подписи
    if o.name.startswith("SM_Loot_"):
        bpy.ops.object.text_add(location=o.location + Vector((-0.22, -0.32, 0)))
        t = bpy.context.object; t.data.body = o.name[8:]; t.data.size = 0.07
        tm = bpy.data.materials.new("M_Txt"); tm.diffuse_color = (1, 0.9, 0.4, 1); t.data.materials.append(tm)
cd = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cd.lens = 32
tgt = Vector((0.0, 0.3, 0)); cam.location = tgt + Vector((0, -2.9, 2.6))
cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = os.path.join(HERE, "Loot_sheet.png")
bpy.ops.render.render(write_still=True)
