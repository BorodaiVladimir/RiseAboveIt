# Динамичные атаки копья и арбалета (задача #21: «не динамичные, не дотягиваются до врагов»):
#   blender.exe -b FP_Arms.blend --python anim_attacks.py [-- имя_клипа ...]
# Заменяет A_FP_Spear_Thrust, A_FP_Spear_Swing, A_FP_Crossbow_Fire. Длины и кадры урона прежние
# (укол 20 / урон 7, мах 24 / урон 9, выстрел 16 / спуск 1) — монтажи и тайминги урона в игре не сдвигаются.
# Вынос даёт техника, а не выпад: задняя рука толкает, древко скользит в передней, остриё доворачивает в прицел.
# Кость root (корпус) подаётся не больше 7 см — камера это голова, большой выпад показывает обрубки плеч
# (первая версия с выпадом 0.34 м отклонена, проверка — check_stumps.py). Резкий разгон, перелёт, отдача, возврат.
import bpy, math, os, sys
from mathutils import Matrix, Vector, Quaternion

HERE = os.path.dirname(bpy.data.filepath)
WANT = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.argv = [a for a in sys.argv if a != "--"][:1] + ["--", "__none__"]
exec(open(os.path.join(HERE, "anim_weapons.py"), encoding="utf-8").read())

def snap(u):                     # резкий разгон в конце (удар)
    return u ** 2.2

def curve(keys, f, shapes=None):
    """keys: [(кадр, (значения...))]; shapes: {индекс отрезка: функция u → u} (по умолчанию ease)."""
    for i, ((f0, a), (f1, b)) in enumerate(zip(keys, keys[1:])):
        if f0 <= f <= f1:
            u = (f - f0) / (f1 - f0)
            u = (shapes or {}).get(i, ease)(u)
            return tuple(x + (y - x) * u for x, y in zip(a, b))
    return keys[-1][1] if f > keys[-1][0] else keys[0][1]

def body(f, Wm, holds, clav, root_t, root_r):
    """Поза рук + выпад корпусом: root сдвинут на root_t и повёрнут на root_r (pitch, yaw, roll) вокруг камеры."""
    d = pose(f, Wm, holds, clav)
    Mr = Matrix.Translation(root_t) @ rigkit.rot(*root_r)
    for side in TARGETS[f]:                      # check_reach меряет в осях арматуры — цели тоже переносим
        p, palm = TARGETS[f][side]
        TARGETS[f][side] = (Mr @ p, palm)
    d["root"] = (tuple(root_t), tuple(root_r))
    return d

# ---------------------------------------------------------------- копьё: общее
# Удары строятся от острия (замеры — analyze_attacks.py): укол идёт строго вдоль древка и попадает в прицел,
# мах — дугой вокруг корпуса и ребром лезвия вперёд.
TIP_W = Vector((0.013, -1.64, 0.015)) * SP_K     # остриё в пространстве оружия (уровень 3; у всех уровней на оси древка)
BLADE_N_W = Vector((0, 0, 1))                    # лезвие — пластина в плоскости XY оружия, нормаль — Z

def body_m(f, Wm, holds, clav, Mroot):
    """Поза рук + корпус: root (родитель плеч, IK-кистей и оружия) ставится матрицей Mroot (пространство камеры)."""
    d = pose(f, Wm, holds, clav)
    for side in TARGETS[f]:                      # check_reach меряет в осях арматуры — цели тоже переносим
        p, palm = TARGETS[f][side]
        TARGETS[f][side] = (Mroot @ p, palm)
    d["root"] = (tuple(Mroot.translation), Mroot.to_3x3().to_4x4())   # голова root — в начале координат
    return d

def screen(p):
    """Точка камеры → экран (−1…1 по ширине и высоте кадра FOV 90°, 16:9), x вправо, y вверх."""
    return Vector((-p.x / -p.y, p.z / -p.y / (9 / 16)))

# ---------------------------------------------------------------- копьё: укол
ROLL_R = 10.0                                # кулак задней руки проворачивается на толчке (подбор по запястью: 30–55° в норме)

