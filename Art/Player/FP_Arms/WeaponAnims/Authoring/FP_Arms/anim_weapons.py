# Анимации рук с оружием от первого лица: blender.exe -b FP_Arms.blend --python anim_weapons.py
#   A_FP_Spear_Idle (60, цикл), A_FP_Spear_Equip (18, с пояса), A_FP_Spear_Unequip (16, на пояс),
#   A_FP_Spear_Thrust (20, укол на 7, обе руки вперёд), A_FP_Spear_Swing (24, мах на 9)
#   A_FP_Crossbow_Idle (60, цикл), A_FP_Crossbow_Equip (18), A_FP_Crossbow_Unequip (16), A_FP_Crossbow_Fire (16, спуск на 1),
#   A_FP_Crossbow_Reload (52, болт в желобе на 44)
# Оружие ведёт кость weapon (SK_Spear / SK_Crossbow крепятся к ней без смещения), кисти — IK к точкам хвата
# на оружии: точка, ось хвата (куда смотрит указательный) и нормаль ладони — в пространстве оружия.
# Тетива и болт арбалета анимируются на его скелете (A_Crossbow_Fire_L*, A_Crossbow_Reload_L*) по тем же
# кадрам из Weapons/combat.py — играть одновременно с руками.
import bpy, math, os, sys
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(bpy.data.filepath)
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, os.path.join(HERE, "..", "Weapons"))
sys.path.insert(0, HERE)
import rigkit
import weapon_parts as wp
import combat
from arms_pose import *

ease = combat.ease
HOLE = (0.088, 0.03)     # центр хвата кулака от запястья в покое: вдоль кисти и к ладони (кисть ×1.18)

def hole_rest(side, palm=HOLE[1]):
    """Центр хвата в позе покоя. palm — от оси кисти к ладони до центра рукояти: ладонь лежит на рукояти,
    а не внутри неё, только если palm ≈ полутолщина ладони (~2 см) + радиус рукояти."""
    a = AX[side]
    return WRIST[side] + a["f"] * HOLE[0] + a["n"] * palm

def grip_rot(side, t_axis, palm_n):
    """Поворот кисти: ось хвата t_axis (от мизинца к указательному), ладонь смотрит в palm_n."""
    a = AX[side]
    sgn = 1 if a["t"].dot(a["f"].cross(a["n"])) > 0 else -1
    t = Vector(t_axis).normalized()
    n = Vector(palm_n)
    n = (n - t * n.dot(t)).normalized()
    return frame_rot(side, n.cross(t) * sgn, n)

def hand_delta(side, point, R, palm=HOLE[1]):
    """Дельта ik_hand: кисть повёрнута на R вокруг запястья и сдвинута так, что центр хвата — в point."""
    off = Vector(point) - WRIST[side] - R.to_3x3() @ (hole_rest(side, palm) - WRIST[side])
    return tuple(off), R

def look(forward, up=(0, 0, 1)):
    """Поворот оружия: его −Y смотрит в forward, +Z — по возможности в up."""
    y = -Vector(forward).normalized()
    z = Vector(up) - y * Vector(up).dot(y)
    z.normalize()
    return Matrix((y.cross(z), y, z)).transposed().to_4x4()

def about(p, R):
    return Matrix.Translation(p) @ R @ Matrix.Translation(-Vector(p))

class Hold:
    """Хват кисти в пространстве оружия: точка (центр рукояти), ось хвата, ладонь, сжатие пальцев,
    palm — отступ центра рукояти от оси кисти к ладони (толще рукоять — больше)."""
    def __init__(self, p, t, n, c, palm=HOLE[1], th=None):
        self.p, self.t, self.n, self.c, self.palm = Vector(p), Vector(t), Vector(n), c, palm
        self.th = c if th is None else th           # сжатие большого пальца (на толстом древке меньше)

def blend(h0, h1, k):
    return Hold(h0.p.lerp(h1.p, k), h0.t.lerp(h1.t, k), h0.n.lerp(h1.n, k), h0.c + (h1.c - h0.c) * k,
                h0.palm + (h1.palm - h0.palm) * k, h0.th + (h1.th - h0.th) * k)

