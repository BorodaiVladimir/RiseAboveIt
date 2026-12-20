# Проверка рук с оружием по числам: blender.exe -b FP_Arms.blend --python check_weapons.py -- <action,...> [уровень] [шаг кадров]
#   CLIP — насколько глубоко вершины кистей и пальцев уходят внутрь оружия и вершины оружия — внутрь кистей
#          (оба направления: у низкополигональных пальцев мало вершин, тонкое ложе проходит между ними);
#   SCREEN — доля кадра (вид из игры, FOV 90, 16:9), которую занимают руки с оружием (по кадрам с шагом).
# Оружие ставится как в preview_weapons.py: на кость weapon с масштабом WEAPON_SCALE, поза — A_<W>_Level<уровень>
# или пара Fire/Reload. Контур (вывернутая оболочка) в проверку проникновения не входит.
import bpy, sys, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index("--") + 1:]
actions = args[0].split(",")
level = int(args[1]) if len(args) > 1 else 3
step = int(args[2]) if len(args) > 2 else 4
HERE = os.path.dirname(bpy.data.filepath)
sys.path.insert(0, os.path.join(HERE, "..", "Weapons"))
import weapon_parts

scene = bpy.context.scene
arm = bpy.data.objects["Armature"]
arms_obj = bpy.data.objects.get("SK_FP_Arms") or bpy.data.objects["SK_FP_Arms_Toon"]   # toon-руки: контур в том же меше
HAND = ("hand_", "index_", "middle_", "ring_", "pinky_", "thumb_")
groups = {g.index: g.name for g in arms_obj.vertex_groups}
_outline = {i for i, m in enumerate(arms_obj.data.materials) if m and m.name.startswith("M_Outline")}
_outline_v = {i for p in arms_obj.data.polygons if p.material_index in _outline for i in p.vertices}
hand_verts = [v.index for v in arms_obj.data.vertices if v.index not in _outline_v
              and any(groups[g.group].startswith(HAND) and g.weight > 0.5 for g in v.groups)]
hand_set = set(hand_verts)
hand_polys = [tuple(p.vertices) for p in arms_obj.data.polygons if all(i in hand_set for i in p.vertices)]

weapons = {}
def load_weapon(w):
    if w in weapons:
        return weapons[w]
    path = os.path.join(HERE, "..", "Weapons", w, f"{w}_Assembly.blend")
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n in ("Armature", f"SK_{w}")]
        dst.actions = [n for n in src.actions if n.startswith(f"A_{w}_")]
    for o in dst.objects:
        scene.collection.objects.link(o)
    w_arm = next(o for o in dst.objects if o.type == "ARMATURE")
    w_obj = next(o for o in dst.objects if o.type == "MESH")
    w_arm.animation_data_create()
    wg = {g.index: g.name for g in w_obj.vertex_groups}
    vbone = [next((wg[g.group] for g in v.groups if g.weight > 0.5), None) for v in w_obj.data.vertices]
    weapons[w] = (w_arm, w_obj, vbone)
    return weapons[w]

# рендер силуэта: всё белое на чёрном, без пола
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.single_color = "FLAT", "SINGLE", (1, 1, 1)
sh.show_backface_culling = True
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0, 0, 0)
scene.render.resolution_x, scene.render.resolution_y = 256, 144
scene.render.image_settings.file_format = "PNG"
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens, cam.data.clip_start = 18, 0.01                       # 18 мм на 36 мм кадра = FOV 90
cam.rotation_euler = (Vector((0, -1, 0))).to_track_quat("-Z", "Y").to_euler()
TMP = os.path.join(bpy.app.tempdir, "rai_cover.png")

def coverage():
    scene.render.filepath = TMP
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(TMP, check_existing=False)
    px = np.array(img.pixels[:]).reshape(-1, 4)[:, 0]
    bpy.data.images.remove(img)
    return float((px > 0.2).mean())