# поднятое к груди копьё по-другому ложится в задний кулак: древко идёт по ладони наискосок сильнее (ψ) и кулак
# чуть проворачивается вокруг древка — подбор по запястью (без этого правая x1.33, с ним x0.90)
ROLL_AIM = 20.0
PSI_AIM = -45.0

def spear_thrust():
    """Укол (22.12, v4 — «в центр экрана»): на замахе копьё поднимается к груди и ложится почти вдоль взгляда,
    отходит назад по своей оси; удар — только ход вдоль древка с разгоном. Ось подобрана так, что движение
    сходится в прицел (точка схода оси — у центра кадра), а остриё на кадре урона — у самого прицела.
    Перелёт, отход по той же оси, потом возврат в стойку. Задняя рука толкает (кулак пронирует), древко
    скользит в передней. Корпус подаётся ≤ 8 см (обрубки плеч не в кадре — check_stumps.py)."""
    HIT = 7
    SHOULDER_R = Vector((-0.19, 0.1, -0.25))
    # ход копья по оси (м): замах → разгон → удар → перелёт → отход → стойка
    SLIDE = [(0, (0.0,)), (4, (-0.12,)), (HIT, (0.40,)), (8, (0.45,)), (12, (0.22,)), (20, (0.0,))]
    AIM = [(0, (0.0,)), (4, (1.0,)), (11, (1.0,)), (20, (0.0,))]                  # доля выхода на линию удара
    BODY = [(0, (0.0, 0.0)), (4, (-0.02, 0.005)), (HIT, (0.07, -0.02)), (8, (0.08, -0.025)), (12, (0.04, -0.01)), (20, (0.0, 0.0))]

    def W_at(R, lift, slide):
        d = R.to_3x3() @ SP_DIR
        return Matrix.Translation(lift + d * slide) @ about(SP_REAR, R) @ SP_W

    def vp(d):                                   # точка схода направления d на экране
        return Vector((-d.x / -d.y, d.z / -d.y / (9 / 16)))

    # линия удара: подъём задней кисти (lift) и поворот копья вокруг неё. Цель — точка схода движения и
    # остриё на кадре урона у центра кадра; задняя кисть на ударе — в пределах длины руки
    fwd, dn = curve(BODY, HIT)
    Mh = Matrix.Translation((0, -fwd, dn))
    s_hit = curve(SLIDE, HIT)[0]

    def cost(lift, yaw, pit):
        R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(pit), 4, "X")
        d = R.to_3x3() @ SP_DIR
        tip = screen(Mh @ W_at(R, lift, s_hit) @ TIP_W)
        reach = (Mh @ (SP_REAR + lift + d * s_hit) - SHOULDER_R).length
        return tip.length ** 2 + vp(d).length ** 2 + 50 * max(0.0, reach - 0.6) ** 2, tip, vp(d), reach, R

    best = None
    for lx in range(0, 15, 2):
        for lz in range(0, 19, 2):
            lift = Vector((lx / 100, 0, lz / 100))
            for yaw in range(-20, 21, 2):
                for pit in range(-20, 21, 2):
                    c = cost(lift, yaw, pit)
                    if best is None or c[0] < best[0][0]:
                        best = (c, lift, yaw, pit)
    (_, _, _, _, _), lift0, y0, p0 = best
    for dy in [x / 4 for x in range(-8, 9)]:
        for dp in [x / 4 for x in range(-8, 9)]:
            c = cost(lift0, y0 + dy, p0 + dp)
            if c[0] < best[0][0]:
                best = (c, lift0, y0 + dy, p0 + dp)
    (_, tip, v, reach, R_aim), LIFT, _, _ = best
    q_aim = R_aim.to_quaternion()
    print(f"THRUST: подъём кисти {tuple(round(x, 2) for x in LIFT)}, остриё на кадре {HIT} — ({tip.x:+.2f},{tip.y:+.2f}), "
          f"движение сходится в ({v.x:+.2f},{v.y:+.2f}) (0 — центр кадра), задняя кисть от плеча {reach:.2f} м")

    k = rigkit.Keyer(arm, "A_FP_Spear_Thrust")
    for f in range(21):
        shapes = {1: lambda u: u ** 2.4, 2: lambda u: 1 - (1 - u) ** 2}           # в удар — с разгоном, перелёт — тормозит
        slide = curve(SLIDE, f, shapes)[0]
        aim = curve(AIM, f)[0]
        fwd, dn = curve(BODY, f, shapes)
        R = Quaternion().slerp(q_aim, aim).to_matrix().to_4x4()
        Wm = W_at(R, LIFT * aim, slide)
        e = max(0.0, slide) / 0.45
        back = max(0.0, -slide) / 0.12
        clav = {"l": (SP_CLAV["l"][0] - 0.02 * e, SP_CLAV["l"][1] - 0.06 * e + 0.02 * back, SP_CLAV["l"][2]),
                "r": (0.01 * e, SP_CLAV["r"][1] - 0.08 * e + 0.03 * back, 0.01 * e)}
        slip = 0.75 * max(0.0, slide) / SP_K           # передняя проходит четверть хода, древко скользит в ней
        k.pose(f, body_m(f, Wm, {"l": sp_left(slip), "r": turned(sp_right(roll=ROLL_R * e + ROLL_AIM * aim), 0, PSI_AIM * aim)}, clav,
                         Matrix.Translation((0, -fwd, dn))))
    export("A_FP_Spear_Thrust", 20, markers=[("Hit", HIT)])

