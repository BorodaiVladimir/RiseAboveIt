# Сборка улучшений оружия на верстаке (safe zone): blender.exe -b --factory-startup --python Weapons/build_assembly.py -- [Spear|Crossbow]
# Одна скелетная модель на оружие: база (кость base), каждое улучшение (upgN), каждый отрезок скотча
# (tapeN_KK) и рулончик скотча (tapeN_roll) — на своих костях. Спрятанная деталь = кость со scale 0.
# Анимации (30 fps), все играются с кадра 0, исход игра решает заранее:
#   A_<W>_Level0..3          — поза-уровень: улучшения 1..L стоят, остальные спрятаны (1 кадр)
#   A_<W>_UpgN_Assemble      — успех: прилёт, прижатие, намотка скотча с нарастающей дрожью, защёлк
#   A_<W>_UpgN_Crash1..3     — до точки срыва кадр в кадр как Assemble, потом развал: скотч рвётся,
#                              деталь и куски скотча разлетаются и падают на верстак
# Срывы: 1 — при прижатии, 2 — посреди намотки, 3 — в последний момент перед защёлком.
# Верстак — плоскость на уровне низа базы (BENCH_Z); оружие лежит как построено (ось −Y, верх +Z).
# Скелет общий с руками (SK_FP_Arms): root → weapon (поза покоя как у кости weapon рук) → кости оружия,
# в FBX они с префиксом wp.BONE_PREFIX (sp_base, xb_upg1, xb_string_l ...) и уменьшены в wp.WEAPON_SCALE раз;
# в .blend имена без префикса и концептный размер (превью ставят оружие с этим масштабом).
# Бой (только арбалет, сценарий в combat.py): у тетивы и болта свои кости (wp.MECH), в сборке они ходят
# вместе со своей деталью, а в бою — сами:
#   A_<W>_Fire_L0..3, A_<W>_Reload_L0..3 — выстрел и перезарядка при уровне L (остальные улучшения спрятаны)
import bpy, math, os, random, sys
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, HERE)
import lowpoly as lp
import weapon_kit as wk
import weapon_parts as wp
import rigkit
import combat

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
# Набор локации: -- --set Sewer [Spear|Crossbow]. Детали из Weapons/<Set>/<set>_parts.py (WEAPONS, по желанию
# ASSEMBLY и MATERIAL), имена SK_<W>_<Set>, A_<W>_<Set>_*, выгрузка в Weapons/<Set>/<W>/. Без --set — Земля, как было.
SET = None
if "--set" in args:
    i = args.index("--set")
    SET = args[i + 1]
    del args[i:i + 2]
KIT = wp
if SET:
    sys.path.insert(0, os.path.join(HERE, SET))
    KIT = __import__(f"{SET.lower()}_parts")
WEAPONS = args or list(KIT.WEAPONS)

def tag(weapon):
    return f"{weapon}_{SET}" if SET else weapon

def asm(weapon):
    return {**wp.ASSEMBLY[weapon], **getattr(KIT, "ASSEMBLY", {}).get(weapon, {})}

def out_dir(weapon):
    return os.path.join(HERE, SET, weapon) if SET else os.path.join(HERE, weapon)

FPS = 30
T_FLY, T_HOVER, T_PRESS = 22, 28, 36          # прилёт до кадра, зависание до, прижатие до
T_TAPE0, T_TAPE1 = 40, 80                      # рулончик едет по спирали
T_END = 94                                     # конец Assemble
CRASH_AT = {1: 33, 2: 58, 3: 79}               # кадр срыва для Crash1..3
SETTLE = 54                                    # кадров на разлёт и падение после срыва
G = 9.8
SEG_PER_TURN = 9
OUTLINE = 0.005

class BoneMB(lp.MeshBuilder):
    """MeshBuilder, где кость детали задаётся снаружи (функции деталей пишут «root»);
    подвижные части (keep — тетива, болт) остаются на своих костях."""
    force_bone = None
    keep = ()
    def register(self, verts, faces, sw, bone, mat=0):
        return super().register(verts, faces, sw, bone if bone in self.keep else (self.force_bone or bone), mat)

def ease_out(t):
    return 1 - (1 - t) ** 3

def ease_io(t):
    return t * t * (3 - 2 * t)

def clamp01(t):
    return min(max(t, 0.0), 1.0)

