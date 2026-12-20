# Блокаут локации «Подвал» для UE (серый черновик под проверку геймплея; арт — позже).
# Запуск: blender.exe -b --factory-startup --python Arena_Basement/build_basement.py
# Пишет в Arena_Basement/Export/ (все меши в начале координат, ставятся в (0,0,0) уровня):
#   SM_Basement_Room      — пол, стены, окошко-продух (UCX)
#   SM_Basement_Ceiling   — потолок, балки, трубы под потолком (UCX у плиты)
#   SM_Basement_Junk      — свалка: кирпичи, ящики, банки, комки газеты, крышки, гвозди, мышеловка (UCX)
#   SM_Basement_Boxes     — ряд коробок и мешков вдоль дальней стороны (UCX)
#   SM_Basement_Barricade — завал из книг и ящика, пройти можно только через втулку (UCX)
#   SM_Basement_Tube      — картонная втулка, сквозь неё проход (UCX кусками)
#   SM_Basement_Shelf     — стеллаж, вещи на полках, упавшая доска на вторую полку (UCX)
#   SM_Basement_Boiler    — котёл, трубы, слив в полу, лампочка над ареной (UCX)
#   SM_Basement_SafeZone  — картонная коробка на боку, внутри верстак SM_Safe_Workbench из «Земли» (UCX)
#   SM_Basement_Cobwebs   — паутина (двусторонняя, без коллизии)
#   SM_Basement_Boundary  — невидимая стена перед коробками (UCX, в UE Hidden in Game)
#   ArenaBasement_Layout.csv — PlayerStart, спавны, safe zone, свет, триггер арены босса (см, оси UE)
# Форма — в basement_shape.py (её же читает check_basement.py). Масштаб ×18.
import bpy, bmesh, math, random, os, sys, csv
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, HERE)
import lowpoly as lp
import basement_shape as S

OUT = os.path.join(HERE, "Export")
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.startswith("SM_Basement_") or f == "ArenaBasement_Layout.csv":
        os.remove(os.path.join(OUT, f))
lp.clear_scene()
MATS = [lp.palette_material("M_Palette"), lp.palette_material("M_Palette_TwoSided"),
        lp.palette_material("M_Water"), lp.palette_material("M_Glow")]
OPAQUE, TWO_SIDED, WATER, GLOW = range(4)
V = Vector

# ------------------------------------------------------------------ примитивы
def frame(d):
    d = d.normalized()
    ref = V((0, 0, 1)) if abs(d.z) < 0.9 else V((1, 0, 0))
    u = d.cross(ref).normalized()
    return u, u.cross(d).normalized()

def ico(mb, subdiv):
    t = bmesh.new()
    bmesh.ops.create_icosphere(t, subdivisions=subdiv, radius=1.0)
    m = {v: mb.bm.verts.new(v.co) for v in t.verts}
    faces = [mb.bm.faces.new([m[v] for v in f.verts]) for f in t.faces]
    t.free()
    return list(m.values()), faces

class Part:
    def __init__(self, name, seed):
        self.name, self.mb, self.cols = name, lp.MeshBuilder(seed=seed), []

def tube(P, pts, radii, sides, sw, mat=OPAQUE, caps=True, col=False):
    mb = P.mb
    rings = []
    for i, p in enumerate(pts):
        u, v = frame(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        rings.append([mb.bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * radii[i])
                      for k in range(sides)])
    faces = []
    for A, B in zip(rings, rings[1:]):
        faces += [mb.bm.faces.new((A[k], A[(k + 1) % sides], B[(k + 1) % sides], B[k])) for k in range(sides)]
    if caps:
        faces += [mb.bm.faces.new(list(reversed(rings[0]))), mb.bm.faces.new(rings[-1])]
    mb.register([v for r in rings for v in r], faces, sw, "root", mat)
    co = [[v.co.copy() for v in r] for r in rings]
    if col:
        P.cols.extend(a + b for a, b in zip(co, co[1:]))
    return co

def cuboid(P, pts8, sw, mat=OPAQUE, col=True):
    """Брусок по 8 углам в порядке (x0/x1, y0/y1, z0/z1)."""
    vs = [P.mb.bm.verts.new(p) for p in pts8]
    idx = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    P.mb.register(vs, [P.mb.bm.faces.new([vs[i] for i in q]) for q in idx], sw, "root", mat)
    if col:
        P.cols.append([V(p) for p in pts8])

