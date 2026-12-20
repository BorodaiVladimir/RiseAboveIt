# Анимации рук в движении (задача #21): blender.exe -b FP_Arms.blend --python anim_move.py [-- имя_клипа ...]
# Для кулаков, копья и арбалета, по 6 клипов на оружие:
#   A_FP_<W>_Walk (30, цикл: два шага, касания на 0 и 15), A_FP_<W>_Run (20, цикл, оружие в походное положение),
#   A_FP_<W>_Jump (10, толчок → поза в воздухе), A_FP_<W>_Fall (30, цикл в воздухе, начинается с конца Jump),
#   A_FP_<W>_Land (14, удар о землю → стойка), A_FP_<W>_Hit (16, игрок получил урон: оружие отбрасывает → стойка).
# Всё строится одним способом: стойка оружия (из anim_weapons.py / кулаков из anim_fists.py) + общее смещение
# и поворот вокруг точки между кистями. Кисти, как и в остальных клипах, идут к точкам хвата через IK.
import bpy, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(bpy.data.filepath)
WANT = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
# anim_weapons.py — как библиотека: определения хватов, стоек, pose/export; его собственные клипы не пересобираем
sys.argv = [a for a in sys.argv if a != "--"][:1] + ["--", "__none__"]
exec(open(os.path.join(HERE, "anim_weapons.py"), encoding="utf-8").read())

# ---------------------------------------------------------------- общий слой движения
cos = math.cos
P0 = Vector((0.0, -0.42, -0.2))              # точка между кистями (камера в 0, −Y вперёд, −X вправо, +Z вверх)
ZERO = (0, 0, 0, 0, 0, 0)

def M(p):
    """p = (tx, ty, tz, pitch, yaw, roll): сдвиг в метрах и поворот в градусах вокруг P0 (pitch + опускает нос)."""
    return Matrix.Translation(p[:3]) @ about(P0, rigkit.rot(*p[3:]))

def add(a, b, k=1.0):
    return tuple(x + y * k for x, y in zip(a, b))

