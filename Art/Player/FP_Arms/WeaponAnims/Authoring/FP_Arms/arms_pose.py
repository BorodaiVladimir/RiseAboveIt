# Общее для анимаций рук (anim_fists.py, anim_weapons.py): оси кистей из сцены, поворот кисти, кулак.
import bpy, math
from mathutils import Matrix, Vector

scene = bpy.context.scene
arm = bpy.data.objects["Armature"]
bones = arm.data.bones
sin, pi = math.sin, math.pi
SIDES = (("l", 1), ("r", -1))
AX = {side: {k: Vector(arm[f"{k}_{side}"]) for k in ("f", "n", "t", "ft")} for side, _ in SIDES}
# запечённые клипы (fix_wrists.settle) выключают IK/Copy Rotation ключом; новые клипы строятся с ними
for _s, _ in SIDES:
    for _b in (f"lowerarm_{_s}", f"hand_{_s}"):
        for _c in arm.pose.bones[_b].constraints:
            _c.influence = 1.0
WRIST = {side: bones[f"hand_{side}"].head_local.copy() for side, _ in SIDES}
FINGERS = ("index", "middle", "ring", "pinky")

def frame_rot(side, f_new, n_new):
    """Поворот кисти из позы покоя в ориентацию (вперёд f_new, ладонь n_new)."""
    a = AX[side]
    f_new = Vector(f_new).normalized()
    n_new = Vector(n_new)
    n_new = (n_new - f_new * n_new.dot(f_new)).normalized()
    sgn = 1 if a["t"].dot(a["f"].cross(a["n"])) > 0 else -1
    t_new = f_new.cross(n_new) * sgn
    M0 = Matrix((a["f"], a["n"], a["t"])).transposed()
    M1 = Matrix((f_new, n_new, t_new)).transposed()
    return (M1 @ M0.inverted()).to_4x4()

def guard_rot(side, s):
    return frame_rot(side, (-s * 0.2, -0.75, 0.55), (-s, 0, -0.2))

def punch_rot(side, s):
    return frame_rot(side, (-s * 0.12, -1, 0.1), (-s * 0.15, 0, -1))

def lerp_m(A, B, t):
    """Интерполяция поворотов через кватернионы."""
    return A.to_quaternion().slerp(B.to_quaternion(), t).to_matrix().to_4x4()

def fist(d, side, c=1.0, thumb=None):
    """Кулак. c — сжатие четырёх пальцев (0 — раскрыты, 1 — кулак), thumb — большого (по умолчанию = c).
    В сжатом кулаке все пальцы стоят в одной зафиксированной позе относительно друг друга —
    никакого «дыхания» пальцев, иначе большой палец проходит сквозь остальные."""
    a = AX[side]
    thumb = c if thumb is None else thumb
    axis = a["f"].cross(a["n"]).normalized()                    # положительный угол — к ладони
    for name in FINGERS:
        for i, ang in enumerate((80, 95, 65)):
            d[f"{name}_{i + 1:02d}_{side}"] = ((0, 0, 0), Matrix.Rotation(math.radians(ang * c), 4, axis))
    # пястная часть уходит вперёд к ладонной стороне, фаланги загибаются вниз поперёк
    # средних фаланг указательного и среднего — снаружи кулака, не сквозь пальцы
    wrap = (a["f"] * 0.6 + a["n"] * 0.75 + a["t"] * 0.05).normalized()
    q = type(a["ft"].rotation_difference(wrap))().slerp(a["ft"].rotation_difference(wrap), thumb)
    d[f"thumb_01_{side}"] = ((0, 0, 0), q.to_matrix().to_4x4())
    th = a["ft"].cross(-a["t"]).normalized()
    for i, ang in ((2, 55), (3, 25)):
        d[f"thumb_{i:02d}_{side}"] = ((0, 0, 0), Matrix.Rotation(math.radians(ang * thumb), 4, th))

