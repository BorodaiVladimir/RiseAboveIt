# Видны ли в кадре обрезанные концы рук (плечи меша): blender.exe -b <blend> --python check_stumps.py -- <action,...>
# Концы рук — вершины, которые в позе покоя лежат позади камеры (y > STUMP_Y, у плеч). Если такая вершина после
# анимации попадает в кадр (FOV 90° по горизонтали, 16:9) — в игре будет видно «обрубок» рукава.
import bpy, math, sys

STUMP_Y = 0.02
H_TAN = math.tan(math.radians(45.0))
V_TAN = H_TAN * 9 / 16
MARGIN = 0.97                      # чуть внутри рамки — то, что на самом краю, не считаем

arm = bpy.data.objects["Armature"]
mesh = bpy.data.objects.get("SK_FP_Arms") or bpy.data.objects["SK_FP_Arms_Toon"]
scene = bpy.context.scene
rest = [v.co.copy() for v in mesh.data.vertices]
stumps = [i for i, co in enumerate(rest) if (mesh.matrix_world @ co).y > STUMP_Y]

def visible(p):
    if p.y > -0.03:                # за камерой / в плоскости камеры
        return False
    d = -p.y
    return abs(p.x) / d < H_TAN * MARGIN and abs(p.z) / d < V_TAN * MARGIN

bad_total = 0
for name in sys.argv[sys.argv.index("--") + 1].split(","):
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    f0, f1 = map(int, act.frame_range)
    worst = (0, None)
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = mesh.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        n = sum(1 for i in stumps if visible(mw @ me.vertices[i].co))
        ev.to_mesh_clear()
        if n > worst[0]:
            worst = (n, f)
    ok = worst[0] == 0
    bad_total += not ok
    print(f"STUMPS {name}: {'PASS' if ok else 'FAIL'}" + ("" if ok else f" — {worst[0]} вершин концов рук в кадре (кадр {worst[1]})"))
print(f"STUMPS {'PASS' if not bad_total else f'FAIL ({bad_total})'}  (вершин концов: {len(stumps)})")
