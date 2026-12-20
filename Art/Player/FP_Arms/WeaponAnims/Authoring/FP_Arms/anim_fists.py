# Анимации кулаков от первого лица: blender.exe -b FP_Arms.blend --python anim_fists.py
#   A_FP_Fists_Idle   — стойка, цикл 2 сек
#   A_FP_Fists_Jab_L  — джеб левой (удар на кадре 5)
#   A_FP_Fists_Cross_R — прямой правой (удар на кадре 8)
#   A_FP_Fists_Equip  — руки поднимаются в стойку снизу
#   A_FP_Fists_Unequip — руки разжимаются и уходят вниз (перед сменой на оружие, конец = начало Equip)
# Кисти ведут IK-кости ik_hand_*, плечевой пояс (clavicle) подаёт плечо в удар,
# root слегка доворачивает обе руки — имитация поворота корпуса.
import bpy, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(bpy.data.filepath)
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, HERE)
import rigkit

from arms_pose import *

GUARD_OFF = {"l": Vector((-0.025, -0.02, 0.06)), "r": Vector((0.025, -0.02, 0.06))}

def base_pose(f, length, breathe=1.0):
    """Стойка с дыханием; возвращает словарь дельт."""
    ph = 2 * pi * f / length
    d = {}
    for side, s in SIDES:
        off = GUARD_OFF[side] + Vector((s * 0.004 * sin(ph + s), 0.004 * sin(2 * ph), 0.008 * sin(ph + 0.5 * s))) * breathe
        R = guard_rot(side, s) @ rigkit.rot(2 * sin(ph) * breathe, 0, 0)
        d[f"ik_hand_{side}"] = (tuple(off), R)
        fist(d, side, 1.0)
    return d

def export(name, length):
    rigkit.export_anim(scene, arm, "SK_FP_Arms", os.path.join(HERE, name + ".fbx"), length)

def keyed(name, length, keys):
    """keys: [(кадр, {side: (смещение кисти от стойки, доля «кулак→удар» поворота, сдвиг ключицы)}, поворот корпуса)]."""
    k = rigkit.Keyer(arm, name)
    for f in range(length + 1):
        prev = max((p for p in keys if p[0] <= f), key=lambda p: p[0])
        nxt = min((p for p in keys if p[0] >= f), key=lambda p: p[0])
        t = 0.0 if nxt[0] == prev[0] else (f - prev[0]) / (nxt[0] - prev[0])
        t = t * t * (3 - 2 * t)
        d = base_pose(f, length, breathe=0.3)
        for side, s in SIDES:
            (o0, r0, c0), (o1, r1, c1) = prev[1][side], nxt[1][side]
            off = Vector(o0).lerp(Vector(o1), t)
            rr = r0 + (r1 - r0) * t
            clav = Vector(c0).lerp(Vector(c1), t)
            R = lerp_m(guard_rot(side, s), punch_rot(side, s), rr)
            d[f"ik_hand_{side}"] = (tuple(GUARD_OFF[side] + off), R)
            d[f"clavicle_{side}"] = (tuple(clav), (0, 0, 0))
        yaw = prev[2] + (nxt[2] - prev[2]) * t
        d["root"] = ((0, 0, 0), (0, yaw, 0))
        k.pose(f, d)
    export(name, length)

def to_target(side, target):
    """Смещение кисти от стойки, чтобы запястье пришло в точку target (пространство камеры)."""
    return tuple(Vector(target) - WRIST[side] - GUARD_OFF[side])

Z = ((0, 0, 0), 0.0, (0, 0, 0))

# ---------------------------------------------------------------- стойка
k = rigkit.Keyer(arm, "A_FP_Fists_Idle")
for f in range(61):
    k.pose(f, base_pose(f, 60))
export("A_FP_Fists_Idle", 60)