def keyed(keys, f):
    """keys: [(кадр, p)] → p в кадре f, сглаженно."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if f0 <= f <= f1:
            u = ease((f - f0) / (f1 - f0))
            return tuple(x + (y - x) * u for x, y in zip(a, b))
    return keys[-1][1]

def bob(f, L, k):
    """Шаг: вбок за цикл (два шага), вниз на каждом касании (кадры 0 и L/2), лёгкий крен и рыскание за шагом."""
    ph = 2 * pi * f / L
    return (0.010 * k * sin(ph), 0.004 * k * cos(2 * ph), -0.006 * k * (1 + cos(2 * ph)),
            1.2 * k * sin(2 * ph + 0.6), 1.5 * k * sin(ph), 2.0 * k * sin(ph))

# Походное положение на бегу — своё у каждого оружия
CARRY = {
    "Fists":    (0.0, 0.05, -0.05, 4, 0, 0),
    "Spear":    (-0.03, 0.07, -0.07, 6, 16, 14),       # копьё к себе и вправо, остриё чуть вниз-влево
    "Crossbow": (-0.02, 0.09, -0.09, 16, 8, -16),      # арбалет носом вниз и завалом внутрь
}
AIR = (0.0, 0.015, -0.045, -4, 0, 0)                   # в воздухе руки «отстают» вниз, нос оружия выше

CLIPS = {   # клип: (длина, функция кадра → p, цикл ли)
    "Walk": (30, lambda f, W: bob(f, 30, 1.0), True),
    "Run":  (20, lambda f, W: add(CARRY[W], bob(f, 20, 2.4)), True),
    "Jump": (10, lambda f, W: keyed([(0, ZERO), (3, (0, 0.01, -0.03, 3, 0, 0)), (10, AIR)], f), False),
    "Fall": (30, lambda f, W: add(AIR, (0, 0, 0.006 * sin(2 * pi * f / 30), 0.8 * sin(2 * pi * f / 30 + 1), 0, 1.2 * sin(2 * pi * f / 30))), True),
    "Land": (14, lambda f, W: keyed([(0, AIR), (3, (0, 0.02, -0.09, 6, 0, 0)), (8, (0, -0.005, 0.008, -1.5, 0, 0)), (14, ZERO)], f), False),
    "Hit":  (16, lambda f, W: keyed([(0, ZERO), (2, (0.006, 0.07, -0.04, -10, 6, -8)), (6, (0.003, 0.03, -0.02, -4, 2, -3)),
                                      (11, (0, -0.004, 0.004, 1, 0, 0.5)), (16, ZERO)], f), False),
}

# ---------------------------------------------------------------- копьё и арбалет
STANCE = {
    "Spear":    (SP_W, lambda: {"l": sp_left(), "r": sp_right()}, SP_CLAV, 1.0),
    "Crossbow": (XB_W, lambda: {"l": xb_left(), "r": xb_right()}, XB_CLAV, 0.8),
}

def weapon_clip(W, clip):
    L, fn, loop = CLIPS[clip]
    Wst, holds, clav, amp = STANCE[W]
    name = f"A_FP_{W}_{clip}"
    k = rigkit.Keyer(arm, name)
    for f in range(L + 1):
        s = sway(f, L, amp * 0.3) if loop else Matrix()     # дыхание поверх, с периодом клипа — цикл не рвётся
        k.pose(f, pose(f, M(fn(f, W)) @ s @ Wst, holds(), clav))
    export(name, L)

# ---------------------------------------------------------------- кулаки (стойка из anim_fists.py)
GUARD_OFF = {"l": Vector((-0.025, -0.02, 0.06)), "r": Vector((0.025, -0.02, 0.06))}

def fists_base(f, length, breathe):
    ph = 2 * pi * f / length
    d = {}
    for side, s in SIDES:
        off = GUARD_OFF[side] + Vector((s * 0.004 * sin(ph + s), 0.004 * sin(2 * ph), 0.008 * sin(ph + 0.5 * s))) * breathe
        d[f"ik_hand_{side}"] = (off, guard_rot(side, s) @ rigkit.rot(2 * sin(ph) * breathe, 0, 0))
        fist(d, side, 1.0)
    return d

def fists_clip(clip):
    L, fn, loop = CLIPS[clip]
    name = f"A_FP_Fists_{clip}"
    k = rigkit.Keyer(arm, name)
    for f in range(L + 1):
        d = fists_base(f, L, 0.3 if loop else 0.0)
        Mg = M(fn(f, "Fists"))
        for side, s in SIDES:
            Ms = Mg
            if clip == "Run":                                # на бегу кулаки работают попеременно
                ph = 2 * pi * f / L + (0 if side == "l" else pi)
                Ms = Mg @ M((0, 0.035 * sin(ph), 0.025 * sin(ph), -6 * sin(ph), 0, 0))
            off, R = d[f"ik_hand_{side}"]
            wrist = Ms @ (WRIST[side] + Vector(off))
            d[f"ik_hand_{side}"] = (tuple(wrist - WRIST[side]), Ms.to_quaternion().to_matrix().to_4x4() @ R)
        k.pose(f, d)
    from fix_wrists import settle
    settle(name)                 # как у всех клипов: запястья в норме, поза запечена (fix_wrists.py)
    rigkit.export_anim(scene, arm, "SK_FP_Arms", os.path.join(HERE, name + ".fbx"), L)
    print(f"MOVE {name}: {L} кадров")

for W in ("Fists", "Spear", "Crossbow"):
    for clip in CLIPS:
        if WANT and f"A_FP_{W}_{clip}" not in WANT:
            continue
        fists_clip(clip) if W == "Fists" else weapon_clip(W, clip)

arm.animation_data.action = bpy.data.actions["A_FP_Fists_Idle"]
bpy.ops.wm.save_mainfile()
print("MOVE: done")