def turned(h, phi, psi):
    """Хват, повёрнутый вокруг оси рукояти на phi° (где ладонь ложится на древко) и с осью хвата, наклонённой
    в плоскости ладони на psi° (древко идёт по ладони наискосок, как в хвате молотком). Углы подобраны
    search_grip.py так, чтобы запястье было почти нейтральным (wrist.py)."""
    t, n = h.t.normalized(), h.n.normalized()
    n1 = Matrix.Rotation(math.radians(phi), 3, t) @ n
    t1 = Matrix.Rotation(math.radians(psi), 3, n1) @ t
    return Hold(h.p, t1, n1, h.c, h.palm, h.th)

def track(keys, f):
    """keys: [(кадр, hold или функция кадра → hold)]: хват между ключами с плавным переходом."""
    ev = lambda h: h(f) if callable(h) else h
    if f <= keys[0][0]:
        return ev(keys[0][1])
    for (f0, h0), (f1, h1) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            return blend(ev(h0), ev(h1), ease((f - f0) / (f1 - f0)))
    return ev(keys[-1][1])

TARGETS = {}                 # кадр → {side: куда должен прийти центр хвата} — для проверки досягаемости

def pose(f, Wm, holds, clav=None, breathe=0.0):
    """Поза рук: оружие в Wm (пространство камеры), кисти — по хватам {side: Hold}."""
    d = {"weapon": (tuple(Wm.translation), Wm.to_quaternion().to_matrix().to_4x4())}
    R3 = Wm.to_3x3()
    for side, s in SIDES:
        h = holds[side]
        TARGETS.setdefault(f, {})[side] = (Wm @ h.p, h.palm)
        R = grip_rot(side, R3 @ h.t, R3 @ h.n)
        d[f"ik_hand_{side}"] = hand_delta(side, Wm @ h.p, R, h.palm)
        fist(d, side, h.c, thumb=min(h.th, h.c))
        c = Vector((clav or {}).get(side, (0, 0, 0)))
        c += Vector((0, 0, 0.004 * sin(2 * pi * f / 60 + s))) * breathe
        d[f"clavicle_{side}"] = (tuple(c), (0, 0, 0))
    return d

def check_reach(name, length):
    """IK может не дотянуться: печатает, на сколько центр хвата кисти отстаёт от точки на оружии."""
    worst = (0.0, 0, "")
    for f in range(length + 1):
        scene.frame_set(f)
        for side, _ in SIDES:
            pb = arm.pose.bones[f"hand_{side}"]
            target, palm = TARGETS[f][side]
            got = pb.matrix @ bones[f"hand_{side}"].matrix_local.inverted() @ hole_rest(side, palm)
            e = (got - target).length
            worst = max(worst, (e, f, side))
    print(f"REACH {name}: max {worst[0] * 100:.1f} см (кадр {worst[1]}, рука {worst[2]})")
    TARGETS.clear()

def export(name, length, markers=(), clamp=()):
    from fix_wrists import settle, constraints_on
    constraints_on(True)         # у нового клипа нет ключей влияния: иначе IK остался бы выключен от прошлого запечённого
    check_reach(name, length)
    settle(name, clamp=clamp)    # скрутку кисти забирает предплечье, запястье — в норме (fix_wrists.py)
    rigkit.export_anim(scene, arm, "SK_FP_Arms", os.path.join(HERE, name + ".fbx"), length, markers=markers)

def sway(f, length, amp=1.0):
    """Дыхание оружия в руках: небольшой сдвиг и покачивание, цикл length кадров."""
    ph = 2 * pi * f / length
    off = Vector((0.004 * sin(ph + 1), 0.003 * sin(2 * ph), 0.007 * sin(ph))) * amp
    return Matrix.Translation(off) @ rigkit.rot(1.2 * sin(ph + 0.5) * amp, 0.6 * sin(ph) * amp, 0.8 * sin(ph + 2) * amp)

