# Углы запястья по позе (общая часть для check_wrists.py и подбора хватов в anim_weapons.py).
# Кисть сравнивается с предплечьем: какой поворот кисть делает сверх того, что несёт предплечье.
#   flex  — сгиб к ладони (+) / разгиб (−);  dev — отклонение к большому пальцу (+, радиальное) / к мизинцу (−);
#   twist — скрутка вокруг оси кисти (её делает предплечье, в запястье её быть не должно: на меше это «конфета»).
# Нормы (анатомия: сгиб до 70–80°, разгиб до 60–70°, к большому до 15–20°, к мизинцу до 30–40°, скрутка = 0),
# с запасом под низкополигональный меш без твист-костей:
import math
from mathutils import Vector

LIMITS = {"flex": 45.0, "ext": 40.0, "rad": 15.0, "uln": 25.0, "twist": 25.0}

def wrist_angles(arm, side, AX):
    """Углы запястья руки side для текущей (уже вычисленной) позы арматуры."""
    pb = arm.pose.bones
    return wrist_angles_m(arm, side, AX, pb[f"lowerarm_{side}"].matrix, pb[f"hand_{side}"].matrix)

def wrist_angles_m(arm, side, AX, Lm, Hm):
    """То же по матрицам предплечья и кисти в пространстве арматуры (для подбора без пересчёта сцены)."""
    L0, H0 = arm.data.bones[f"lowerarm_{side}"].matrix_local, arm.data.bones[f"hand_{side}"].matrix_local
    carried = (Lm.to_3x3() @ L0.to_3x3().inverted())             # поворот, который несёт предплечье
    actual = (Hm.to_3x3() @ H0.to_3x3().inverted())              # поворот кисти
    Q = carried.inverted() @ actual                              # сверх предплечья, в осях покоя
    a = AX[side]
    f, n = Vector(a["f"]).normalized(), Vector(a["n"]).normalized()
    n = (n - f * n.dot(f)).normalized()
    t = f.cross(n)                                               # третья ось кисти
    thumb_sign = 1.0 if Vector(a["ft"]).dot(t) > 0 else -1.0     # куда в покое смотрит большой палец
    f2, n2 = Q @ f, Q @ n
    # через atan2 от оси предплечья: кисть, вывернутая назад (f2 ≈ −f), даёт ±180°, а не «ноль» как у asin
    flex = math.degrees(math.atan2(f2.dot(n), f2.dot(f)))
    dev = math.degrees(math.atan2(f2.dot(t), f2.dot(f))) * thumb_sign
    # скрутка: убираем «качание» оси кисти (swing) и смотрим, на сколько повернулась ладонь вокруг оси
    swing = f.rotation_difference(f2)
    n_sw = swing @ n
    tw = math.degrees(math.atan2(n_sw.cross(n2).dot(f2), n_sw.dot(n2)))
    return {"flex": flex, "dev": dev, "twist": tw}

def violation(ang):
    """Насколько поза выходит за нормы (0 — в норме), в долях нормы — для подбора и проверки."""
    f, d, t = ang["flex"], ang["dev"], abs(ang["twist"])
    v = max(f / LIMITS["flex"] if f > 0 else -f / LIMITS["ext"],
            d / LIMITS["rad"] if d > 0 else -d / LIMITS["uln"],
            t / LIMITS["twist"])
    return v
