# Доводка запястий: скрутку кисти забирает предплечье (как пронация/супинация в жизни), а не запястье.
#   blender.exe -b <blend> --python fix_wrists.py -- <action,...>          — запечь клипы и сохранить blend
#   из скриптов: from fix_wrists import settle; settle(action_name)
# Почему запекание: IK предплечья (legacy, без полюса) не слушает начальную скрутку кости — он берёт решение
# прошлого кадра, и скрутка уходит в запястье («конфета» на меше). Поэтому:
#   1) считаем клип как есть (IK + Copy Rotation кисти) и снимаем матрицы плеча, предплечья и кисти;
#   2) на каждом кадре подбираем крен предплечья вокруг его оси, при котором запястье ближе всего к норме
#      (wrist.py); кисть в мире и положение локтя/кисти не меняются;
#   3) ключуем кости напрямую, а IK и Copy Rotation в этом клипе выключаем ключом влияния (= 0).
# В FBX уходит видимая поза, так что для UE разницы нет; в blend клип проигрывается без констрейнтов.
import bpy, math, os, sys
from mathutils import Matrix, Vector, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from arms_pose import arm, scene, AX, SIDES
from wrist import wrist_angles_m, violation

CHAIN = ("upperarm", "lowerarm", "hand")

def _cons(side):
    pb = arm.pose.bones
    return [c for c in pb[f"lowerarm_{side}"].constraints if c.type == "IK"] + \
           [c for c in pb[f"hand_{side}"].constraints if c.type == "COPY_ROTATION"]

def constraints_on(on=True):
    for side, _ in SIDES:
        for c in _cons(side):
            c.influence = 1.0 if on else 0.0

ELBOW_TWIST = 80.0      # пронация/супинация предплечья относительно плеча (жизнь ~±80–90°, меш без твист-костей)

def _roll(L, ang):
    """Предплечье, повёрнутое вокруг своей оси (Y кости) — голова и хвост на месте."""
    return L @ Matrix.Rotation(math.radians(ang), 4, "Y")

def _solve(U, L, H, swivel, roll):
    """Локоть разворачивается вокруг оси плечо→запястье (кисть на месте), предплечье докручивается вокруг себя."""
    sh, wr = U.translation.copy(), H.translation.copy()
    S = Matrix.Translation(sh) @ Matrix.Rotation(math.radians(swivel), 4, (wr - sh).normalized()) @ Matrix.Translation(-sh)
    return S @ U, _roll(S @ L, roll)

def _twist(q, axis):
    """Скрутка поворота q вокруг оси axis (swing-twist), градусы."""
    return math.degrees(2 * math.atan2(Vector((q.x, q.y, q.z)).dot(axis), q.w))

def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)

def _elbow_twist(side, U2, L2):
    b = arm.data.bones
    U0, L0 = b[f"upperarm_{side}"].matrix_local.to_3x3(), b[f"lowerarm_{side}"].matrix_local.to_3x3()
    E = ((U2.to_3x3() @ U0.inverted()).inverted() @ (L2.to_3x3() @ L0.inverted())).to_quaternion()
    if E.w < 0:
        E.negate()
    return _twist(E, L0.col[1].normalized())

def _pose_score(side, U, L, H, swivel, roll, prev=None):
    U2, L2 = _solve(U, L, H, swivel, roll)
    a = wrist_angles_m(arm, side, AX, L2, H)
    v = violation(a)
    b = arm.data.bones
    U0, L0 = b[f"upperarm_{side}"].matrix_local.to_3x3(), b[f"lowerarm_{side}"].matrix_local.to_3x3()
    E = ((U2.to_3x3() @ U0.inverted()).inverted() @ (L2.to_3x3() @ L0.inverted())).to_quaternion()
    if E.w < 0:
        E.negate()
    et = _twist(E, L0.col[1].normalized())
    a["elbow"] = et
    v = max(v, abs(et) / ELBOW_TWIST)
    # локоть не должен смотреть вверх: направление локтя от линии плечо—запястье
    sh, wr, el = U2.translation, H.translation, L2.translation
    ax = (wr - sh).normalized()
    off = el - sh
    off = (off - ax * off.dot(ax))
    up = off.normalized().z if off.length > 1e-6 else 0.0
    sc = v + 0.004 * (abs(a["twist"]) + abs(a["dev"]) + 0.5 * abs(a["flex"])) + 0.002 * abs(et) \
        + 0.6 * max(0.0, up + 0.2) + 0.001 * abs(swivel)
    if prev is not None:
        sc += 0.004 * (abs(swivel - prev[0]) + abs(roll - prev[1]))
    return sc, v, a

