# Снаряды: blender.exe -b --factory-startup --python Weapons/build_projectiles.py  →  Weapons/Projectiles/SM_Proj_*.fbx
#   SM_Proj_Bolt          — болт арбалета в полёте (тот же шип, что лежит в желобе), 0.72 м
#   SM_Proj_MosquitoSpit  — плевок комара: капля выпитой крови с хвостиком
#   SM_Proj_SnakeFang     — клык змеи в полёте (снаряд арбалета из лута змеи), 0.6 м
#   SM_Crossbow_SnakeFang — тот же клык, заряженный в желоб: ×0.7 (размер оружия в игре), начало — хвост клыка,
#                           остриё по −Y, верх +Z. Крепить к сокету/кости xb_bolt меша арбалета:
#                           Location и Rotation — Snap to Target, Scale — Keep World (у костей масштаб 100).
# Смотрят в +X (вперёд актора в UE), начало координат — центр снаряда. Тун-палитра + контур, как у оружия.
import bpy, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, HERE)
import lowpoly as lp
import weapon_parts as wp

OUT = os.path.join(HERE, "Projectiles")

def bolt(mb):
    wp.bolt(mb, (0, wp.XB_BOLT_LEN / 2, 0), wp.XB_BOLT_LEN, 0.016)

def snake_fang(mb):
    wp.fang(mb, (0, wp.FANG_LEN / 2, 0), curve=0.12)

def snake_fang_loaded(mb):
    wp.fang(mb, (0, 0, 0.012), curve=-0.1)   # изгиб вверх — не уходит в ложе; хвост в начале координат, чуть выше оси болта — клык толще, лежит в желобе

def spit(mb):
    mb.tube([Vector((0, 0.16, 0)), Vector((0, 0.06, 0)), Vector((0, -0.02, 0)), Vector((0, -0.07, 0)), Vector((0, -0.09, 0))],
            [0.0, 0.035, 0.06, 0.05, 0.0], 8, "blood", "root")
    for i, (x, z, r) in enumerate(((0.05, 0.04, 0.018), (-0.045, -0.03, 0.014))):      # брызги рядом
        mb.ellipsoid(Vector((x, 0.1 + 0.03 * i, z)), (r, r * 1.6, r), 6, 4, "blood", "root")

lp.clear_scene()
os.makedirs(OUT, exist_ok=True)
mat = lp.palette_material("M_Palette_Toon", toon=True)
for name, fn in (("Proj_Bolt", bolt), ("Proj_MosquitoSpit", spit), ("Proj_SnakeFang", snake_fang),
                 ("Crossbow_SnakeFang", snake_fang_loaded)):
    mb = lp.MeshBuilder(seed=3)
    fn(mb)
    obj = mb.finish(f"SM_{name}", [mat], smooth_angle=35)
    if name.startswith("Proj_"):
        obj.data.transform(Matrix.Rotation(math.radians(90), 4, "Z"))     # вперёд −Y → +X
    else:                       # в UE у кости xb_bolt вперёд −Y своей системы = +Y Blender; ×0.7 — размер оружия
        obj.data.transform(Matrix.Rotation(math.radians(180), 4, "Z") @ Matrix.Scale(wp.WEAPON_SCALE["Crossbow"], 4))
    lp.toonify(obj)
    lp.add_outline(obj, 0.004)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj.name + ".fbx"), use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", bake_anim=False, mesh_smooth_type="FACE",
                             use_mesh_modifiers=True)
    d = obj.dimensions
    print(f"PROJ {obj.name}: tris={sum(len(p.vertices) - 2 for p in obj.data.polygons)} size={d.x:.2f}x{d.y:.2f}x{d.z:.2f} m")
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "Projectiles.blend"))
print("PROJ: done")
