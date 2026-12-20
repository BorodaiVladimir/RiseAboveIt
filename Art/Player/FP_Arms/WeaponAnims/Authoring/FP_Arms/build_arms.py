# Руки игрока от первого лица для Rise Above It!
# Запуск: blender.exe -b --factory-startup --python build_arms.py
# Начало координат — камера (глаза). Смотрят в -Y, вверх +Z, метры. Левая рука — +X.
# Учёный в лабораторном халате: рукава закатаны до середины предплечья. Два ровных цвета (халат и кожа),
# гладкое затенение — чтобы руки не выглядели собранными из разноцветных кусков.
# Имена костей как у манекена UE (clavicle_l, upperarm_l, lowerarm_l, hand_l, index_01_l ...),
# чтобы при желании ретаргетить анимации шаблона через IK Retargeter.
# ik_hand_l/r — служебные (недеформирующие) кости-цели для IK, в FBX не попадают.
# weapon — кость-держатель оружия (см. ниже), в FBX попадает.
import bpy, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
import lowpoly as lp

lp.clear_scene()
mb = lp.MeshBuilder(seed=3)
mat = lp.palette_material("M_FP_Arms")

FINGERS = [  # имя, смещение по ширине ладони, длина, полуширина
    ("index", 0.029, 0.085, 0.0105),
    ("middle", 0.0095, 0.094, 0.011),
    ("ring", -0.0105, 0.088, 0.0103),
    ("pinky", -0.029, 0.068, 0.0088),
]
SPLIT = (0.45, 0.32, 0.23)
PALM_LEN, PALM_W, PALM_H = 0.095, 0.042, 0.016
HAND_SCALE = 1.18   # кисть целиком (ладонь, пальцы, кости) масштабируется вокруг запястья

def side_frame(s):
    """Опорные точки и оси кисти для стороны s (+1 левая, -1 правая)."""
    P = dict(clav=Vector((s * 0.04, 0.12, -0.2)), shoulder=Vector((s * 0.19, 0.1, -0.25)),
             elbow=Vector((s * 0.26, -0.18, -0.42)), wrist=Vector((s * 0.19, -0.42, -0.2)))
    fd = (P["wrist"] - P["elbow"]).normalized()
    f = (fd + Vector((0, -0.35, -0.15))).normalized()          # кисть чуть загнута вперёд
    n = Vector((-s, 0, -0.3))                                   # ладонь смотрит к центру и чуть вниз
    n = (n - f * n.dot(f)).normalized()
    t = f.cross(n)
    if t.z < 0:
        t = -t                                                  # t — сторона большого пальца, вверх
    P.update(fd=fd, f=f, n=n, t=t)
    return P