def _clamp_hand(side, L2, H, limit=0.95):
    """Свободная кисть (ничего не держит): поворот кисти относительно предплечья уменьшается до нормы —
    кисть доворачивается, сколько позволяет запястье. Для кисти на оружии не годится: разошлась бы с рукоятью."""
    b = arm.data.bones
    L0, H0 = b[f"lowerarm_{side}"].matrix_local.to_3x3(), b[f"hand_{side}"].matrix_local.to_3x3()
    carried = L2.to_3x3() @ L0.inverted()
    Q = (carried.inverted() @ (H.to_3x3() @ H0.inverted())).to_quaternion()
    def at(k):
        M = (carried @ Quaternion().slerp(Q, k).to_matrix() @ H0).to_4x4()
        M.translation = H.translation
        return M
    if violation(wrist_angles_m(arm, side, AX, L2, H)) <= limit:
        return H
    lo, hi = 0.0, 1.0
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if violation(wrist_angles_m(arm, side, AX, L2, at(mid))) <= limit else (lo, mid)
    return at(lo)

def settle(name, verbose=True, clamp=()):
    """clamp — стороны, у которых кисть в этом клипе бывает свободной (смена оружия): там запястье ограничивается нормой;
    или {сторона: кадры} — только на этих кадрах (перезарядка: рука между болтом и рукоятью)."""
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    f0, f1 = map(int, act.frame_range)
    pb = arm.pose.bones
    # 1) поза клипа с констрейнтами (если клип уже запекали — ключи влияния сняты заново ниже)
    _drop_influence_keys(act)
    constraints_on(True)
    mats = {}
    miss = (0.0, 0, "")
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        for side, _ in SIDES:
            mats[f, side] = [pb[f"{b}_{side}"].matrix.copy() for b in CHAIN]
            # legacy IK иногда не сходится на отдельном кадре — запекли бы руку мимо цели
            e = (pb[f"lowerarm_{side}"].tail - pb[f"ik_hand_{side}"].head).length
            miss = max(miss, (e, f, side))
    # 2) по кадрам: разворот локтя вокруг оси плечо→кисть (σ) и крен предплечья (ρ).
    #    Кадры, где кисть держит оружие, решаются по очереди: первый — грубая сетка по всему кругу + уточнение,
    #    дальше — окно от предыдущего (после разрыва — весь круг со штрафом за скачок). Кадры, где кисть свободна
    #    (clamp), не решаются: локоть плавно переходит между соседними решёнными кадрами, а запястье
    #    ограничивается нормой (_clamp_hand) — как предплечье само докручивается, пока рука в пути.
    sol = {}
    worst = {s: 0.0 for s, _ in SIDES}

    def full(side, U, L, H, prev):
        gg = [(s_, r_) for s_ in range(-90, 91, 10) for r_ in range(-180, 180, 10)]
        c = min(gg, key=lambda g: _pose_score(side, U, L, H, *g, prev=prev)[0])
        gg = [(c[0] + ds, c[1] + dr) for ds in range(-8, 9, 2) for dr in range(-8, 9, 2)]
        return min(((g,) + _pose_score(side, U, L, H, *g, prev=prev) for g in gg), key=lambda r: r[1])

    for side, _ in SIDES:
        is_free = lambda f: side in clamp and (not isinstance(clamp, dict) or f in clamp[side])
        prev, prev_f = None, None
        for f in range(f0, f1 + 1):
            if is_free(f):
                continue
            U, L, H = mats[f, side]
            if prev is None or f - prev_f > 1:
                best = full(side, U, L, H, prev)
            else:
                ps, pr = prev
                grid = [(ps + ds, pr + dr) for ds in range(-12, 13, 2) for dr in range(-20, 21, 2)]
                best = min(((g,) + _pose_score(side, U, L, H, *g, prev=prev) for g in grid), key=lambda r: r[1])
                if best[2] > 1.0:
                    # окно от прошлого кадра застряло в плохой ветке — ищем заново (со штрафом за скачок)
                    alt = full(side, U, L, H, prev)
                    if alt[2] < best[2] - 0.3:
                        best = alt
            prev, prev_f = best[0], f
            sol[f, side] = prev
            worst[side] = max(worst[side], best[2])
            if os.environ.get("SETTLE_DEBUG"):
                print("SOL", side, f, prev, round(best[2], 2), {k: round(v) for k, v in best[3].items()})
        # свободные кадры: σ, ρ — плавно между соседями, кисть — в пределах нормы
        free = [f for f in range(f0, f1 + 1) if is_free(f)]
        for f in free:
            lo = max((g for g in range(f0, f) if (g, side) in sol), default=None)
            hi = min((g for g in range(f + 1, f1 + 1) if (g, side) in sol), default=None)
            if lo is None and hi is None:
                U, L, H = mats[f, side]
                s_ = full(side, U, L, H, None)[0]
            elif lo is None or hi is None:
                s_ = sol[(lo if hi is None else hi), side]
            else:
                u = ease((f - lo) / (hi - lo))
                s_ = tuple(x + (y - x) * u for x, y in zip(sol[lo, side], sol[hi, side]))
            sol[f, side] = s_
        for f in free:
            U, L, H = mats[f, side]
            U2, L2 = _solve(U, L, H, *sol[f, side])
            mats[f, side][2] = _clamp_hand(side, L2, H)
            v = max(violation(wrist_angles_m(arm, side, AX, L2, mats[f, side][2])), abs(_elbow_twist(side, U2, L2)) / ELBOW_TWIST)
            worst[side] = max(worst[side], v)
            if os.environ.get("SETTLE_DEBUG"):
                print("FREE", side, f, tuple(round(x) for x in sol[f, side]), round(v, 2))
    # 3) запекание: констрейнты выключены, кости ставим матрицами от родителя к ребёнку
    constraints_on(False)
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        for side, _ in SIDES:
            U, L, H = mats[f, side]
            U2, L2 = _solve(U, L, H, *sol[f, side])
            for b, M in zip(CHAIN, (U2, L2, H)):
                p = pb[f"{b}_{side}"]
                p.matrix = M
                bpy.context.view_layer.update()
                p.keyframe_insert("rotation_quaternion", frame=f)
                p.keyframe_insert("location", frame=f)
    for side, _ in SIDES:
        for c in _cons(side):
            c.keyframe_insert("influence", frame=f0)
    constraints_on(True)       # следующие клипы в этом запуске строятся уже с IK
    if verbose:
        print(f"SETTLE {name}: худшее запястье l x{worst['l']:.2f}, r x{worst['r']:.2f} (≤ 1 — в норме); "
              f"IK мимо цели до {miss[0] * 100:.1f} см (кадр {miss[1]}, {miss[2]})")
    return worst

def _drop_influence_keys(act):
    """Убрать ключи влияния констрейнтов из клипа (Blender 5: каналы лежат в слотах/слоях)."""
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in [fc for fc in bag.fcurves if fc.data_path.endswith(".influence")]:
                    bag.fcurves.remove(fc)
    for fc in [fc for fc in getattr(act, "fcurves", []) if fc.data_path.endswith(".influence")]:
        act.fcurves.remove(fc)

if __name__ == "__main__" and "--" in sys.argv:
    for n in sys.argv[sys.argv.index("--") + 1].split(","):
        settle(n)
    bpy.ops.wm.save_mainfile()
