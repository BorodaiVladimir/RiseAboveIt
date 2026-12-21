# Отдельные скелетал-меши оружия по уровням улучшения: SK_<W>_L0..L3 (и SK_<W>_Sewer_L0..L3).
# Основной SK_<W> содержит все детали сразу, уровень в нём включается позой A_<W>_LevelN (кости со scale 0).
# Здесь для каждого уровня из меша удаляются детали, спрятанные в позе A_<W>_LevelN, — остальное как в SK_<W>:
# тот же скелет (префикс sp_/xb_, масштаб 0.7, общий с руками SK_FP_Arms), та же выгрузка FBX.
# Анимации рук, выстрела/перезарядки и сборки работают на любом из этих мешей.
#   blender -b --factory-startup --python Weapons/export_level_meshes.py
import bpy, bmesh, sys, os, ast, json
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "Shared"), os.path.join(HERE, "Sewer")]
import weapon_parts as wp
import lowpoly as lp

# помощники выгрузки — ровно те, что у build_assembly.export (как делает build_sewer.py)
src = ast.parse(open(os.path.join(HERE, "build_assembly.py"), encoding="utf-8-sig").read())
ns = {"bpy": bpy, "Vector": Vector}
exec(compile(ast.Module(body=[n for n in src.body if isinstance(n, ast.FunctionDef)
                              and n.name in {"prefix_bones", "scale_rig", "channelbag_fcurves"}], type_ignores=[]),
             "export_helpers", "exec"), ns)

JOBS = [  # (исходник .blend, меш, папка выгрузки, имя, как выгружать)
    ("Spear/Spear_Assembly.blend", "SK_Spear", "Spear", "SK_Spear", "base"),
    ("Crossbow/Crossbow_Assembly.blend", "SK_Crossbow", "Crossbow", "SK_Crossbow", "base"),
    ("Sewer/Spear/Spear_Sewer.blend", "SK_Spear_Sewer", "Sewer/Spear", "SK_Spear_Sewer", "sewer"),
    ("Sewer/Crossbow/Crossbow_Sewer.blend", "SK_Crossbow_Sewer", "Sewer/Crossbow", "SK_Crossbow_Sewer", "sewer"),
    ("Basement/Spear/Spear_Basement.blend", "SK_Spear_Basement", "Basement/Spear", "SK_Spear_Basement", "sewer"),
    ("Basement/Crossbow/Crossbow_Basement.blend", "SK_Crossbow_Basement", "Basement/Crossbow", "SK_Crossbow_Basement", "sewer"),
]
ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []     # -- SK_Spear_Sewer ... — только эти
JOBS = [j for j in JOBS if not ONLY or j[3] in ONLY]
report = {}

def hidden_bones(arm, weapon, level):
    arm.animation_data.action = bpy.data.actions[f"A_{weapon}_Level{level}"]  # weapon = префикс действий (Spear / Spear_Sewer)
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()
    return {pb.name for pb in arm.pose.bones if pb.matrix.to_scale().length < 0.05}

def export_fbx(arm, obj, path, how):
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    if how == "base":                                   # как build_assembly.export
        bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                                 apply_scale_options="FBX_SCALE_ALL", add_leaf_bones=False,
                                 use_armature_deform_only=True, bake_anim=False, mesh_smooth_type="FACE",
                                 use_mesh_modifiers=True)
    else:                                               # как build_sewer.export_weapon
        lp.export_mesh(arm, obj, path)

for blend, mesh, folder, name, how in JOBS:
    weapon = name.split("_")[1]
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, blend))
    act = name[3:] if f"A_{name[3:]}_Level0" in bpy.data.actions else weapon     # наборы локаций: A_Spear_Sewer_*
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    src_obj = bpy.data.objects[mesh]
    hide = {L: hidden_bones(arm, act, L) for L in range(4)}      # имена до префикса
    ns["prefix_bones"](arm, wp.BONE_PREFIX[weapon])
    ns["scale_rig"](arm, src_obj, wp.WEAPON_SCALE[weapon])
    pre = wp.BONE_PREFIX[weapon]
    arm.animation_data.action = bpy.data.actions[f"A_{act}_Level0"]
    bpy.context.scene.frame_set(0)
    report[name] = {}
    for L in range(4):
        gone = {pre + b if b not in ("root", "weapon") else b for b in hide[L]}
        obj = src_obj.copy()
        obj.data = src_obj.data.copy()
        obj.name = obj.data.name = f"{name}_L{L}"
        bpy.context.scene.collection.objects.link(obj)
        gname = {g.index: g.name for g in obj.vertex_groups}
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        dl = bm.verts.layers.deform.active
        kill = []
        for v in bm.verts:
            ws = [(w, gname[g]) for g, w in v[dl].items() if gname[g] != "outline_w"]
            if ws and max(ws)[1] in gone:
                kill.append(v)
        bmesh.ops.delete(bm, geom=kill, context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
        path = os.path.join(HERE, folder, f"{name}_L{L}.fbx")
        # поза выгрузки = поза этого уровня: в FBX кости оставшихся деталей должны быть со scale 1,
        # иначе (как у SK_<W>, выгруженного в Level0) детали в исходной позе меша сжаты в точку
        arm.animation_data.action = bpy.data.actions[f"A_{act}_Level{L}"]
        bpy.context.scene.frame_set(0)
        export_fbx(arm, obj, path, how)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        report[name][f"L{L}"] = dict(verts=len(obj.data.vertices), tris=tris, removed=len(kill),
                                     hidden_parts=sorted(b for b in hide[L] if not b.startswith("tape")))
        bpy.data.objects.remove(obj, do_unlink=True)
    report[name]["full_mesh_verts"] = len(src_obj.data.vertices)
    report[name]["bones"] = len(arm.data.bones)

out = os.path.join(HERE, "level_meshes_report.json")
if ONLY and os.path.exists(out):                                   # частичный прогон — дописать к прежнему отчёту
    report = {**json.load(open(out, encoding="utf-8")), **report}
json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("LEVELS " + json.dumps({k: {l: v[l]["tris"] for l in ("L0", "L1", "L2", "L3")} for k, v in report.items()}))