# ================================================================ смена оружия через пояс
# Unequip: левая отпускает и опускается, правая уносит оружие дугой вниз-назад к правому бедру и вставляет
# в петлю на поясе (последний кадр — рука на оружии у пояса, всё ниже кадра). Equip — обратный путь от пояса.
# Смена A → B: Unequip_A, на его последнем кадре игра прячет A и показывает B, затем Equip_B с кадра 0 —
# поза рук на стыке почти совпадает (обе ниже кадра), хватает бленда 0.1 с.
BELT_R = Vector((-0.2, 0.03, -0.6))          # петля на поясе у правого бедра (камера на уровне глаз)
# левая опущена вдоль тела, в мире. Ориентация — продолжение предплечья (запястье ~0°, ладонь назад-внутрь),
# посчитана по IK этой позы; прежняя (большой палец вперёд, ладонь к бедру) ломала кисть на 100°+ при уходе руки
FREE_L = Hold((0.24, 0.02, -0.6), (-0.811, -0.103, 0.576), (-0.373, 0.849, -0.374), 0.3)
BELT_CLAV = {"l": (0.0, 0.02, -0.06), "r": (0.0, 0.03, -0.08)}    # плечи опускаются, чтобы дотянуться до пояса

def world_hold(Wm, h):
    """Хват, заданный в пространстве камеры, — в пространство оружия Wm (для свободной руки)."""
    R = Wm.to_3x3().inverted()
    return Hold(Wm.inverted() @ h.p, R @ h.t, R @ h.n, h.c, h.palm, h.th)

def belt_matrix(hold, forward, up):
    """Оружие в петле на поясе: точка хвата правой — в BELT_R, −Y оружия смотрит в forward."""
    R = look(forward, up)
    return Matrix.Translation(BELT_R) @ R @ Matrix.Translation(-hold.p)

def carry(W0, W1, hold, u, bulge=(-0.12, 0.06, 0.08)):
    """Оружие между стойкой W0 и поясом W1 при доле пути u: точка хвата правой идёт дугой (через bulge —
    наружу, назад и чуть вверх от середины), поворот — slerp. Оружие вращается вокруг кисти."""
    a, b = W0 @ hold.p, W1 @ hold.p
    c = (a + b) / 2 + Vector(bulge)
    p = a * (1 - u) ** 2 + c * 2 * u * (1 - u) + b * u * u
    q = W0.to_quaternion().slerp(W1.to_quaternion(), u)
    return Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-hold.p)

def lerp_clav(c0, c1, k):
    return {s: tuple(Vector(c0[s]).lerp(Vector(c1[s]), k)) for s in ("l", "r")}

def swap_anim(name, W, right, left, belt, clav, unequip, length):
    """Переход стойка ↔ пояс. right/left — хваты в стойке; кадры для Unequip, Equip идёт обратно по времени,
    но со своей раскладкой: в Unequip левая уходит первой, в Equip — подключается последней."""
    k = rigkit.Keyer(arm, name)
    for f in range(length + 1):
        if unequip:
            u = ease(max(0.0, (f - 2) / (length - 5)))         # кадры 0–2: замах-подъём, к length-3 у пояса
            lift = math.sin(pi * min(1.0, f / 4)) * 0.015 if f < 4 else 0.0
            off_l = ease(f / 6)                                  # левая отпускает за 6 кадров
            grip = 1.0 - 0.15 * ease((f - (length - 3)) / 3)
        else:
            u = 1 - ease(f / (length - 5))                       # к length-5 в стойке, дальше дожим с перелётом
            lift = sin(pi * min(1.0, max(0.0, (f - (length - 6)) / 6))) * 0.01
            off_l = 1 - ease((f - (length - 9)) / 7)             # левая ложится на оружие в конце
            grip = 0.85 + 0.15 * ease(f / 5)
        Wm = Matrix.Translation((0, 0, lift)) @ carry(W, belt, right, u)
        hl = blend(left, world_hold(Wm, FREE_L), off_l)
        # левая подходит к оружию и уходит с тыльной стороны ладони и с раскрытыми пальцами — не сквозь древко
        bump = sin(pi * min(1.0, off_l / 0.5)) if off_l < 0.5 else 0.0
        hl.p -= left.n.normalized() * 0.08 * bump
        hl.c = min(hl.c, left.c - (left.c - 0.15) * bump)
        hr = Hold(right.p, right.t, right.n, right.c * grip, right.palm, right.th)
        k.pose(f, pose(f, Wm, {"l": hl, "r": hr}, lerp_clav(clav, BELT_CLAV, max(u, off_l * 0.5))))
    export(name, length, clamp=("l",))     # левая по пути к оружию/от него свободна — запястье держим в норме