def tape_path(spec):
    start, axis, a, b, length, turns, up = spec
    u, v, w = wk.basis(axis, up)
    n = int(turns * SEG_PER_TURN)
    pts = [Vector(start) + w * (length * i / n) + u * (a * math.cos(2 * math.pi * turns * i / n))
           + v * (b * math.sin(2 * math.pi * turns * i / n)) for i in range(n + 1)]
    return pts, w

def build(weapon):
    lp.clear_scene()
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    mname, mimage = getattr(KIT, "MATERIAL", ("M_Palette_Toon", None))
    for m in [m for m in bpy.data.materials if m.name.startswith(mname)]:
        bpy.data.materials.remove(m)                            # иначе новый станет M_Palette_Toon.001 и слот в UE не найдётся
    mat = lp.palette_material(mname, toon=True)
    mb = BoneMB(seed=17)
    heads, extent, thin = {}, {}, {}
    bones = [("root", (0, 0, 0), (0, -0.1, 0), None, False), ("weapon", (0, 0, 0), (0, 0.1, 0), "root", False)]
    mech = wp.MECH.get(weapon, {})
    mb.keep = {b for specs in mech.values() for b, _, _ in specs}
    slaves = {}                                   # деталь → кости подвижных частей, которые ходят вместе с ней

    def add_mech(stage, owner):
        for b, head, tail in mech.get(stage, ()):
            bones.append((b, tuple(head), tuple(tail), "weapon", False))
            heads[b] = Vector(head)
            slaves.setdefault(owner, []).append(b)

    def add(bone, fn):
        n0 = len(mb.parts)
        mb.force_bone = bone
        fn(mb)
        pts = [v.co for p in mb.parts[n0:] for v in p]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return lo, hi

    parts = {stage: fn for stage, name, fn in KIT.WEAPONS[weapon]}
    lo, hi = add("base", parts[0])
    bench_z = lo.z
    heads["base"] = Vector((0, 0, 0))
    bones.append(("base", (0, 0, 0), (0, 0, 0.05), "weapon", False))
    add_mech(0, "base")
    tapes = {}
    for n, spec in asm(weapon).items():
        lo, hi = add(f"upg{n}", parts[n])
        c = (lo + hi) / 2
        heads[f"upg{n}"] = c
        size = hi - lo
        k = min(range(3), key=lambda i: size[i])          # самая тонкая сторона — на неё деталь ляжет
        thin[f"upg{n}"] = Vector([1.0 if i == k else 0.0 for i in range(3)])
        extent[f"upg{n}"] = size[k] / 2 + 0.008
        bones.append((f"upg{n}", tuple(c), tuple(c + Vector((0, 0, 0.05))), "weapon", False))
        add_mech(n, f"upg{n}")
        pts, w = tape_path(spec["tape"])
        segs = []
        for k in range(len(pts) - 1):                 # скотч — плоская лента из отрезков, отрезок = кость
            name = f"tape{n}_{k:02d}"
            mb.force_bone = name
            d = pts[k + 1] - pts[k]
            mb.box(pts[k] - d * 0.08, d, w, d.length * 1.16, 0.013, 0.0028, sw="tape", bone=name)
            heads[name] = pts[k].copy()
            extent[name] = 0.006
            rad = pts[k] - Vector(spec["tape"][0])
            thin[name] = (rad - w * rad.dot(w)).normalized()
            bones.append((name, tuple(pts[k]), tuple(pts[k] + d.normalized() * 0.03), "weapon", False))
            segs.append(name)
        roll = f"tape{n}_roll"                       # рулончик скотча: катушка с дыркой
        mb.force_bone = roll
        r0 = pts[0] + (pts[0] - (Vector(spec["tape"][0]))).normalized() * 0.04
        wk.ring(mb, r0, w, 0.03, 0.03, 0.012, "tape", roll, up=(0, 0, 1), seg=12, sides=6)
        heads[roll] = r0
        extent[roll] = 0.014
        thin[roll] = w.copy()
        bones.append((roll, tuple(r0), tuple(r0 + Vector((0, 0, 0.05))), "weapon", False))
        tapes[n] = dict(pts=pts, axis=w, segs=segs, roll=roll, center=Vector(spec["tape"][0]))
    mb.force_bone = None
    obj = mb.finish(f"SK_{tag(weapon)}", [mat], smooth_angle=35)
    lp.toonify(obj)
    if mimage:                                                  # своя палитра локации (те же ячейки, другие цвета);
        tex = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")   # после toonify — он ставит общую
        tex.image = bpy.data.images.load(os.path.join(HERE, SET, mimage))
    arm = lp.build_armature(f"SKEL_{tag(weapon)}", bones)
    lp.bind_rigid(mb, arm)
    wgt = obj.vertex_groups.new(name="outline_w")              # скотчу контур тоньше
    tape_bones = {i for i, b in enumerate(mb.bones) if b.startswith("tape")}
    for vi, bi in enumerate(mb.vert_bone):
        wgt.add([vi], 0.35 if bi in tape_bones else 1.0, "REPLACE")
    mod = lp.add_outline(obj, OUTLINE)
    mod.vertex_group, mod.thickness_vertex_group = "outline_w", 0.0
    obj.modifiers.move(len(obj.modifiers) - 1, 0)           # контур до скелета, как в UE: спрятанное не оставляет точек
    return dict(obj=obj, arm=arm, heads=heads, extent=extent, thin=thin, tapes=tapes, bench_z=bench_z,
                levels=sorted(asm(weapon)), slaves=slaves)