def inside_depth(bvh, p, k):
    """Глубина точки p (в осях меша оружия) внутри меша, 0 — снаружи. Внутри = нечётное число пересечений
    луча и ближайшая грань смотрит от точки."""
    loc, nrm, _, dist = bvh.find_nearest(p)
    if loc is None or (p - loc).dot(nrm) >= 0:
        return 0.0
    odd = 0
    for d in (Vector((0.577, 0.577, 0.577)), Vector((-0.6, 0.2, -0.77)), Vector((0.1, -0.95, 0.3))):
        hits, o = 0, p.copy()
        for _ in range(64):
            h = bvh.ray_cast(o, d)
            if h[0] is None:
                break
            hits += 1
            o = h[0] + d * 1e-5
        odd += hits % 2
    return dist * k if odd >= 2 else 0.0          # большинство из трёх лучей: у кисти открыт срез запястья

for action in actions:
    arm.animation_data.action = bpy.data.actions[action]
    w = action.split("_")[2]
    end = int(bpy.data.actions[action].frame_range[1])
    w_arm = w_obj = None
    k = 1.0
    if w != "Fists":
        w_arm, w_obj, vbone = load_weapon(w)
        k = weapon_parts.WEAPON_SCALE[w]
        kind = action.split("_")[-1]
        w_arm.animation_data.action = bpy.data.actions[f"A_{w}_{kind}_L{level}" if kind in ("Fire", "Reload") else f"A_{w}_Level{level}"]
    for o in [o for o in scene.objects if o.type == "MESH" and o.name.startswith("SK_")]:
        o.hide_render = o not in (arms_obj, w_obj)
    worst, cov = (0.0, 0, ""), []
    per = {"l": 0.0, "r": 0.0}                      # худшее по каждой руке
    for f in range(end + 1):
        scene.frame_set(f)
        if w_arm:
            w_arm.matrix_world = arm.matrix_world @ arm.pose.bones["weapon"].matrix @ Matrix.Scale(k, 4)
            bpy.context.view_layer.update()
            outl = [m for m in w_obj.modifiers if m.type == "SOLIDIFY"]
            for m in outl:
                m.show_viewport = False
            dg = bpy.context.evaluated_depsgraph_get()
            bvh = BVHTree.FromObject(w_obj, dg)
            for m in outl:
                m.show_viewport = True
            am = arms_obj.evaluated_get(dg).to_mesh()
            to_w = w_obj.matrix_world.inverted() @ arms_obj.matrix_world
            for i in hand_verts:
                pw = to_w @ am.vertices[i].co
                dpt = inside_depth(bvh, pw, k)
                sd = "l" if any(groups[g.group].endswith("_l") for g in arms_obj.data.vertices[i].groups) else "r"
                per[sd] = max(per[sd], dpt)
                if dpt > worst[0]:
                    side = "l" if any(groups[g.group].endswith("_l") for g in arms_obj.data.vertices[i].groups) else "r"
                    worst = (dpt, f, f"{side}, кисть ({groups[max(arms_obj.data.vertices[i].groups, key=lambda g: g.weight).group]}) в оружии у {tuple(round(x, 3) for x in pw)}")
            # обратно: вершины оружия внутри кисти (спрятанные scale-0 детали стянуты в точку — пропускаем)
            hbvh = BVHTree.FromPolygons([v.co.copy() for v in am.vertices], hand_polys)
            wm = w_obj.evaluated_get(dg).data
            to_a = arms_obj.matrix_world.inverted() @ w_obj.matrix_world
            for v in wm.vertices:
                b = vbone[v.index] if v.index < len(vbone) else None
                if b is None or w_arm.pose.bones[b].matrix.to_scale().x < 0.1:
                    continue
                q = to_a @ v.co
                dpt = inside_depth(hbvh, q, 1.0)
                if dpt > 0:
                    vi = hand_polys[hbvh.find_nearest(q)[2]][0]
                    side = "l" if any(groups[g.group].endswith("_l") for g in arms_obj.data.vertices[vi].groups) else "r"
                    per[side] = max(per[side], dpt)
                if dpt > worst[0]:
                    worst = (dpt, f, f"{side}, оружие ({b}) в кисти у {tuple(round(x, 3) for x in v.co)}")
            arms_obj.evaluated_get(dg).to_mesh_clear()
        if f % step == 0 or f == end:
            cov.append(coverage())
    print(f"CHECK {action}: CLIP max {worst[0] * 100:.1f} см (кадр {worst[1]}, рука {worst[2]})   "
          f"[l {per['l'] * 100:.1f}, r {per['r'] * 100:.1f}]   SCREEN ср {np.mean(cov) * 100:.0f}% макс {max(cov) * 100:.0f}%")