# ================================================================ копьё
# Хваты (Hold.p) — в пространстве оружия УЖЕ в игровом масштабе: оружие в FBX уменьшено в wp.WEAPON_SCALE раз,
# поэтому точки из weapon_parts/combat (концептный размер) домножаются на SP_K / XB_K.
SP_K = wp.WEAPON_SCALE["Spear"]

def shaft(y):
    """Ось древка в точке y концептных координат (щепка чуть кривая — как в weapon_parts.spear_base), в масштабе игры."""
    t = (y - wp.SHAFT_BACK) / (wp.SHAFT_FRONT - wp.SHAFT_BACK)
    return Vector((0.014 * math.sin(t * 2.6), y, 0.02 * math.sin(t * math.pi))) * SP_K

# Кадр — FOV 90 по горизонтали (как в UE) при 16:9: по вертикали видно только ±29°, поэтому руки держат
# оружие не ниже ~25° под линией взгляда, на той же высоте, что кулаки в стойке, — иначе руки не видны.
# Хват копья (21.12, по образцу хвата призывалки на toon-руках): обе кисти — плотный кулак вокруг древка,
# большие пальцы к острию. Задняя (правая) — сверху, ладонью вниз-влево, костяшки к камере; передняя (левая) —
# снизу, пальцы сомкнуты поверх древка. Копьё ниже линии взгляда и по диагонали: из правого нижнего угла
# к центру кадра, остриё чуть левее и выше — так читается длина, а не только торец.
# 22.12: задняя рука у бедра, предплечье вниз-вперёд поперёк древка — иначе кулак держит палку вдоль предплечья
# и запястье ломается (search_grip.py: раскладки B/C/D, D — единственная, где обе кисти в норме).
SP_Y_R = 0.75                                # правая на древке на 0.75 концептных м дальше левой
SP_REAR = Vector((-0.21, -0.1, -0.42))       # правая рука (камера в (0,0,0), −Y вперёд, −X вправо)
SP_DIR = Vector((0.3, -1.0, 0.26)).normalized()    # древко вверх-вперёд к центру кадра
SP_W = Matrix.Translation(SP_REAR) @ look(SP_DIR) @ Matrix.Translation(-shaft(SP_Y_R))
SP_FRONT = SP_W @ shaft(0.0)                 # левая рука на древке
SP_CLAV = {"l": (-0.05, -0.1, 0.0), "r": (0.0, 0.0, -0.01)}

TH = 0.8                         # большой палец обхватывает древко поверх пальцев

def sp_left(y=0.0, c=0.8):       # передняя: снизу, пальцы сомкнуты поверх древка; φ/ψ — из search_grip.py
    return turned(turned(Hold(shaft(y), (0, -1, 0), (-0.25, 0, 1), c, 0.045, th=TH), -15, 25), -15, 25)

def sp_right(y=SP_Y_R, c=0.85, roll=0.0):  # задняя: сверху-сбоку, древко наискосок по ладони; φ/ψ — из search_grip.py
    # roll — кулак проворачивается вокруг древка (на толчке задняя рука пронирует, как в жизни)
    return turned(turned(turned(Hold(shaft(y), (0, -1, 0), (0.45, 0, -0.9), c, 0.045, th=TH), 75, 25), 0, -60), roll, 0)

def spear_idle():
    k = rigkit.Keyer(arm, "A_FP_Spear_Idle")
    for f in range(61):
        k.pose(f, pose(f, sway(f, 60) @ SP_W, {"l": sp_left(), "r": sp_right()}, SP_CLAV, 1.0))
    export("A_FP_Spear_Idle", 60)

SP_BELT = belt_matrix(sp_right(), (-0.1, -0.15, -1.0), (-1, 0, 0))  # отвесно вдоль бедра остриём вниз: хвост древка уходит за плечо, мимо кадра

def spear_equip():
    swap_anim("A_FP_Spear_Equip", SP_W, sp_right(), sp_left(), SP_BELT, SP_CLAV, False, 18)

def spear_unequip():
    swap_anim("A_FP_Spear_Unequip", SP_W, sp_right(), sp_left(), SP_BELT, SP_CLAV, True, 16)