# ---------------------------------------------------------------- копьё: мах
SW_PIVOT = Vector((0.0, 0.1, -0.45))             # ось корпуса: ниже и чуть позади камеры (грудь)
SW_TILT = 18.0                                   # наклон оси маха: справа-сверху → влево-вниз (30° ломал правую кисть)
SW_BODY = 0.5                                    # доля маха корпусом, остальное — руками (только корпус: остриё
                                                 # по экрану проходит меньше кистей — выглядит как поворот головы)
SW_U = 0.7                                       # где копьё вращается в руках: 0 — задняя кисть, 1 — передняя
SW_HANDS = SP_REAR.lerp(SP_FRONT, SW_U)
SW_ROLL_R = -1.8                                 # проворот заднего кулака, ° на градус маха руками (подбор по запястью)
SW_BOW = 14.0                                 # прогиб дуги, ° (остриё к краям маха опускается)

def spear_swing():
    """Мах (22.12, v3): корпус разворачивается вокруг оси груди, наклонённой на 30°, — остриё идёт дугой из
    правого верхнего угла через прицел влево-вниз (ось ниже камеры — на экране это дуга, а не линия). На замахе
    копьё проворачивается в руках так, что лезвие идёт ребром вперёд. Возврат — низом, не тем же путём."""
    HIT = 9
    A = Vector((math.tan(math.radians(SW_TILT)), 0, 1)).normalized()     # + угол — остриё влево-вниз
    # нормаль лезвия должна смотреть вдоль оси маха: подбираем проворот копья вокруг древка
    n0 = SP_W.to_3x3() @ BLADE_N_W
    roll_b = min(range(-90, 91), key=lambda r: -abs((Matrix.Rotation(math.radians(r), 3, SP_DIR) @ n0).dot(A)))
    print(f"SWING: проворот копья под ребро {roll_b}°")
    THETA = [(0, (0.0,)), (6, (-50.0,)), (HIT, (-5.0,)), (12, (52.0,)), (15, (48.0,)), (24, (0.0,))]
    # наклон остриём вниз (−: вверх): замах поднимает остриё вправо-вверх, возврат идёт низом
    DIP = [(0, (0.0,)), (3, (2.0,)), (6, (-17.0,)), (HIT, (-2.0,)), (12, (4.0,)), (13, (0.0,)), (19, (14.0,)), (24, (0.0,))]
    ROLL = [(0, (0.0,)), (5, (1.0,)), (15, (1.0,)), (22, (0.0,))]
    FWD = [(0, (0.0,)), (6, (-0.02,)), (HIT, (0.04,)), (12, (0.03,)), (24, (0.0,))]
    shapes = {1: lambda u: u ** 2.2, 2: lambda u: 1 - (1 - u) ** 2.2}        # в удар — с разгоном, проводка — тормозит
    k = rigkit.Keyer(arm, "A_FP_Spear_Swing")
    for f in range(25):
        th = curve(THETA, f, shapes)[0]
        dip = curve(DIP, f)[0]
        rb = curve(ROLL, f)[0] * roll_b
        fwd = curve(FWD, f, shapes)[0]
        bow = SW_BOW * (th / 45.0) ** 2                  # по краям маха остриё ниже — на экране дуга, а не прямая
        # корпус берёт долю SW_BODY поворота, остальное — руки: копьё поворачивается вокруг точки между кистями,
        # и остриё на экране проходит намного больше, чем кисти (иначе мах выглядит как поворот головы)
        Rb = Matrix.Rotation(math.radians(th * SW_BODY), 4, A) @ Matrix.Rotation(math.radians(dip + bow), 4, "X")
        Mroot = Matrix.Translation((0, -fwd, 0)) @ about(SW_PIVOT, Rb)
        Ra = Matrix.Rotation(math.radians(th * (1 - SW_BODY)), 4, A)
        Wm = about(SW_HANDS, Ra) @ about(SP_REAR, Matrix.Rotation(math.radians(rb), 4, SP_DIR)) @ SP_W
        sw = th / 52.0
        clav = {"l": (SP_CLAV["l"][0], SP_CLAV["l"][1] - 0.03 * max(0, -sw), SP_CLAV["l"][2]),    # размах вправо — левое плечо вперёд
                "r": (SP_CLAV["r"][0], SP_CLAV["r"][1] - 0.03 * max(0, sw), SP_CLAV["r"][2])}     # проводка влево — правое вперёд
        # задний кулак проворачивается вокруг древка вслед за махом (иначе запястье ломается на замахе/проводке)
        k.pose(f, body_m(f, Wm, {"l": sp_left(), "r": sp_right(roll=SW_ROLL_R * th * (1 - SW_BODY))}, clav, Mroot))
    export("A_FP_Spear_Swing", 24, markers=[("Hit", HIT)])