# ---------------------------------------------------------------- джеб левой
keyed("A_FP_Fists_Jab_L", 18, [
    (0,  {"l": Z, "r": Z}, 0),
    (2,  {"l": ((0, 0.025, -0.01), 0.1, (0, 0.01, 0)), "r": Z}, 1.5),
    (5,  {"l": (to_target("l", (0.06, -0.64, -0.1)), 1.0, (-0.01, -0.1, 0.02)),
          "r": ((0.01, 0.02, 0.01), 0.0, (0, 0.02, 0))}, -4),
    (8,  {"l": (to_target("l", (0.07, -0.61, -0.11)), 1.0, (-0.01, -0.09, 0.02)),
          "r": ((0.01, 0.02, 0.01), 0.0, (0, 0.02, 0))}, -3.5),
    (12, {"l": ((0, -0.06, 0.0), 0.4, (0, -0.03, 0)), "r": Z}, -1),
    (18, {"l": Z, "r": Z}, 0),
])

# ---------------------------------------------------------------- прямой правой
keyed("A_FP_Fists_Cross_R", 22, [
    (0,  {"l": Z, "r": Z}, 0),
    (4,  {"r": ((0.0, 0.045, -0.015), 0.1, (0, 0.035, -0.01)), "l": ((0, -0.01, 0.01), 0.0, (0, -0.02, 0))}, -5),
    (8,  {"r": (to_target("r", (-0.05, -0.66, -0.09)), 1.0, (0.03, -0.12, 0.02)),
          "l": ((0.0, 0.03, 0.02), 0.0, (0, 0.03, 0))}, 7),
    (11, {"r": (to_target("r", (-0.05, -0.63, -0.1)), 1.0, (0.03, -0.11, 0.02)),
          "l": ((0.0, 0.03, 0.02), 0.0, (0, 0.03, 0))}, 6),
    (16, {"r": ((0, -0.07, 0.0), 0.4, (0, -0.04, 0)), "l": Z}, 2),
    (22, {"l": Z, "r": Z}, 0),
])

# ---------------------------------------------------------------- доставание
k = rigkit.Keyer(arm, "A_FP_Fists_Equip")
for f in range(15):
    t = min(1.0, f / 11)
    over = sin(pi * min(1.0, max(0.0, (f - 9) / 5))) * 0.012       # лёгкий перелёт в конце
    e = 1 - (1 - t) ** 3
    d = base_pose(f, 60, breathe=0.0)
    for side, s in SIDES:
        g_off, g_R = d[f"ik_hand_{side}"]
        low = Vector((s * 0.04, 0.08, -0.38))
        off = low.lerp(Vector(g_off), e) + Vector((0, 0, over))
        R = lerp_m(rigkit.rot(55, 0, 0) @ g_R, g_R, e)
        d[f"ik_hand_{side}"] = (tuple(off), R)
        # сначала сжимаются четыре пальца, большой ложится поверх, когда они уже на месте
        fist(d, side, 0.3 + 0.7 * min(1.0, e / 0.7), thumb=max(0.0, (e - 0.65) / 0.35))
    k.pose(f, d)
export("A_FP_Fists_Equip", 14)

# ---------------------------------------------------------------- убрать (перед сменой на оружие)
# Обратный путь Equip: кулаки разжимаются и уходят вниз из кадра; последний кадр = кадр 0 Equip.
k = rigkit.Keyer(arm, "A_FP_Fists_Unequip")
for f in range(13):
    t = min(1.0, max(0.0, (f - 1) / 10))
    e = t * t * (3 - 2 * t)
    lift = sin(pi * min(1.0, f / 3)) * 0.01 if f < 3 else 0.0        # короткий подъём перед уходом вниз
    d = base_pose(f, 60, breathe=0.0)
    for side, s in SIDES:
        g_off, g_R = d[f"ik_hand_{side}"]
        low = Vector((s * 0.04, 0.08, -0.38))
        off = Vector(g_off).lerp(low, e) + Vector((0, 0, lift))
        R = lerp_m(g_R, rigkit.rot(55, 0, 0) @ g_R, e)
        d[f"ik_hand_{side}"] = (tuple(off), R)
        fist(d, side, 1.0 - 0.7 * e, thumb=max(0.0, 1.0 - e / 0.35))
    k.pose(f, d)
export("A_FP_Fists_Unequip", 12)

arm.animation_data.action = bpy.data.actions["A_FP_Fists_Idle"]
scene.name = "FP_Arms"
bpy.ops.wm.save_mainfile()
print("ANIM: done")