# ---------------------------------------------------------------- ключи
class Keys:
    """Ключи по желаемому смещению/повороту (вокруг головы кости)/масштабу в пространстве арматуры.
    Все кости — дети weapon, root и weapon не двигаются, поэтому basis = rest⁻¹ · desired."""
    def __init__(self, W, name):
        self.arm, self.W = W["arm"], W
        self.rest = {b.name: b.matrix_local.copy() for b in self.arm.data.bones}
        old = bpy.data.actions.get(name)
        if old:
            bpy.data.actions.remove(old)
        self.act = bpy.data.actions.new(name)
        self.act.use_fake_user = True
        self.arm.animation_data_create()
        self.arm.animation_data.action = self.act
        self.last = {}
        for p in self.arm.pose.bones:
            p.rotation_mode = "QUATERNION"

    def key(self, bone, f, off=(0, 0, 0), rot=None, s=1.0, pivot=None):
        """Подвижные части детали (W["slaves"]) получают то же движение — как одно целое с ней."""
        h = self.W["heads"].get(bone, Vector()) if pivot is None else Vector(pivot)
        R = (rot or Quaternion()).to_matrix().to_4x4()
        D = Matrix.Translation(h + Vector(off)) @ R @ Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation(-h)
        for b in [bone] + self.W["slaves"].get(bone, []):
            self._apply(b, D, f)

    def _apply(self, bone, D, f):
        M0 = self.rest[bone]
        loc, q, sc = (M0.inverted() @ D @ M0).decompose()
        prev = self.last.get(bone)
        if prev is not None and prev.dot(q) < 0:
            q.negate()
        self.last[bone] = q.copy()
        p = self.arm.pose.bones[bone]
        p.location, p.rotation_quaternion, p.scale = loc, q, (max(sc.x, 1e-4),) * 3
        for path in ("location", "rotation_quaternion", "scale"):
            p.keyframe_insert(path, frame=f)

def noise(t, seed):
    return (math.sin(t * 2.7 + seed * 1.3) * 0.5 + math.sin(t * 5.3 + seed * 2.1) * 0.3
            + math.sin(t * 11.9 + seed * 0.7) * 0.2)

def static_level(K, W, f, level, skip=None):
    """Улучшения 1..level собраны, остальные спрятаны; skip — анимируемое улучшение."""
    for n in W["levels"]:
        if n == skip:
            continue
        s = 1.0 if n <= level else 0.0
        K.key(f"upg{n}", f, s=s)
        for b in W["tapes"][n]["segs"]:
            K.key(b, f, s=s)
        K.key(W["tapes"][n]["roll"], f, s=0.0)
    K.key("root", f)