def aabb(lo, hi):
    return [V((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]

def box(P, cx, cy, sx, sy, h, sw, yaw=0.0, z0=0.0, col=True, mat=OPAQUE):
    """Брусок с центром основания (cx, cy, z0), размер sx × sy × h, поворот yaw (градусы) вокруг Z."""
    c = V((cx, cy, z0))
    R = Matrix.Rotation(math.radians(yaw), 3, "Z")
    pts = [c + R @ V((x, y, z)) for x in (-sx / 2, sx / 2) for y in (-sy / 2, sy / 2) for z in (0, h)]
    cuboid(P, pts, sw, mat, col)
    return pts

def slab(P, a, b, wdir, w, t, sw, col=True):
    """Доска по осевой a→b, ширина w вдоль wdir, толщина t."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    wdir = (V(wdir) - d * V(wdir).dot(d)).normalized()
    n = d.cross(wdir).normalized()
    pts = [p + s1 * wdir * w / 2 + s2 * n * t / 2 for p in (a, b) for s1 in (-1, 1) for s2 in (-1, 1)]
    cuboid(P, pts, sw, OPAQUE, col)

def cyl(P, x, y, r, h, sw, z0=0.0, sides=12, col=True, lid=None):
    base = V((x, y, z0))
    rings = tube(P, [base, base + V((0, 0, h))], [r, r], sides, sw)
    if col:
        P.cols.append(rings[0] + rings[1])
    if lid:                                                     # обод крышки
        tube(P, [base + V((0, 0, h - 0.05)), base + V((0, 0, h + 0.12))], [r * 1.04, r * 1.04], sides, lid)

def lying_cyl(P, c, yaw, L, r, sw, sides=12, col=True):
    d = V((math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), 0))
    c = V((c[0], c[1], r))
    rings = tube(P, [c - d * L / 2, c + d * L / 2], [r, r], sides, sw)
    if col:
        P.cols.append(rings[0] + rings[1])

def blob(P, x, y, r, sw, rng, squash=0.85, col=True):
    """Комок газеты / мешок: неровная икосфера на полу."""
    vs, fs = ico(P.mb, 1)
    for v in vs:
        p = v.co * (1 + rng.uniform(-0.22, 0.22))
        v.co = V((x + p.x * r, y + p.y * r, r * squash + p.z * r * squash))
    P.mb.register(vs, fs, sw, "root")
    if col:
        P.cols.append([v.co.copy() for v in vs])

def finish(P, smooth_angle=None):
    obj = P.mb.finish(P.name, MATS, uv_mode="flat", smooth_angle=smooth_angle)
    print(f"BASEMENT {P.name}: {sum(len(p.vertices) - 2 for p in obj.data.polygons)} tris, UCX {len(P.cols)}")
    return obj

def ucx(owner, idx, points):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in points]
    bmesh.ops.convex_hull(bm, input=vs)
    for v in [v for v in bm.verts if not v.link_faces]:
        bm.verts.remove(v)
    me = bpy.data.meshes.new(f"UCX_{owner}_{idx:02d}")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(me.name, me)
    bpy.context.scene.collection.objects.link(o)
    return o

def export(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, name + ".fbx"), use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", add_leaf_bones=False, bake_anim=False,
                             mesh_smooth_type="FACE", path_mode="COPY", embed_textures=True)

def put(P, smooth_angle=None):
    obj = finish(P, smooth_angle)
    export([obj] + [ucx(P.name, i, p) for i, p in enumerate(P.cols)], P.name)
    return obj

# ------------------------------------------------------------------ комната
P = Part("SM_Basement_Room", 1)
cuboid(P, aabb((S.X0 - 1, S.FAR_Y - 1, -1), (S.X1 + 1, S.WALL_Y + 1, 0)), "stone")                      # бетонный пол
cuboid(P, aabb((S.X0 - 1, S.WALL_Y, 0), (S.X1 + 1, S.WALL_Y + 1, S.CEIL)), "stone_b")                  # задняя стена
cuboid(P, aabb((S.X0 - 1, S.FAR_Y - 1, 0), (S.X1 + 1, S.FAR_Y, S.CEIL)), "stone_b")                    # дальняя
cuboid(P, aabb((S.X0 - 1, S.FAR_Y, 0), (S.X0, S.WALL_Y, S.CEIL)), "stone_b")                           # торцы
cuboid(P, aabb((S.X1, S.FAR_Y, 0), (S.X1 + 1, S.WALL_Y, S.CEIL)), "stone_b")
# цоколь-плинтус из потемневшего бетона и трещины-швы плит на полу (без коллизии)
cuboid(P, aabb((S.X0, S.WALL_Y - 0.25, 0), (S.X1, S.WALL_Y, 1.4)), "soil_dark", col=False)
for x in range(-70, 72, 18):
    cuboid(P, aabb((x - 0.08, S.FAR_Y, 0), (x + 0.08, S.WALL_Y, 0.02)), "stone_b", col=False)
# окошко-продух над ареной: рама, светящееся стекло (луч света ставится в UE), подоконник
WX0, WX1, WZ0, WZ1 = 40.0, 52.0, 29.0, 36.5
for lo, hi in (((WX0 - 0.8, S.WALL_Y - 0.6, WZ0 - 0.8), (WX1 + 0.8, S.WALL_Y, WZ0)),
               ((WX0 - 0.8, S.WALL_Y - 0.6, WZ1), (WX1 + 0.8, S.WALL_Y, WZ1 + 0.8)),
               ((WX0 - 0.8, S.WALL_Y - 0.6, WZ0), (WX0, S.WALL_Y, WZ1)),
               ((WX1, S.WALL_Y - 0.6, WZ0), (WX1 + 0.8, S.WALL_Y, WZ1)),
               (((WX0 + WX1) / 2 - 0.3, S.WALL_Y - 0.5, WZ0), ((WX0 + WX1) / 2 + 0.3, S.WALL_Y, WZ1))):
    cuboid(P, aabb(lo, hi), "wood_dry", col=False)
cuboid(P, aabb((WX0, S.WALL_Y - 0.15, WZ0), (WX1, S.WALL_Y - 0.05, WZ1)), "glass", GLOW, col=False)
room = put(P)

# ------------------------------------------------------------------ потолок
P = Part("SM_Basement_Ceiling", 2)
cuboid(P, aabb((S.X0 - 1, S.FAR_Y - 1, S.CEIL), (S.X1 + 1, S.WALL_Y + 1, S.CEIL + 1)), "stone_b")
for x in range(-72, 72, 12):                                                          # балки перекрытия
    cuboid(P, aabb((x - 0.7, S.FAR_Y, S.CEIL - 2.6), (x + 0.7, S.WALL_Y, S.CEIL)), "wood_dry", col=False)
for y, z, r, sw in ((S.WALL_Y - 1.4, 33.5, 0.9, "copper"), (S.WALL_Y - 3.6, 34.0, 0.6, "trash_metal")):   # трубы вдоль стены
    tube(P, [V((S.X0, y, z)), V((S.BOILER_C[0] - 2, y, z))], [r, r], 10, sw, caps=False)
    for x in range(-74, 60, 9):                                                       # хомуты
        cuboid(P, aabb((x - 0.15, y, z), (x + 0.15, S.WALL_Y, z + 0.25)), "steel", col=False)
# провод вдоль балки к лампочке над ареной
tube(P, [V((S.X0, S.WALL_Y - 0.3, S.CEIL - 0.3)), V((48.0, S.WALL_Y - 0.3, S.CEIL - 0.3)),
         V((S.BOSS_C[0] - 2, S.BOSS_C[1] + 1, S.CEIL - 0.3))], [0.12] * 3, 5, "char", caps=False)
ceiling = put(P)

# ------------------------------------------------------------------ 2. свалка: укрытия зигзагом
rng = random.Random(11)
P = Part("SM_Basement_Junk", 3)
def brick(x, y, z, yaw=0.0):
    box(P, x, y, 2.2, 4.5, 1.3, rng.choice(["copper", "cap_red"]), yaw, z)
# стенка из кирпичей поперёк полосы у дальней стороны (проход вдоль стены): x −52, y −14…+1
for row in range(3):
    for k in range(4):
        brick(-51.0 + (0.12 if row % 2 else 0), -12.0 + k * 4.55 + (2.27 if row % 2 else 0) * (k < 3), row * 1.3,
              rng.uniform(-3, 3))
# у стены после неё — банка краски и комок газеты как укрытие
cyl(P, -46.0, 9.5, 1.6, 3.4, "steel", lid="cap_red")
blob(P, -43.5, 3.5, 2.0, "coat", rng)
# второй барьер у стены: два деревянных ящика и банки-«стекло»; проход у дальней стороны
box(P, -38.0, 5.2, 5.4, 5.4, 4.5, "wood", 4)
box(P, -37.6, 10.9, 5.4, 6.4, 4.5, "wood_dry", -3)
box(P, -37.8, 8.0, 5.0, 5.0, 3.6, "wood", 12, z0=4.5)                                   # ящик сверху
for y in (-1.2, 0.6, 2.3):
    cyl(P, -38.6, y, 0.95, 2.7, "glass", lid="trash_metal")
# посреди прохода у коробок — газета, крышки, гвозди, кирпич
for x, y, r in ((-46.5, -8.5, 1.7), (-33.5, -10.0, 1.4), (-31.0, 6.5, 1.8)):
    blob(P, x, y, r, rng.choice(["coat", "coat_dirty", "bandage"]), rng)
for x, y in ((-55.0, 3.0), (-44.0, -3.5), (-35.0, -5.5)):
    cyl(P, x, y, 0.55, 0.3, rng.choice(["cap_red", "trash_metal", "brass"]), sides=10, col=False)
for x, y, yaw in ((-49.0, 6.0, 20), (-41.0, -11.5, -50), (-58.0, -6.0, 75)):
    lying_cyl(P, (x, y), yaw, 1.8, 0.09, "steel", 6, col=False)
brick(-60.0, -2.0, 0.0, 35)
# мышеловка (крысоловка) — декор-ловушка: основание, пружинная рамка, приманка
box(P, -56.5, -9.0, 3.2, 1.6, 0.18, "wood", 15)
R = Matrix.Rotation(math.radians(15), 3, "Z")
c = V((-56.5, -9.0, 0.18))
tube(P, [c + R @ V((-1.2, -0.7, 0)), c + R @ V((-1.2, 0.7, 0)), c + R @ V((1.0, 0.7, 0)), c + R @ V((1.0, -0.7, 0)),
         c + R @ V((-1.2, -0.7, 0))], [0.05] * 5, 5, "steel", caps=False)
blob(P, (c + R @ V((0.6, 0, 0))).x, (c + R @ V((0.6, 0, 0))).y, 0.25, "plastic_yellow", rng, col=False)
# швабра у стены по диагонали (над головой, не мешает)
tube(P, [V((-64.0, S.WALL_Y - 7.0, 0.3)), V((-64.0 + 4, S.WALL_Y - 0.3, 22))], [0.25, 0.25], 6, "wood_dry")
# в зоне 4: ящик с инструментами, опрокинутая банка краски, лужа, рассыпанные винты
box(P, 16.0, -1.5, 7.2, 3.6, 3.6, "cap_red", 8)
box(P, 16.0, -1.5, 3.0, 0.4, 1.2, "char", 8, z0=3.6, col=False)                       # ручка
lying_cyl(P, (22.5, -7.0), 70, 3.4, 1.6, "steel")
cyl(P, 25.0, -4.5, 3.0, 0.03, "char", sides=10, col=False)                             # лужа краски
for k in range(7):
    lying_cyl(P, (24.5 + rng.uniform(-4, 4), -1.0 + rng.uniform(-4, 4)), rng.uniform(0, 180), 1.1, 0.12, "brass", 6, col=False)
for x, y in ((-2.0, -6.0), (8.0, -10.0)):
    blob(P, x, y, 1.6, "coat", rng)
# укрытия на арене — по краю, середина свободна
brick(40.0, -9.5, 0.0, 70); brick(43.0, -11.5, 0.0, 10); brick(41.5, -10.5, 1.3, 40)
cyl(P, 57.0, -11.0, 1.6, 3.4, "steel", lid="frog_green")
junk = put(P, 40)

# ------------------------------------------------------------------ ряд коробок по дальней стороне + мешки
rng = random.Random(21)
P = Part("SM_Basement_Boxes", 4)
x = S.X0 + 1.0
while x < S.BOSS_C[0] + 16:
    sx = rng.uniform(7, 11)
    h = rng.uniform(6, 14)
    yaw = rng.uniform(-6, 6)
    sw = rng.choice(["wood", "wood", "bandage", "grass_dry"])
    sy = rng.uniform(7, 10)
    box(P, x + sx / 2, S.EDGE_Y - 0.6 - sy / 2 - rng.uniform(0, 1.5), sx, sy, h, sw, yaw)
    if rng.random() < 0.55:                                                           # вторая коробка сверху
        box(P, x + sx / 2 + rng.uniform(-1, 1), S.EDGE_Y - 5.5, sx * 0.8, 6.5, rng.uniform(4, 8), rng.choice(["wood", "bandage"]),
            yaw + rng.uniform(-12, 12), z0=h)
    x += sx + rng.uniform(0.3, 2.2)                                                    # тёмные щели между коробками
for bx_, by_, r in ((-30.0, -19.0, 4.5), (5.0, -21.0, 5.0), (60.0, -19.5, 4.0)):        # мешки (картошка / цемент)
    blob(P, bx_, by_, r, "coat_dirty", rng, squash=0.7)
boxes = put(P)

# ------------------------------------------------------------------ 3. завал: книги и ящик, проход только сквозь втулку
rng = random.Random(31)
P = Part("SM_Basement_Barricade", 5)
TY, RO = S.TUBE_Y, S.TUBE_RO
bx0, bx1 = S.BARR_X0, S.BARR_X1
# стопка книг от коробок до втулки (−Y сторона)
z = 0.0
for k in range(10):
    t = rng.uniform(0.6, 1.1)
    off = rng.uniform(-0.6, 0.6)
    cuboid(P, aabb((bx0 + off, S.EDGE_Y - 1.0, z), (bx1 + off, TY - RO - 0.05, z + t)), rng.choice(["cap_red", "doll_blue", "frog_dark", "coat", "bark"]))
    z += t
# со стороны стены: большой фанерный ящик и кирпичи сверху
cuboid(P, aabb((bx0 - 0.5, TY + RO + 0.05, 0), (bx1 + 0.5, S.WALL_Y, 9.0)), "wood_dry")
for k in range(3):
    box(P, bx0 + 1.5 + k * 2.3, TY + RO + 3.0 + k * 1.5, 2.2, 4.5, 1.3, "copper", rng.uniform(-8, 8), 9.0)
# кирпичи-подпорки под втулкой: закрывают клин у пола, внутрь втулки не лезут
for lo_, hi_ in ((TY - 2.65, TY - 1.35), (TY + 1.35, TY + 2.65)):
    cuboid(P, aabb((bx0, lo_, 0), (bx1, hi_, 0.7)), "copper")
barricade = put(P)

# ------------------------------------------------------------------ втулка
P = Part("SM_Basement_Tube", 6)
SIDES = 18
CZ = RO
def ring(r, x):
    return [V((x, TY + math.cos(2 * math.pi * k / SIDES) * r, CZ + math.sin(2 * math.pi * k / SIDES) * r)) for k in range(SIDES)]
R4 = [ring(RO, S.TUBE_X1), ring(RO, S.TUBE_X0), ring(S.TUBE_RI, S.TUBE_X0), ring(S.TUBE_RI, S.TUBE_X1)]
VV = [[P.mb.bm.verts.new(p) for p in r] for r in R4]
fs = [P.mb.bm.faces.new((A[k], A[(k + 1) % SIDES], B[(k + 1) % SIDES], B[k])) for A, B in zip(VV, VV[1:] + VV[:1]) for k in range(SIDES)]
P.mb.register([v for r in VV for v in r], fs, "wood", "root")
for k in range(SIDES):
    k2 = (k + 1) % SIDES
    P.cols.append([R4[0][k], R4[0][k2], R4[1][k], R4[1][k2], R4[2][k], R4[2][k2], R4[3][k], R4[3][k2]])
tube_o = put(P)

# ------------------------------------------------------------------ 4. стеллаж
rng = random.Random(41)
P = Part("SM_Basement_Shelf", 7)
TOP = S.SHELVES[-1] + 0.6
for x in S.POSTS_X:
    for y in (S.RACK_Y0 + 0.25, S.RACK_Y1 - 0.25):
        cuboid(P, aabb((x - 0.25, y - 0.25, 0), (x + 0.25, y + 0.25, TOP)), "steel")
for z in S.SHELVES:
    cuboid(P, aabb((S.RACK_X0 - 0.25, S.RACK_Y0, z - S.SHELF_T), (S.RACK_X1 + 0.25, S.RACK_Y1, z)), "wood_dry")
    cuboid(P, aabb((S.RACK_X0 - 0.25, S.RACK_Y0 - 0.05, z - 0.55), (S.RACK_X1 + 0.25, S.RACK_Y0 + 0.1, z - S.SHELF_T)), "steel", col=False)
# диагональные связи сзади (у стены, без коллизии)
for xa, xb in ((S.POSTS_X[0], S.POSTS_X[1]), (S.POSTS_X[1], S.POSTS_X[2])):
    for za, zb in ((0.5, S.SHELVES[1] - 0.5), (S.SHELVES[1] - 0.5, 0.5)):
        tube(P, [V((xa, S.RACK_Y1 - 0.2, za)), V((xb, S.RACK_Y1 - 0.2, zb))], [0.08, 0.08], 4, "steel", caps=False)
# упавшая доска: с пола на вторую полку (уклон ~30°)
slab(P, S.PLANK_A, S.PLANK_B, (1, 0, 0), 3.6, S.PLANK_T, "wood")
# вещи на полках. Вторая (доступная): ящик-укрытие, банки, моток проволоки, место под лут в дальнем конце
S2 = S.SHELVES[1]
box(P, -4.0, 10.0, 5.0, 5.0, 4.0, "wood", 6, z0=S2)
cyl(P, 14.0, 11.0, 1.6, 3.4, "steel", z0=S2, lid="doll_blue")
for x, y in ((20.0, 10.5), (21.9, 11.2), (23.5, 10.2)):
    cyl(P, x, y, 0.95, 2.7, "glass", z0=S2, lid="trash_metal")
tube(P, [V((8.0 + 1.3 * math.cos(a / 6 * math.pi), 11.0 + 1.3 * math.sin(a / 6 * math.pi), S2 + 0.25 + a * 0.02)) for a in range(13)],
     [0.22] * 13, 5, "copper", caps=False)
# нижняя полка — над лазом
for x in (-2.0, 6.0, 24.0):
    cyl(P, x, 9.5, 1.3, 2.0, rng.choice(["steel", "glass"]), z0=S.SHELVES[0], lid="trash_metal")
box(P, 15.0, 9.6, 6.0, 6.0, 2.8, "bandage", -4, z0=S.SHELVES[0])
# верхние полки — недоступные, для силуэта
for z in S.SHELVES[2:]:
    x = S.RACK_X0 + 1.5
    while x < S.RACK_X1 - 3:
        if rng.random() < 0.5:
            sx = rng.uniform(4, 7)
            box(P, x + sx / 2, 9.6, sx, rng.uniform(5, 7), rng.uniform(3, 6), rng.choice(["wood", "bandage", "cap_red"]), rng.uniform(-6, 6), z0=z)
            x += sx + 0.8
        else:
            cyl(P, x + 1.2, 9.6 + rng.uniform(-1.5, 1.5), 1.1, rng.uniform(2, 3.5), rng.choice(["glass", "steel", "brass"]), z0=z, lid="trash_metal")
            x += 3.2
# под нижней полкой — старая тряпка и банка, сужают лаз
blob(P, 4.0, 11.6, 1.1, "coat_dirty", rng, squash=0.5)
cyl(P, 20.0, 12.2, 0.9, 1.9, "glass", lid="trash_metal")
shelf = put(P, 40)

# ------------------------------------------------------------------ 5. котёл, слив, лампочка
P = Part("SM_Basement_Boiler", 8)
bcx, bcy = S.BOILER_C
cuboid(P, aabb((bcx - S.BOILER_R - 0.5, bcy - S.BOILER_R - 0.5, 0), (bcx + S.BOILER_R + 0.5, bcy + S.BOILER_R + 0.5, 1.2)), "char")
tube(P, [V((bcx, bcy, 1.2)), V((bcx, bcy, S.BOILER_H))], [S.BOILER_R, S.BOILER_R], 16, "trash_metal", col=True)
tube(P, [V((bcx, bcy, S.BOILER_H)), V((bcx, bcy, S.BOILER_H + 2.2))], [S.BOILER_R, S.BOILER_R * 0.55], 16, "trash_metal")
cuboid(P, aabb((bcx - S.BOILER_R - 0.2, bcy - 1.8, 4.0), (bcx - S.BOILER_R + 0.6, bcy + 1.8, 8.0)), "char", col=False)        # дверца топки
cuboid(P, aabb((bcx - S.BOILER_R - 0.35, bcy - 1.2, 5.2), (bcx - S.BOILER_R - 0.2, bcy + 1.2, 5.7)), "emissive", GLOW, col=False)   # щель с огнём
tube(P, [V((bcx, bcy, S.BOILER_H + 2)), V((bcx, bcy, S.CEIL))], [1.4, 1.4], 10, "trash_metal", caps=False)    # дымоход
tube(P, [V((bcx - 3, bcy + 3, 20)), V((bcx - 3, S.WALL_Y - 1.4, 20)), V((bcx - 3, S.WALL_Y - 1.4, 33.5)), V((S.BOILER_C[0] - 2, S.WALL_Y - 1.4, 33.5))],
     [0.9] * 4, 10, "copper", caps=False)
for z in (3.0, 9.5, 16.0):                                                            # манометр и вентиль
    cyl(P, bcx - S.BOILER_R - 0.2, bcy - 3.5, 0.6, 0.3, "brass", z0=z, sides=8, col=False)
# слив в полу (трап): тёмный круг и решётка, пол сплошной — это визуал
bx, by = S.BOSS_C
cyl(P, bx, by, 2.6, 0.03, "char", sides=16, col=False)
cyl(P, bx, by, 2.0, 0.06, "eye_black", sides=16, col=False)
for k in range(-3, 4):
    h = math.sqrt(2.0 ** 2 - (k * 0.55) ** 2)
    cuboid(P, aabb((bx + k * 0.55 - 0.1, by - h, 0.06), (bx + k * 0.55 + 0.1, by + h, 0.12)), "steel", col=False)
# лампочка над ареной на проводе
bulb = V((bx - 2, by + 1, 24.0))
tube(P, [bulb + V((0, 0, 1.4)), V((bx - 2, by + 1, S.CEIL - 0.3))], [0.12, 0.12], 5, "char", caps=False)
cyl(P, bulb.x, bulb.y, 0.45, 1.0, "brass", z0=bulb.z + 0.6, sides=8, col=False)
vs, fs_ = ico(P.mb, 1)
for v in vs:
    v.co = bulb + V((v.co.x * 0.85, v.co.y * 0.85, v.co.z * 1.0))
P.mb.register(vs, fs_, "plastic_yellow", "root", GLOW)
boiler = put(P, 35)

# ------------------------------------------------------------------ 1. safe zone: картонная коробка на боку
P = Part("SM_Basement_SafeZone", 9)
X0, X1, Y0, Y1, H, T = S.SAFE_X0, S.SAFE_X1, S.SAFE_Y0, S.SAFE_Y1, S.SAFE_H, S.SAFE_T
for lo, hi in (((X0, Y0, 0), (X1, Y1, T)),               # низ (бывший бок)
               ((X0, Y0, H - T), (X1, Y1, H)),           # верх
               ((X0, Y0, 0), (X0 + T, Y1, H)),           # дно коробки — к торцевой стене
               ((X0, Y0, 0), (X1, Y0 + T, H)),           # бока
               ((X0, Y1 - T, 0), (X1, Y1, H))):
    cuboid(P, aabb(lo, hi), "wood")
# клапаны раскрыты наружу: нижний лежит на полу, верхний и боковые отогнуты
slab(P, (X1, (Y0 + Y1) / 2, T / 2), (X1 + 3.0, (Y0 + Y1) / 2, T / 2), (0, 1, 0), Y1 - Y0, T, "wood_dry", col=False)
slab(P, (X1, (Y0 + Y1) / 2, H - T / 2), (X1 + 2.0, (Y0 + Y1) / 2, H + 2.2), (0, 1, 0), Y1 - Y0, T, "wood_dry")
slab(P, (X1, Y0 + T / 2, H / 2), (X1 + 1.6, Y0 - 2.4, H / 2), (0, 0, 1), H, T, "wood_dry")
slab(P, (X1, Y1 - T / 2, H / 2), (X1 + 1.0, Y1 + 0.2, H / 2), (0, 0, 1), H, T, "wood_dry")
# скотч крест-накрест на верхней грани и надпись-полоса
cuboid(P, aabb((X0, (Y0 + Y1) / 2 - 0.5, H), (X1, (Y0 + Y1) / 2 + 0.5, H + 0.03)), "tape", col=False)
cuboid(P, aabb((X0 + 1.0, Y0 - 0.03, 2.0), (X1 - 1.0, Y0, 3.0)), "cap_red", col=False)
# светодиод-«огарок» под потолком коробки
led = V((X0 + 2.0, (Y0 + Y1) / 2, H - T))
tube(P, [led, led - V((0, 0, 0.7))], [0.3, 0.0001], 8, "emissive", GLOW)
safe = put(P, 30)

# ------------------------------------------------------------------ паутина (двусторонняя, без коллизии)
P = Part("SM_Basement_Cobwebs", 10)
def web(a, b, c, sag=0.3):
    """Треугольный лоскут паутины между тремя точками, прогиб к центру."""
    a, b, c = V(a), V(b), V(c)
    m = (a + b + c) / 3 + V((0, 0, -sag))
    vs = [P.mb.bm.verts.new(p) for p in (a, b, c, m)]
    fs_ = [P.mb.bm.faces.new((vs[0], vs[1], vs[3])), P.mb.bm.faces.new((vs[1], vs[2], vs[3])), P.mb.bm.faces.new((vs[2], vs[0], vs[3]))]
    P.mb.register(vs, fs_, "wing", "root", TWO_SIDED)
W, C_ = S.WALL_Y, S.CEIL
for x in (S.X0, S.X1):                                                                 # углы стена-потолок
    sx = 1 if x == S.X0 else -1
    web((x, W, C_ - 3.5), (x + sx * 4, W, C_ - 2.6), (x, W - 4, C_ - 2.6), 0.4)
for x in S.POSTS_X:                                                                    # у стоек стеллажа, под нижней полкой
    web((x, S.RACK_Y1 - 0.3, S.SHELVES[0] - 0.4), (x, S.RACK_Y1 - 0.3, 1.2), (x + (1.8 if x < 20 else -1.8), S.RACK_Y1 - 0.3, S.SHELVES[0] - 0.4), 0.2)
web((S.POSTS_X[2], S.RACK_Y0 + 0.5, S.SHELVES[2] - 0.4), (S.POSTS_X[2], S.RACK_Y0 + 0.5, S.SHELVES[1] + 4.5), (S.POSTS_X[2] - 2.5, S.RACK_Y1 - 0.5, S.SHELVES[2] - 0.4), 0.3)
web((bcx - S.BOILER_R + 1, S.WALL_Y - 0.2, 27), (S.X1, S.WALL_Y - 0.2, 30), (S.X1, S.WALL_Y - 4, 32), 0.4)
cobwebs = finish(P)
export([cobwebs], "SM_Basement_Cobwebs")

# ------------------------------------------------------------------ невидимая граница перед коробками
P = Part("SM_Basement_Boundary", 11)
pts = aabb((S.X0, S.EDGE_Y - 0.4, 0), (S.X1, S.EDGE_Y, S.CEIL))
cuboid(P, pts, "grass_back", TWO_SIDED)
put(P)

# ------------------------------------------------------------------ расстановка для UE: см, Y Blender → −Y UE, yaw UE = −yaw Blender
def ue(p):
    return round(p.x * 100, 1), round(-p.y * 100, 1), round(p.z * 100, 1)

def look_yaw(frm, to):
    d = V(to) - V(frm)
    return round(math.degrees(math.atan2(-d.y, d.x)), 1)

rows = []
def row(label, kind, p, yaw=0.0, asset="", note=""):
    x, y, z = ue(V(p))
    rows.append(dict(Label=label, Kind=kind, Asset=asset, X=x, Y=y, Z=z, Yaw=yaw, Note=note))

MESHES = ["SM_Basement_Room", "SM_Basement_Ceiling", "SM_Basement_Junk", "SM_Basement_Boxes", "SM_Basement_Barricade",
          "SM_Basement_Tube", "SM_Basement_Shelf", "SM_Basement_Boiler", "SM_Basement_SafeZone", "SM_Basement_Cobwebs",
          "SM_Basement_Boundary"]
for name in MESHES:
    rows.append(dict(Label=name, Kind="StaticMesh", Asset=name, X=0, Y=0, Z=0, Yaw=0,
                     Note="Hidden in Game, коллизия BlockAll" if name == "SM_Basement_Boundary" else ""))
boss_c = V((S.BOSS_C[0], S.BOSS_C[1], 0))
ps = V((S.START[0], S.START[1], 0.95))
row("PlayerStart", "PlayerStart", ps, look_yaw(ps, (-30, 2, 0.95)), note="у коробки (safe zone), смотрит вдоль стены")
CYm = (S.SAFE_Y0 + S.SAFE_Y1) / 2
row("SafeZone_Workbench", "StaticMesh", (S.SAFE_X0 + 2.6, CYm, T), 90.0, "SM_Safe_Workbench", "верстак из Arena_Earth")
row("SafeZone_Light", "PointLight", led - V((0, 0, 1.0)), note="светодиод под «потолком» коробки: тёплый, радиус ~12 м")
row("SafeZone_Trigger", "TriggerBox", ((S.SAFE_X0 + S.SAFE_X1) / 2 + 1.0, CYm, 3.0), 0.0,
    note=f"зона безопасности: {(S.SAFE_X1 - S.SAFE_X0 + 2) * 100:.0f}x{(S.SAFE_Y1 - S.SAFE_Y0) * 100:.0f}x600 см (коробка и клапан перед ней)")
GROUND = [(-47.0, -2.0), (-34.0, -8.0), (-6.0, -4.0), (12.0, -9.0), (28.0, 0.0)]
for k, (x, y) in enumerate(GROUND):
    row(f"Spawn_Ground_{k + 1:02d}", "TargetPoint", (x, y, 0.3), look_yaw((x, y, 0), (x - 10, 4, 0)),
        note="мыши и крысы — по полу, бегут к игроку")
SPID = [((0.0, 9.6, 0.3), "под нижней полкой, в лазе"), ((27.0, 8.5, S2 + 0.3), "на второй полке, у лута"),
        ((-21.5, 6.0, 9.3), "на ящике завала, спрыгивает к выходу из втулки")]
for k, (p, note) in enumerate(SPID):
    row(f"Spawn_Spider_{k + 1:02d}", "TargetPoint", p, 180.0, note="паук: " + note)
for k, (x, y) in enumerate(((-44.0, 2.0), (-12.0, -6.0), (36.0, 2.0))):
    row(f"Spawn_Bat_{k + 1:02d}", "TargetPoint", (x, y, 33.0), 180.0, note="летучая мышь: висит под балкой, пикирует")
row("Loot_Shelf", "TargetPoint", (27.5, 11.0, S2 + 0.3), 180.0, note="награда за подъём по доске (лут / сундук)")
row("Spawn_Boss", "TargetPoint", (S.BOSS_C[0], S.BOSS_C[1], 0.3), 180.0, note="босс вылезает из слива в полу")
row("BossArena_Trigger", "TriggerBox", (S.BOSS_C[0], S.BOSS_C[1], 6.0), 0.0,
    note=f"арена босса: {2 * S.BOSS_R * 100:.0f}x{2 * S.BOSS_R * 100:.0f}x1200 см (угол у котла, слив в центре)")
row("Light_Bulb", "PointLight", bulb, note="голая лампочка над ареной: тёплая, сильная, тени")
row("Light_Window", "SpotLight", ((WX0 + WX1) / 2, S.WALL_Y - 1.0, (WZ0 + WZ1) / 2), note="луч из продуха на пол арены: холодный, объёмный")
row("Light_Furnace", "PointLight", (bcx - S.BOILER_R - 1.0, bcy, 5.5), note="огонь в щели топки: оранжевый, мерцание по желанию")
for k, (x, y, z) in enumerate(((-50.0, 2.0, 12.0), (-20.0, -2.0, 14.0), (10.0, -4.0, 16.0))):
    row(f"Light_Fill_{k + 1:02d}", "PointLight", (x, y, z), note="слабая холодная подсветка, чтобы в темноте читались силуэты")
with open(os.path.join(OUT, "ArenaBasement_Layout.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["Label", "Kind", "Asset", "X", "Y", "Z", "Yaw", "Note"])
    w.writeheader()
    w.writerows(rows)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Arena_Basement.blend"))
print(f"BASEMENT done: {len(rows)} строк расстановки")
