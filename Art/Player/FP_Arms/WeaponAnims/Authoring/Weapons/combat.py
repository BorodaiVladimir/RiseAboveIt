# Бой арбалетом: общий сценарий выстрела и перезарядки для двух скриптов —
# build_assembly.py (тетива и болт на скелете арбалета) и FP_Arms/anim_weapons.py (руки и само оружие).
# Всё в пространстве арбалета (начало — пистолетная рукоять, вперёд −Y, вверх +Z), 30 fps, кадры от 0.
import math
from mathutils import Quaternion, Vector
import weapon_parts as wp

FIRE_LEN = 16                 # A_*_Crossbow_Fire: кадр 0 — взведён, на кадре 1 спуск (снаряд вылетает)
FIRE_RELEASE = 1
RELOAD_LEN = 52               # A_*_Crossbow_Reload: тетива на себя, новый болт из-под руки в желоб
R_REACH, R_GRAB, R_COCKED = 9, 12, 24          # рука у тетивы, взялась, тетива на спуске
R_DROP, R_PICK, R_ABOVE, R_SEAT, R_BACK = 31, 33, 40, 44, 50   # рука вниз, болт в руке, над желобом, в желобе, рука на рукояти

UNCOCKED = Vector((0, wp.XB_TIP(1).y, wp.XB_NUT.z))            # середина тетивы, когда спущена
UNCOCKED2 = Vector((0, wp.XB_TIP2(1).y, wp.XB_NUT2.z))
BOLT_HOLD = 0.12              # где рука держит болт: в 0.12 м от хвоста — досылает его сзади-справа, мимо прицела и скотча

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)

def cock_fire(f):
    """Взвод тетивы при выстреле: 1 — на спуске, 0 — спущена, < 0 — проскок вперёд и дрожь волоса."""
    if f < FIRE_RELEASE:
        return 1.0
    k = f - FIRE_RELEASE
    return -0.12 * math.exp(-k / 2.2) * math.cos(k * 1.9)

def cock_reload(f):
    return ease((f - R_GRAB) / (R_COCKED - R_GRAB))

def string_center(cock, second=False):
    a, b = (UNCOCKED2, wp.XB_NUT2) if second else (UNCOCKED, wp.XB_NUT)
    return a.lerp(b, cock)

def string_pose(side, cock, second=False):
    """Поворот и масштаб половинки тетивы (кость от конца плеча к спуску), чтобы её конец пришёл в середину."""
    s = 1 if side == "l" else -1
    tip = wp.XB_TIP2(s) if second else wp.XB_TIP(s)
    nut = wp.XB_NUT2 if second else wp.XB_NUT
    v0, v1 = nut - tip, string_center(cock, second) - tip
    return tip, v0.rotation_difference(v1), v1.length / v0.length

# болт при перезарядке: смещение хвоста от места в желобе и поворот (вокруг хвоста)
_BOLT_KEYS = [  # кадр, смещение, (ось, угол°)
    (R_PICK, Vector((-0.3, 0.63, 0.12)), ((1, 0, 0), 55)),     # колчан у правого бедра (арбалет подтянут к себе)
    (R_PICK + 4, Vector((-0.16, 0.32, 0.08)), ((1, 0.3, 0), 30)),
    (R_ABOVE, Vector((0.0, 0.05, 0.08)), ((1, 0, 0), 4)),
    (R_SEAT, Vector((0.0, 0.0, 0.0)), ((1, 0, 0), 0)),
]

def bolt_reload(f):
    """(смещение хвоста, поворот, масштаб) болта на кадре перезарядки; масштаб 0 — болта нет (улетел)."""
    if f < R_PICK:
        return Vector(), Quaternion(), 0.0
    if f >= R_SEAT:
        return Vector(), Quaternion(), 1.0
    for (f0, o0, r0), (f1, o1, r1) in zip(_BOLT_KEYS, _BOLT_KEYS[1:]):
        if f0 <= f <= f1:
            t = ease((f - f0) / (f1 - f0))
            q0 = Quaternion(Vector(r0[0]).normalized(), math.radians(r0[1]))
            q1 = Quaternion(Vector(r1[0]).normalized(), math.radians(r1[1]))
            return o0.lerp(o1, t), q0.slerp(q1, t), 1.0
    return Vector(), Quaternion(), 1.0

def bolt_hold_point(f):
    """Где на болте рука (в пространстве арбалета) и куда смотрит болт — для хвата правой рукой."""
    off, q, _ = bolt_reload(f)
    d = q @ Vector((0, -1, 0))
    return wp.XB_BOLT + off + d * BOLT_HOLD, d
