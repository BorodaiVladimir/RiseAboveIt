# Проверка блокаута «Подвала» по выгрузке (Export/SM_Basement_*.fbx + ArenaBasement_Layout.csv), как это увидит UE.
#   blender.exe -b --factory-startup --python Arena_Basement/check_basement.py
# Код выхода 1, если хоть одна проверка не прошла. Гонять после любой правки build_basement.py / basement_shape.py.
# Многоэтажная сетка 0.5 м: в каждой колонке ищем ВСЕ поверхности (пол, дно втулки, доска, полки).
# Узел проходим, если уклон < 44° и в росте игрока (0.05–1.9 м над поверхностью; в 0.3 м вбок — от 0.35 м, низ капсулы скруглён) нет коллизии UCX.
# Соседи — подъём ≤ 0.45 м (вниз спрыгнуть можно) и между ними нет стенки (горизонтальные лучи на 0.5 и 1.4 м).
import bpy, os, sys, csv, math
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import basement_shape as S

EXP = os.path.join(HERE, "Export")
fails = []

def need(ok, msg):
    print(("  ok   " if ok else "  FAIL ") + msg)
    if not ok:
        fails.append(msg)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
names = sorted(f for f in os.listdir(EXP) if f.startswith("SM_Basement_") and f.endswith(".fbx"))
need(len(names) == 11, f"выгрузка: {len(names)} FBX SM_Basement_*")
for f in names:
    bpy.ops.import_scene.fbx(filepath=os.path.join(EXP, f))
rows = list(csv.DictReader(open(os.path.join(EXP, "ArenaBasement_Layout.csv"), encoding="utf-8")))
P = {r["Label"]: Vector((float(r["X"]) / 100, -float(r["Y"]) / 100, float(r["Z"]) / 100)) for r in rows}