def assemble_pose(W, n, spec, f, rnd_rot):
    """Поза анимируемого улучшения n на кадре f по сценарию Assemble: {кость: (off, rot, s)}."""
    pose = {}
    fly, pre = Vector(spec["fly"]), Vector(spec["pre"])
    # деталь
    if f <= T_FLY:
        t = ease_out(f / T_FLY)
        off = (fly + pre * 0).lerp(pre, t)
        rot = rnd_rot.slerp(Quaternion(), t)
        s = 0.25 + 0.75 * ease_out(clamp01(f / 7))
    elif f <= T_HOVER:
        t = (f - T_FLY) / (T_HOVER - T_FLY)
        off, rot, s = pre + Vector((0, 0, 0.012 * math.sin(t * math.pi))), Quaternion(), 1.0
    elif f <= T_PRESS:
        t = (f - T_HOVER) / (T_PRESS - T_HOVER)
        k = ease_io(t)
        over = 0.12 * math.sin(clamp01((t - 0.6) / 0.4) * math.pi)    # перелёт и отскок при прижатии
        off, rot, s = pre * (1 - k) - pre * over, Quaternion(), 1.0
    else:
        off, rot, s = Vector(), Quaternion(), 1.0
    # дрожь: нарастает во время намотки — саспенс
    ten = clamp01((f - T_TAPE0) / (T_TAPE1 - T_TAPE0)) ** 1.6 if f < T_END - 8 else 0.0
    if ten:
        j = Vector((noise(f, 1), noise(f, 2), noise(f, 3))) * 0.007 * ten
        off = off + j
        rot = Quaternion(Vector((noise(f, 4), noise(f, 5), noise(f, 6))).normalized(), math.radians(2.5) * ten) @ rot
    # защёлк: короткий «поп» масштаба
    if T_END - 8 <= f <= T_END:
        s = 1 + 0.07 * math.sin((f - (T_END - 8)) / 8 * math.pi)
    pose[f"upg{n}"] = (off, rot, s)
    # скотч
    T = W["tapes"][n]
    nseg = len(T["segs"])
    tt = clamp01((f - T_TAPE0) / (T_TAPE1 - T_TAPE0))
    lay = ease_io(tt) * nseg
    for k, b in enumerate(T["segs"]):
        sk = clamp01(lay - k)
        jj = Vector((noise(f, 10 + k), noise(f, 20 + k), noise(f, 30 + k))) * 0.004 * ten
        pose[b] = (jj, Quaternion(), sk)
    # рулончик: появляется, едет по спирали, крутится, в конце отскакивает
    pts = T["pts"]
    if T_TAPE0 - 4 <= f <= T_END - 4:
        i = min(int(lay), nseg - 1)
        p = pts[i].lerp(pts[i + 1], lay - i)
        outward = (p - T["center"] - T["axis"] * (p - T["center"]).dot(T["axis"])).normalized()
        pos = p + outward * 0.04
        if f > T_TAPE1:                                   # обрыв ленты — рулончик отлетает
            u = (f - T_TAPE1) / (T_END - 4 - T_TAPE1)
            pos = pos + outward * 0.3 * u + Vector((0, 0, 0.25)) * math.sin(u * math.pi * 0.8)
        spin = Quaternion(T["axis"], -lay * 1.4)
        sr = ease_out(clamp01((f - (T_TAPE0 - 4)) / 5)) * (1 - clamp01((f - (T_END - 9)) / 5))
        pose[T["roll"]] = (pos - W["heads"][T["roll"]], spin, sr)
    else:
        pose[T["roll"]] = (Vector(), Quaternion(), 0.0)
    return pose

def simulate(W, items, f0, frames, seed):
    """Разлёт: items = {кость: (off, rot, s)} на кадре срыва → список поз по кадрам после срыва."""
    rnd = random.Random(seed)
    bench = W["bench_z"]
    state = {}
    for b, (off, rot, s) in items.items():
        if s < 0.05:
            continue
        h = W["heads"][b]
        outward = Vector((h.x + rnd.uniform(-0.3, 0.3), rnd.uniform(-0.4, 0.4), 0))
        outward = outward.normalized() if outward.length > 1e-4 else Vector((1, 0, 0))
        big = b.startswith("upg")
        v = outward * rnd.uniform(0.7, 1.1) * (1.0 if big else 1.3) + Vector((0, 0, rnd.uniform(1.6, 2.3) * (0.85 if big else 1.0)))
        w = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized() * rnd.uniform(7, 14) * (0.7 if big else 1.4)
        state[b] = dict(off=Vector(off), rot=rot.copy(), s=s, v=v, w=w, r=W["extent"][b], thin=W["thin"][b])
    out = []
    dt = 1 / FPS / 4
    for i in range(frames):
        for _ in range(4):
            for b, st in state.items():
                st["v"].z -= G * dt
                st["off"] += st["v"] * dt
                if st["w"].length > 1e-3:
                    st["rot"] = Quaternion(st["w"].normalized(), st["w"].length * dt) @ st["rot"]
                floor = bench + st["r"] - W["heads"][b].z
                if st["off"].z < floor:
                    st["off"].z = floor
                    if st["v"].z < 0:
                        st["v"].z = -st["v"].z * 0.32
                    st["v"].x *= 0.55
                    st["v"].y *= 0.55
                    st["w"] *= 0.5
                    ta = st["rot"] @ st["thin"]                # на верстаке заваливается плашмя
                    up = Vector((0, 0, 1 if ta.z >= 0 else -1))
                    st["rot"] = Quaternion().slerp(ta.rotation_difference(up), 0.2) @ st["rot"]
        out.append({b: (st["off"].copy(), st["rot"].copy(), st["s"]) for b, st in state.items()})
    return out

