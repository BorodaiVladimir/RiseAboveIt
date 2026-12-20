# Подбор хвата по запястью: blender.exe -b FP_Arms_Toon.blend --python search_grip.py -- <spear|crossbow>
# Ладонь может лечь на древко под любым углом (φ — поворот хвата вокруг оси древка), а древко идёт по ладони
# наискосок (ψ — наклон оси хвата в плоскости ладони). Для каждой пары решаем IK стойки, подбираем скрутку
# предплечья и печатаем лучшие варианты по каждой руке (углы запястья — wrist.py).
import bpy, math, os, sys
from mathutils import Matrix, Quaternion

HERE = os.path.dirname(bpy.data.filepath)
WEAPON = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "spear"
sys.argv = [a for a in sys.argv if a != "--"][:1] + ["--", "__none__"]
exec(open(os.path.join(HERE, "anim_weapons.py"), encoding="utf-8").read())
from fix_wrists import _pose_score

def turned(h, phi, psi):
    t, n = h.t.normalized(), h.n.normalized()
    n1 = Matrix.Rotation(math.radians(phi), 3, t) @ n
    t1 = Matrix.Rotation(math.radians(psi), 3, n1) @ t
    return Hold(h.p, t1, n1, h.c, h.palm, h.th)

if WEAPON == "spear":
    if os.environ.get("SP_REAR"):          # проба раскладки: SP_REAR="x,y,z" SP_DIR="x,y,z" SP_Y_R=0.5
        SP_REAR = Vector(map(float, os.environ["SP_REAR"].split(",")))
        SP_DIR = Vector(map(float, os.environ["SP_DIR"].split(","))).normalized()
        SP_Y_R = float(os.environ.get("SP_Y_R", SP_Y_R))
        SP_W = Matrix.Translation(SP_REAR) @ look(SP_DIR) @ Matrix.Translation(-shaft(SP_Y_R))
        print("LAYOUT", SP_REAR, SP_DIR, "front", SP_W @ shaft(0.0))
    # φ/ψ — поправки к текущим хватам sp_left/sp_right
    W, base, clav = SP_W, {"l": sp_left(), "r": sp_right(SP_Y_R)}, SP_CLAV
    space = {"l": (range(-180, 180, 15), (-25, -10, 0, 10, 25)), "r": (range(-180, 180, 15), (-25, -10, 0, 10, 25))}
else:
    W, base, clav = XB_W, {"l": xb_left(), "r": xb_right()}, XB_CLAV
    space = {"l": (range(-90, 31, 15), (10, 25, 40, 55)), "r": ((0,), (-50, -40, -30, -25, -20))}

k = rigkit.Keyer(arm, "__grip_search")
res = {"l": [], "r": []}
for side in os.environ.get("GRIP_SIDES", "lr"):
    phis, psis = space[side]
    for phi in phis:
        for psi in psis:
            holds = dict(base)
            holds[side] = turned(base[side], phi, psi)
            k.pose(0, pose(0, W, holds, clav))
            scene.frame_set(0)
            # как в fix_wrists.settle: позу даёт IK, крен предплечья подбирается поверх (запекание)
            pb = arm.pose.bones
            U, L, H = (pb[f"{b}_{side}"].matrix.copy() for b in ("upperarm", "lowerarm", "hand"))
            best = None
            for sw in range(-90, 91, 15):
                for tw in range(-180, 180, 10):
                    sc, v, a = _pose_score(side, U, L, H, sw, tw)
                    if best is None or sc < best[0]:
                        best = (sc, v, (sw, tw), a)
            target, palm = TARGETS[0][side]
            got = pb[f"hand_{side}"].matrix @ bones[f"hand_{side}"].matrix_local.inverted() @ hole_rest(side, palm)
            best[3]["reach"] = (got - target).length * 100
            TARGETS.clear()
            res[side].append((best[0], best[1], phi, psi, best[2], best[3]))
    res[side].sort(key=lambda r: r[0])
    for sc, v, phi, psi, tw, a in res[side][:8]:
        print(f"GRIP {WEAPON} {side}: x{v:.2f} φ {phi:+4d} ψ {psi:+3d} локоть σ{tw[0]:+4d} ρ{tw[1]:+4d}  сгиб {a['flex']:+.0f} откл {a['dev']:+.0f} скрутка {a['twist']:+.0f} в локте {a['elbow']:+.0f}  недотяг {a['reach']:.1f} см")
print("DONE"); bpy.data.actions.remove(bpy.data.actions["__grip_search"])