# ---------------------------------------------------------------- арбалет: выстрел
def crossbow_fire(name="A_FP_Crossbow_Fire", heavy=1.0):
    """Спуск на кадре 1: резкая отдача в плечо (арбалет назад и носом вверх, корпус откидывает), дрожь и возврат к 16.
    heavy > 1 — тяжёлый снаряд (клык змеи): отдача сильнее, дрожь дольше."""
    k = rigkit.Keyer(arm, name)
    for f in range(combat.FIRE_LEN + 1):
        u = max(0, f - combat.FIRE_RELEASE)
        kick = heavy * (1 - math.exp(-u * 2.4)) * math.exp(-u / (3.0 * heavy)) * 1.7 if f >= combat.FIRE_RELEASE else 0.0
        jitter = heavy * 0.5 * math.sin(u * 3.1) * math.exp(-u / (2.0 * heavy)) if u else 0.0
        Wm = (Matrix.Translation((0.004 * jitter, 0.07 * kick, 0.02 * kick))
              @ about(XB_G, rigkit.rot(-14 * kick, 2 * jitter, 3 * kick + 2 * jitter)) @ XB_W)
        clav = {"l": (XB_CLAV["l"][0], XB_CLAV["l"][1] + 0.02 * kick, XB_CLAV["l"][2]), "r": (0, XB_CLAV["r"][1] + 0.04 * kick, 0)}
        k.pose(f, body(f, Wm, {"l": xb_left(), "r": xb_right()}, clav, (0, 0.035 * kick, 0.01 * kick), (-2.5 * kick, 0, 1.5 * kick)))
    export(name, combat.FIRE_LEN, markers=[("Release", combat.FIRE_RELEASE)])

def crossbow_fire_fang():
    crossbow_fire("A_FP_Crossbow_Fire_Fang", heavy=1.3)

for fn in (spear_thrust, spear_swing, crossbow_fire, crossbow_fire_fang):
    if not WANT or fn.__name__ in WANT:
        fn()
arm.animation_data.action = bpy.data.actions["A_FP_Fists_Idle"]
bpy.ops.wm.save_mainfile()
print("ATTACKS: done")