def anim_assemble(W, weapon, n, crash=None):
    spec = asm(weapon)[n]
    rnd = random.Random(n * 7 + 1)
    rnd_rot = Quaternion(Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized(), 1.9)
    name = f"A_{tag(weapon)}_Upg{n}_" + ("Assemble" if crash is None else f"Crash{crash}")
    K = Keys(W, name)
    end = T_END if crash is None else CRASH_AT[crash] + 4 + SETTLE
    burst = None if crash is None else CRASH_AT[crash] + 4
    sim = None
    for f in range(end + 1):
        static_level(K, W, f, n - 1, skip=n)
        if burst is None or f < burst:
            pose = assemble_pose(W, n, spec, min(f, T_END), rnd_rot)
            if burst is not None and f >= burst - 4:            # перед срывом — резкая сильная тряска
                k = (f - (burst - 4)) / 4
                for b, (off, rot, s) in list(pose.items()):
                    hb = sum(map(ord, b))                     # hash() строк в Python меняется от запуска к запуску
                    j = Vector((noise(f * 3, hb % 97), noise(f * 3, hb % 89), noise(f * 3, hb % 83)))
                    pose[b] = (off + j * 0.02 * k, rot, s)
            base_off, base_rot = Vector(), Quaternion()
        else:
            if sim is None:
                start = assemble_pose(W, n, spec, burst - 1, rnd_rot)
                sim = simulate(W, start, burst, end - burst + 1, seed=n * 31 + crash)
                hidden = {b: v for b, v in start.items() if v[2] < 0.05}
            i = f - burst
            pose = dict(sim[i])
            pose.update(hidden)
            kick = math.exp(-i / 4) * math.sin(i * 1.3)           # база вздрагивает от взрыва
            base_off, base_rot = Vector((0, 0, 0.02 * kick)), Quaternion(Vector((1, 0, 0)), math.radians(2.5 * kick))
        for b, (off, rot, s) in pose.items():
            K.key(b, f, off, rot, s)
        K.key("base", f, base_off, base_rot)
    return name, end

def anim_level(W, weapon, level):
    name = f"A_{tag(weapon)}_Level{level}"
    K = Keys(W, name)
    for f in (0, 1):
        static_level(K, W, f, level)
        K.key("base", f)
    return name, 1

def anim_combat(W, weapon, kind, level):
    """Выстрел или перезарядка арбалета при уровне level: тетива (и вторая на ур. 3) и болт по combat.py."""
    name = f"A_{tag(weapon)}_{kind}_L{level}"
    K = Keys(W, name)
    length = combat.FIRE_LEN if kind == "Fire" else combat.RELOAD_LEN
    for f in range(length + 1):
        static_level(K, W, f, level)
        K.key("base", f)
        cock = combat.cock_fire(f) if kind == "Fire" else (combat.cock_reload(f) if f < combat.R_COCKED else 1.0)
        if kind == "Reload" and f < combat.R_GRAB:
            cock = 0.0
        for side in ("l", "r"):
            tip, q, sc = combat.string_pose(side, cock)
            K.key(f"string_{side}", f, rot=q, s=sc, pivot=tip)
            if level >= 3:
                tip, q, sc = combat.string_pose(side, cock, second=True)
                K.key(f"string2_{side}", f, rot=q, s=sc, pivot=tip)
        if kind == "Fire":
            off, q, sb = Vector(), Quaternion(), (1.0 if f < combat.FIRE_RELEASE else 0.0)
        else:
            off, q, sb = combat.bolt_reload(f)
        K.key("bolt", f, off, q, sb)
    return name, length

def channelbag_fcurves(act):
    for layer in act.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield cb