def spear_thrust():
    """Замах назад (кадр 4) → укол на 0.3 м вперёд (кадр 7, урон 6–10) → возврат. Правая толкает на весь ход, левая на 60%."""
    keys = [(0, 0.0), (4, -0.1), (7, 0.3), (10, 0.28), (20, 0.0)]
    k = rigkit.Keyer(arm, "A_FP_Spear_Thrust")
    for f in range(21):
        (f0, a0), (f1, a1) = next((p, q) for p, q in zip(keys, keys[1:]) if p[0] <= f <= q[0])
        u = (f - f0) / (f1 - f0)
        u = u if f0 == 4 else ease(u)                   # сам укол — резко, без замедления
        slide = a0 + (a1 - a0) * u
        back = ease(min(1, max(0, -slide) / 0.1))                     # на замахе руки к себе, остриё чуть вверх
        Wm = Matrix.Translation(SP_DIR * slide) @ about(SP_REAR, rigkit.rot(-4 * back, 0, 0)) @ SP_W
        k_ = max(0, slide) / 0.3
        clav = {"l": (SP_CLAV["l"][0] - 0.03 * k_, SP_CLAV["l"][1] - 0.15 * k_ + 0.03 * back, SP_CLAV["l"][2]),
                "r": (0.02 * k_, SP_CLAV["r"][1] - 0.14 * k_ + 0.03 * back, 0.02 * k_)}
        slip = 0.4 * max(0.0, slide) / SP_K           # левая проходит 60% хода (больше не дотягивается), 40% древко скользит
        k.pose(f, pose(f, Wm, {"l": sp_left(slip), "r": sp_right()}, clav))
    export("A_FP_Spear_Thrust", 20, markers=[("Hit", 7)])

def spear_swing():
    """Размах вправо (кадр 6) → горизонтальный мах справа налево (урон 8–11, пик на 9) → возврат."""
    keys = [(0, 0.0, 0.0), (6, -32.0, -18.0), (9, 18.0, 14.0), (12, 42.0, 22.0), (24, 0.0, 0.0)]  # кадр, рыскание°, крен°
    pivot = SP_REAR + Vector((0.0, 0.06, 0.0))
    k = rigkit.Keyer(arm, "A_FP_Spear_Swing")
    for f in range(25):
        (f0, y0, r0), (f1, y1, r1) = next((p, q) for p, q in zip(keys, keys[1:]) if p[0] <= f <= q[0])
        u = (f - f0) / (f1 - f0)
        u = u * u if f0 == 6 else ease(u)               # мах — с разгоном
        yaw, roll = y0 + (y1 - y0) * u, r0 + (r1 - r0) * u
        R = Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Rotation(math.radians(roll), 4, SP_DIR)
        lift = Matrix.Translation((0, 0, 0.05 * math.sin(math.radians(abs(yaw)) * 1.2)))
        Wm = lift @ about(pivot, R) @ SP_W
        k.pose(f, pose(f, Wm, {"l": sp_left(), "r": sp_right()},
                       {"l": (SP_CLAV["l"][0] - 0.04 * max(0, yaw) / 42 - 0.09 * max(0, -yaw) / 32,
                              SP_CLAV["l"][1] - 0.05 * max(0, -yaw) / 32 - 0.04 * max(0, yaw) / 42,
                              SP_CLAV["l"][2] - 0.01 * max(0, -yaw) / 32),
                        "r": SP_CLAV["r"]}))
    export("A_FP_Spear_Swing", 24, markers=[("Hit", 9)])

# ================================================================ арбалет
XB_K = wp.WEAPON_SCALE["Crossbow"]
XB_G = Vector((-0.17, -0.46, -0.19))                       # начало арбалета (над рукоятью) в пространстве камеры
XB_W = (Matrix.Translation(XB_G) @ look(Vector((0, -15, 0)) - XB_G)   # болт смотрит в точку прицела в 15 м
        @ rigkit.rot(-3, 0, -8))                                        # нос чуть вверх (приклад вниз из кадра), завал — видно желоб
XB_CLAV = {"l": (-0.1, -0.2, 0.03), "r": (0.0, -0.04, 0.0)}
GRIP_AXIS = (Vector((0.03, -0.03)) - Vector((0.11, -0.22))).normalized()        # рукоять снизу вверх (y, z)

def xb_right(c=0.6):            # правая на пистолетной рукояти, ладонь к ложу слева
    # ψ −40: рукоять ложится наискосок по ладони (search_grip.py crossbow, запястье x0.28 вместо x1.13)
    return turned(Hold(Vector((0, 0.075, -0.12)) * XB_K, (0, GRIP_AXIS.x, GRIP_AXIS.y), (1, 0, 0), c, 0.045), 0, -40)