# weapon — кость оружия: SK_Spear / SK_Crossbow крепятся к ней без смещения (их начало = хват ведущей руки).
# В покое совпадает с осями арматуры (голова в камере, хвост по +Y, roll 0), без вершин.
BONES = [("root", (0, 0, 0), (0, -0.1, 0), None, False), ("weapon", (0, 0, 0), (0, 0.1, 0), "root", False)]
FRAMES = {}
for side, s in (("l", 1), ("r", -1)):
    P = side_frame(s)
    FRAMES[side] = P
    sh, el, wr, fd, f, n, t = P["shoulder"], P["elbow"], P["wrist"], P["fd"], P["f"], P["n"], P["t"]
    up_d = (el - sh).normalized()
    fl = (wr - el).length

    # плечо — рукав халата, заходит за локоть, чтобы закрыть стык
    mb.tube([sh - up_d * 0.02, sh.lerp(el, 0.5), el + up_d * 0.03], [0.066, 0.062, 0.058], 8, "coat", f"upperarm_{side}")
    # предплечье: рукав → закатанная манжета → кожа
    mb.tube([el - fd * 0.03, el + fd * 0.12], [0.058, 0.054], 8, "coat", f"lowerarm_{side}")
    mb.tube([el + fd * 0.11, el + fd * 0.135, el + fd * 0.165], [0.06, 0.068, 0.062], 8, "coat", f"lowerarm_{side}")
    # кожа предплечья и ладонь — одна непрерывная поверхность: от круглого сечения предплечья
    # к плоскому овалу запястья и дальше в ладонь. Сечения у запястья поделены между костями
    # предплечья и кисти, поэтому сустав гнётся плавно, без шва и пересечений.
    H = HAND_SCALE
    def align(u, v):                                 # все сечения обходятся в одну сторону, иначе труба перекрутится
        return (u, v) if v.dot(n) >= 0 else (u, -v)
    fu = (t - fd * t.dot(fd)).normalized()
    fu, fv = align(fu, fd.cross(fu))
    fb = (fd + f).normalized()                       # сечение запястья — по биссектрисе изгиба
    bu = (t - fb * t.dot(fb)).normalized()
    bu, bv = align(bu, fb.cross(bu))
    k85, k96 = 1 + (H - 1) * 0.25, 1 + (H - 1) * 0.6         # к запястью предплечье расширяется под кисть
    palm = lambda d, a, b: (wr + f * (d * H), t, n, a * H, b * H)   # сечения ладони сразу в масштабе кисти
    LA, HD = f"lowerarm_{side}", f"hand_{side}"
    mb.loft([(el + fd * 0.15, fu, fv, 0.043, 0.043),
             (el + fd * (fl * 0.55), fu, fv, 0.04, 0.035),
             (el + fd * (fl * 0.85), fu, fv, 0.037 * k85, 0.025 * k85),
             (el + fd * (fl * 0.96), fu, fv, 0.036 * k96, 0.022 * k96),
             (wr + fb * 0.004 * H, bu, bv, 0.034 * H, 0.0195 * H),
             palm(0.012, 0.0345, 0.019),
             palm(0.045, 0.04, 0.0188),
             palm(0.07, 0.042, 0.0175),
             palm(PALM_LEN, 0.043, 0.0155)], 12, "skin", LA,
            ring_weights=[None, None, None, {LA: 0.85, HD: 0.15}, {LA: 0.5, HD: 0.5},
                          {LA: 0.15, HD: 0.85}, {HD: 1.0}, {HD: 1.0}, {HD: 1.0}])
    hand_parts, hand_bones = len(mb.parts), len(BONES)

    knuckles = wr + f * PALM_LEN
    for name, off, length, w in FINGERS:
        p = knuckles + t * off + n * 0.003
        parent = f"hand_{side}"
        for i, part in enumerate(SPLIT):
            seg = length * part
            bname = f"{name}_{i + 1:02d}_{side}"
            ww = w * (1 - 0.08 * i)
            mb.box(p - f * 0.004, f, t, seg + 0.004, ww, ww * 0.9, ww * 0.93, ww * 0.85,
                   sw="skin", bone=bname, bevel=ww * 0.35)
            BONES.append((bname, tuple(p), tuple(p + f * seg), parent, i > 0))
            parent = bname
            p = p + f * seg

    # большой палец: от основания ладони вперёд, к ладони и в сторону
    ft = (f * 0.8 + t * 0.4 + n * 0.35).normalized()
    tt = ft.cross(n).normalized()
    tv = ft.cross(tt)
    p = wr + f * 0.024 + t * 0.017 + n * 0.002         # точка вращения утоплена в ладонь
    parent = f"hand_{side}"
    for i, (seg, ww) in enumerate(((0.042, 0.0135), (0.03, 0.0118), (0.025, 0.0105))):
        bname = f"thumb_{i + 1:02d}_{side}"
        if i == 0:                                      # пястная часть — плавный конус из ладони
            # широкое основание начинается в точке вращения внутри ладони: палец вырастает из неё
            # без бортика и при сгибании не выворачивается наружу
            mb.loft([(p, tt, tv, 0.0135, 0.0095), (p + ft * 0.02, tt, tv, 0.0148, 0.0122),
                     (p + ft * 0.032, tt, tv, 0.0142, 0.0124),
                     (p + ft * (seg + 0.003), tt, tv, ww, ww * 0.92)], 8, "skin", bname)
        else:
            mb.box(p - ft * 0.004, ft, tt, seg + 0.004, ww, ww * 0.9, ww * 0.92, ww * 0.85,
                   sw="skin", bone=bname, bevel=ww * 0.35)
        BONES.append((bname, tuple(p), tuple(p + ft * seg), parent, i > 0))
        parent = bname
        p = p + ft * seg
    P["ft"] = ft

    # масштаб кисти вокруг запястья: вершины ладони/пальцев и головы/хвосты их костей
    S = lambda x: tuple(wr + (Vector(x) - wr) * H)
    for verts in mb.parts[hand_parts:]:
        for v in verts:
            v.co = Vector(S(v.co))
    BONES[hand_bones:] = [(b, S(h), S(tl), par, c) for b, h, tl, par, c in BONES[hand_bones:]]

    hand_tail = Vector(S(wr + f * PALM_LEN))
    BONES[1:1] = [  # плечевой пояс и рука — до пальцев, чтобы родители шли раньше детей
        (f"clavicle_{side}", tuple(P["clav"]), tuple(sh), "root", False),
        (f"upperarm_{side}", tuple(sh), tuple(el), f"clavicle_{side}", True),
        (f"lowerarm_{side}", tuple(el), tuple(wr), f"upperarm_{side}", True),
        (f"hand_{side}", tuple(wr), tuple(hand_tail), f"lowerarm_{side}", True),
        (f"ik_hand_{side}", tuple(wr), tuple(hand_tail), "root", False),
    ]

obj = mb.finish("SK_FP_Arms", [mat], uv_mode="flat", smooth_angle=80)
arm = lp.build_armature("SKEL_FP_Arms", BONES)
lp.bind_rigid(mb, arm)

# служебные IK-кости не деформируют и не экспортируются
for side in ("l", "r"):
    arm.data.bones[f"ik_hand_{side}"].use_deform = False
    pb = arm.pose.bones
    ik = pb[f"lowerarm_{side}"].constraints.new("IK")
    ik.target, ik.subtarget, ik.chain_count, ik.use_tail = arm, f"ik_hand_{side}", 2, True
    cr = pb[f"hand_{side}"].constraints.new("COPY_ROTATION")
    cr.target, cr.subtarget = arm, f"ik_hand_{side}"

# оси кистей сохраняем в сцене — их читает скрипт анимаций
for side, P in FRAMES.items():
    for key in ("f", "n", "t", "ft", "fd"):
        arm[f"{key}_{side}"] = list(P[key])

lp.report(obj, arm)
lp.export_mesh(arm, obj, os.path.join(HERE, "SK_FP_Arms.fbx"))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "FP_Arms.blend"))
print("MOB: done")