def prefix_bones(arm, prefix):
    """Имена костей оружия → с префиксом (кроме root и weapon, общих с руками): кости, группы вершин и
    пути F-кривых во всех анимациях (Blender сам правит только назначенную, поэтому — по точному имени)."""
    names = {b.name: prefix + b.name for b in arm.data.bones if b.name not in ("root", "weapon")}
    for old, new in names.items():
        arm.data.bones[old].name = new                   # группы вершин меша переименовывает сам Blender
    quoted = {f'pose.bones["{o}"]': f'pose.bones["{n}"]' for o, n in names.items()}
    for act in bpy.data.actions:
        for cb in channelbag_fcurves(act):
            for fc in cb.fcurves:
                head, sep, tail = fc.data_path.partition("].")
                if sep and head + "]" in quoted:
                    fc.data_path = quoted[head + "]"] + "." + tail
            for g in cb.groups:
                if g.name in names:
                    g.name = names[g.name]

def scale_rig(arm, obj, k):
    """Равномерный масштаб k вокруг начала координат: головы/хвосты костей покоя, вершины меша и сдвиги
    в ключах (location в осях кости покоя — масштабируется так же). Повороты и scale-ключи не меняются.
    root и weapon стоят в начале координат и общие с руками — их не трогаем."""
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for b in arm.data.edit_bones:
        if b.name not in ("root", "weapon"):
            b.head, b.tail = b.head * k, b.tail * k
    bpy.ops.object.mode_set(mode="OBJECT")
    for v in obj.data.vertices:
        v.co = v.co * k
    for act in bpy.data.actions:
        for cb in channelbag_fcurves(act):
            for fc in cb.fcurves:
                if fc.data_path.endswith(".location"):
                    for kp in fc.keyframe_points:
                        kp.co.y *= k
                        kp.handle_left.y *= k
                        kp.handle_right.y *= k

def export(W, weapon, outdir):
    os.makedirs(outdir, exist_ok=True)
    scene = bpy.context.scene
    arm, obj = W["arm"], W["obj"]
    prefix_bones(arm, wp.BONE_PREFIX[weapon])
    scale_rig(arm, obj, wp.WEAPON_SCALE[weapon])            # в .blend оружие остаётся в концептном размере
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = arm
    arm.animation_data.action = bpy.data.actions[f"A_{tag(weapon)}_Level0"]
    scene.frame_set(0)
    bpy.ops.export_scene.fbx(filepath=os.path.join(outdir, f"SK_{tag(weapon)}.fbx"), use_selection=True,
                             object_types={"ARMATURE", "MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             add_leaf_bones=False, use_armature_deform_only=True, bake_anim=False,
                             mesh_smooth_type="FACE", use_mesh_modifiers=True)
    for act in [a for a in bpy.data.actions if a.name.startswith(f"A_{tag(weapon)}_")]:
        arm.animation_data.action = act
        rigkit.export_anim(scene, arm, obj.name, os.path.join(outdir, act.name + ".fbx"), int(act.frame_range[1]))

for weapon in WEAPONS:
    W = build(weapon)
    names = [anim_level(W, weapon, L) for L in [0] + W["levels"]]
    for n in W["levels"]:
        names.append(anim_assemble(W, weapon, n))
        for c in CRASH_AT:
            names.append(anim_assemble(W, weapon, n, crash=c))
    if wp.MECH.get(weapon):
        for kind in ("Fire", "Reload"):
            for L in [0] + W["levels"]:
                names.append(anim_combat(W, weapon, kind, L))
    tris = sum(len(p.vertices) - 2 for p in W["obj"].data.polygons)
    print(f"ASSEMBLY {weapon}: tris={tris} (без контура), костей {len(W['arm'].data.bones)}, анимаций {len(names)}")
    for nm, end in names:
        print(f"ASSEMBLY   {nm}: {end + 1} кадров")
    bpy.context.scene.name = tag(weapon)
    W["arm"].animation_data.action = bpy.data.actions[f"A_{tag(weapon)}_Level0"]
    path = out_dir(weapon)
    os.makedirs(path, exist_ok=True)
    if SET:
        bpy.ops.file.pack_all()                                   # .blend самодостаточный (палитра внутри)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(path, f"{tag(weapon)}.blend" if SET else f"{weapon}_Assembly.blend"))
    export(W, weapon, path)
print("ASSEMBLY: done")