def bvh(objs):
    verts, polys = [], []
    for o in objs:
        mw, base = o.matrix_world, len(verts)
        verts += [mw @ v.co for v in o.data.vertices]
        polys += [[base + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(verts, polys)

objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
ucx = [o for o in objs if o.name.startswith("UCX_")]
for n in names:
    m = n[:-4]
    if m != "SM_Basement_Cobwebs":
        need(any(o.name.startswith("UCX_" + m) for o in ucx), f"у {m} есть UCX")
C = bvh(ucx)
UP, DN = Vector((0, 0, 1)), Vector((0, 0, -1))
STEP, BODY = 0.5, 1.9
XS = [S.X0 + 0.25 + STEP * i for i in range(int((S.X1 - S.X0) / STEP))]
YS = [S.EDGE_Y - 3.0 + STEP * j for j in range(int((S.WALL_Y - S.EDGE_Y + 3.0) / STEP))]
OFF = [Vector((0, 0, 0)), Vector((0.3, 0, 0)), Vector((-0.3, 0, 0)), Vector((0, 0.3, 0)), Vector((0, -0.3, 0))]

def surfaces(x, y):
    """Все поверхности колонки сверху вниз: (z, уклон°)."""
    out, z = [], S.CEIL - 0.05
    while z > -0.5:
        h = C.ray_cast(Vector((x, y, z)), DN)
        if h[0] is None:
            break
        out.append((h[0].z, math.degrees(math.acos(min(1, abs(h[1].z))))))
        z = h[0].z - 0.01
    return out

def clear(x, y, g):
    for o in OFF:
        lift = 0.05 if o.length == 0 else 0.35     # низ капсулы скруглён: по краям пол может подниматься (дно втулки)
        p = Vector((x, y, g + lift)) + o
        if C.ray_cast(p, UP, BODY - lift)[0] is not None:
            return False
        if C.ray_cast(Vector((x, y, g + BODY)) + o, DN, BODY - 0.5)[0] is not None:
            return False
    return True

nodes = {}                                     # (i, j) -> [z,...]
for i, x in enumerate(XS):
    for j, y in enumerate(YS):
        zs = [g for g, sl in surfaces(x, y) if sl < 44 and clear(x, y, g)]
        if zs:
            nodes[(i, j)] = zs
print(f"CHECK узлов {sum(len(v) for v in nodes.values())}")

def wall_between(a, b, z):
    d = b - a
    for hz in (0.5, 1.4):
        if C.ray_cast(a + Vector((0, 0, z + hz)), d.normalized(), d.length)[0] is not None:
            return True
    return False

def bfs(start, banned=lambda x, y, z: False):
    seen = {start}
    q = deque([start])
    while q:
        i, j, z = q.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for z2 in nodes.get((i + a, j + b), []):
                n = (i + a, j + b, z2)
                if n in seen or z2 - z > 0.45 or banned(XS[i + a], YS[j + b], z2):   # вверх — шаг 0.45, вниз — спрыгнуть можно
                    continue
                if wall_between(Vector((XS[i], YS[j], 0)), Vector((XS[i + a], YS[j + b], 0)), max(z, z2)):
                    continue
                seen.add(n)
                q.append(n)
    return seen

def node_at(p, r=1.0, dz=0.6):
    best = None
    for (i, j), zs in nodes.items():
        dxy = math.hypot(XS[i] - p.x, YS[j] - p.y)
        if dxy <= r:
            for z in zs:
                if abs(z - p.z) <= dz and (best is None or dxy < best[0]):
                    best = (dxy, (i, j, z))
    return best[1] if best else None

ps = P["PlayerStart"]
start = node_at(Vector((ps.x, ps.y, 0)))
need(start is not None, f"PlayerStart на проходимом полу {tuple(round(c, 2) for c in ps)}")
if fails:
    print("CHECK FAIL"); sys.exit(1)
R = bfs(start)
pts = [(XS[i], YS[j], z) for i, j, z in R]
print(f"CHECK достижимо {len(R)} узлов ({len(R) * STEP * STEP:.0f} м²)")

def reached(p, r=1.5, dz=0.6):
    return any(math.hypot(x - p.x, y - p.y) <= r and abs(z - p.z) <= dz for x, y, z in pts)

need(reached(P["SafeZone_Workbench"] * Vector((1, 1, 0)), 2.8), "от старта доходим до верстака в коробке")
need(reached(Vector((S.BOSS_C[0], S.BOSS_C[1], 0))), "доходим до центра арены (слив)")
in_tube = [x for x, y, z in pts if abs(y - S.TUBE_Y) < S.TUBE_RI and S.TUBE_X0 < x < S.TUBE_X1 and z > 0.05]
need(len(in_tube) > 10 and max(in_tube) - min(in_tube) > S.TUBE_X1 - S.TUBE_X0 - 2, f"втулка проходима насквозь: x {min(in_tube or [0]):.1f}…{max(in_tube or [0]):.1f}")
R2 = bfs(start, lambda x, y, z: S.TUBE_X0 - 0.5 < x < S.TUBE_X1 + 0.5 and abs(y - S.TUBE_Y) < S.TUBE_RO + 0.3)
need(not any(XS[i] > S.BARR_X1 + 1 for i, j, z in R2), "без втулки за завал не пройти")
S2 = S.SHELVES[1]
on_shelf = [(x, y, z) for x, y, z in pts if S.RACK_Y0 < y < S.RACK_Y1 and abs(z - S2) < 0.1]
need(len(on_shelf) > 100, f"по доске забираемся на вторую полку: {len(on_shelf)} узлов на ней")
need(not any(z > S2 + 1.0 for x, y, z in pts), f"выше второй полки не забраться: max z {max(z for _, _, z in pts):.2f}")
under = [(x, y) for x, y, z in pts if S.RACK_Y0 + 0.5 < y < S.RACK_Y1 - 0.5 and z < 0.1 and S.RACK_X0 < x < S.RACK_X1]
need(len(under) > 200, f"под нижней полкой есть лаз: {len(under)} узлов")
need(not any(y < S.EDGE_Y - 0.3 for _, y, _ in pts), "за невидимую стену к коробкам не выйти")

for lab, p in P.items():
    if not (lab.startswith("Spawn_") or lab.startswith("Loot_")):
        continue
    near = C.find_nearest(p + Vector((0, 0, 0.6)))
    d = near[3] if near[0] else 99
    need(d > 0.6, f"{lab} не в коллизии: до UCX {d:.2f} м")
    if lab.startswith("Spawn_Spider"):          # пауки лазают и спрыгивают — достаточно, что не в коллизии
        continue
    if lab.startswith("Spawn_Bat"):
        need(p.z < S.CEIL - 4, f"{lab} под потолком, ниже балок (z {p.z:.1f})")
        continue
    need(reached(p - Vector((0, 0, 0.3)), 2.5), f"{lab}: стоит на достижимой поверхности (z {p.z - 0.3:.2f})")

print("CHECK PASS" if not fails else f"CHECK FAIL ({len(fails)})")
sys.exit(1 if fails else 0)