def xb_left(c=0.5):             # левая снизу под ложем, ладонью вверх
    # φ −30, ψ +55: ладонь снизу-сбоку, ложе по ладони наискосок (search_grip.py crossbow: x0.66 вместо x1.38)
    return turned(Hold(Vector((0, -0.28, -0.05)) * XB_K, (0, -1, 0), (0, 0, 1), c, 0.04), -30, 55)   # между скотчем 3-го улучшения и вторыми тетивами (на ур. 3 они под ложем ближе к рукояти)

def crossbow_idle():
    k = rigkit.Keyer(arm, "A_FP_Crossbow_Idle")
    for f in range(61):
        k.pose(f, pose(f, sway(f, 60, 0.8) @ XB_W, {"l": xb_left(), "r": xb_right()}, XB_CLAV, 1.0))
    export("A_FP_Crossbow_Idle", 60)

XB_BELT = belt_matrix(xb_right(), (0.0, 0.15, -1.0), (0, -1, 0))   # в кобуре носом вниз, рукоять назад

def crossbow_equip():
    swap_anim("A_FP_Crossbow_Equip", XB_W, xb_right(), xb_left(), XB_BELT, XB_CLAV, False, 18)

def crossbow_unequip():
    swap_anim("A_FP_Crossbow_Unequip", XB_W, xb_right(), xb_left(), XB_BELT, XB_CLAV, True, 16)

def crossbow_fire():
    """Спуск на кадре 1: отдача назад и вверх, к кадру 16 обратно (тетива и болт — A_Crossbow_Fire_L*)."""
    k = rigkit.Keyer(arm, "A_FP_Crossbow_Fire")
    for f in range(combat.FIRE_LEN + 1):
        u = max(0, f - combat.FIRE_RELEASE)
        kick = (1 - math.exp(-u * 1.6)) * math.exp(-u / 3.2) * 1.5 if f >= combat.FIRE_RELEASE else 0.0
        Wm = Matrix.Translation((0, 0.05 * kick, 0.012 * kick)) @ about(XB_G, rigkit.rot(-8 * kick, 0, 0)) @ XB_W
        k.pose(f, pose(f, Wm, {"l": xb_left(), "r": xb_right()},
                       {"l": XB_CLAV["l"], "r": (0, XB_CLAV["r"][1] + 0.02 * kick, 0)}))
    export("A_FP_Crossbow_Fire", combat.FIRE_LEN, markers=[("Release", combat.FIRE_RELEASE)])

BOLT_N = (-0.4,)                 # ладонь вниз и чуть вправо (подбор по запястью: −0.4 лучше +0.4)

def crossbow_reload(name="A_FP_Crossbow_Reload", hold=None, curl=0.45, press=0.0):
    """Арбалет к себе и вверх, правая тянет тетиву на спуск, уходит вниз за болтом и кладёт его в желоб.
    Клык змеи (crossbow_reload_fang): та же траектория кости xb_bolt (оружейные Reload_L* подходят как есть),
    но хват за толстый корень у десны, кулак плотнее и в конце клык вдавливается в желоб (press, м)."""
    C = combat
    hold = C.BOLT_HOLD if hold is None else hold
    up = [(0, 0.0), (7, 1.0), (C.R_SEAT, 1.0), (C.R_BACK, 0.0), (C.RELOAD_LEN, 0.0)]          # доля «подтянут к себе»

    def string_hold(f):          # пальцы крючком за середину тетивы, ладонь вниз
        cock = C.cock_reload(f) if f >= C.R_GRAB else 0.0
        return Hold((C.string_center(cock) + Vector((0, 0.01, 0.03))) * XB_K, (1, 0, 0), (0, 0, -1), 0.4 if f < C.R_GRAB else 0.62)

    def bolt_hold(f):            # болт щепотью: пальцы вдоль болта к острию, ладонь вниз — кисть толкает его в желоб
        p, d = C.bolt_hold_point(max(f, C.R_PICK))
        p = p + d * (hold - C.BOLT_HOLD)
        if press and C.R_ABOVE <= f <= C.R_SEAT + 2:      # дожим: кисть давит клык вниз-вперёд в желоб
            p = p + Vector((0, -0.4, -1)).normalized() * press * math.sin(pi * (f - C.R_ABOVE) / (C.R_SEAT + 2 - C.R_ABOVE))
        n = Vector((BOLT_N[0], 0, -1))                # ладонь вниз и чуть влево: кисть сверху-справа над бортом
        n = (n - d * n.dot(d)).normalized()
        a = AX["r"]
        sgn = 1 if a["t"].dot(a["f"].cross(a["n"])) > 0 else -1
        return Hold(p * XB_K, d.cross(n) * sgn, n, curl)        # ось хвата поперёк болта → пальцы (f) вдоль него

    open_r = xb_right(0.5)
    open_r.th, open_r.palm = 0.6, 0.075              # кисть сначала отходит от рукояти, большой палец разжимается потом
    keys = [(0, xb_right()), (2, open_r),
            (5, Hold(Vector((-0.16, -0.02, 0.0)) * XB_K, (1, 0, 0), (0, 0, -1), 0.35)),   # с рукояти к тетиве — справа, мимо ложа
            (C.R_REACH, string_hold), (C.R_COCKED, string_hold),
            (C.R_COCKED + 3, lambda f: blend(string_hold(f), Hold((C.string_center(1) + Vector((-0.14, -0.02, 0.08))) * XB_K,
                                                                    (1, 0, 0), (0, 0, -1), 0.35), 1.0)),
            (C.R_DROP, Hold(C.bolt_hold_point(C.R_PICK)[0] * XB_K + Vector((0.02, -0.04, 0.06)), (0, -1, 0.3), (1, 0, 0), 0.5)),
            (C.R_PICK, bolt_hold), (C.R_SEAT, bolt_hold),
            (C.R_SEAT + 2, lambda f: blend(bolt_hold(C.R_SEAT), Hold((wp.XB_BOLT + Vector((-0.1, -0.3, 0.08))) * XB_K, (0, -1, 0), (0, 0, -1), 0.4), 1.0)),   # рука от болта вправо-вверх, мимо прицела
            (C.R_SEAT + 4, Hold(Vector((-0.17, 0.02, -0.02)) * XB_K, (0, -1, 0), (1, 0, 0), 0.4)),   # к рукояти снаружи, мимо борта
            (C.R_BACK, xb_right())]
    k = rigkit.Keyer(arm, name)
    for f in range(C.RELOAD_LEN + 1):
        (f0, a0), (f1, a1) = next((p, q) for p, q in zip(up, up[1:]) if p[0] <= f <= q[0])
        u = a0 + (a1 - a0) * ease((f - f0) / (f1 - f0))
        tug = 0.012 * math.sin(pi * min(1, max(0, (f - C.R_GRAB) / (C.R_COCKED - C.R_GRAB))))   # рывок при взводе
        Wm = (Matrix.Translation(Vector((0.1, 0.15, -0.1)) * u + Vector((0, tug, 0)))
              @ about(XB_G, rigkit.rot(-14 * u, 12 * u, -24 * u)) @ XB_W)
        k.pose(f, pose(f, Wm, {"l": xb_left(), "r": track(keys, f)},
                       {"l": XB_CLAV["l"], "r": (0.0, XB_CLAV["r"][1] - 0.1 * u, 0.02 * u)}))
    # правая свободна, пока переходит: от тетивы к болту и от болта к рукояти — там запястье держим в норме
    free_r = set(range(C.R_COCKED + 1, C.R_PICK)) | set(range(C.R_SEAT + 1, C.R_BACK))
    export(name, C.RELOAD_LEN, markers=[("BoltIn", C.R_SEAT)], clamp={"r": free_r, "l": set()})

def crossbow_reload_fang():
    crossbow_reload("A_FP_Crossbow_Reload_Fang", hold=0.11, curl=0.62, press=0.025)

ONLY = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []     # для отладки: -- spear_idle ...
for fn in (spear_idle, spear_equip, spear_unequip, spear_thrust, spear_swing,
           crossbow_idle, crossbow_equip, crossbow_unequip, crossbow_fire, crossbow_reload, crossbow_reload_fang):
    if not ONLY or fn.__name__ in ONLY:
        fn()

arm.animation_data.action = bpy.data.actions["A_FP_Fists_Idle"]
scene.name = "FP_Arms"
bpy.ops.wm.save_mainfile()
print("ANIM: done")
