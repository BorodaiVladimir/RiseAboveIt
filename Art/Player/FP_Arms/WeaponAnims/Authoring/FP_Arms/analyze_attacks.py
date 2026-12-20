# Разбор удара копья по острию: blender.exe -b FP_Arms_Toon.blend --python analyze_attacks.py -- <action> [out.png]
# По кадрам печатает, где остриё на экране (−1…1 по ширине/высоте кадра FOV 90, 16:9), его скорость, и:
#   «ось»   — угол между движением острия и древком (укол должен идти вдоль древка: ~0°);
#   «плашмя» — угол между движением и плоскостью лезвия (мах должен идти ребром вперёд: ~0°; 90° — бьёт плашмя).
# С out.png рисует путь острия по экрану (точки по кадрам, красные — кадры урона ±1).
import bpy, math, sys
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
name = args[0]
out = args[1] if len(args) > 1 else None
HIT = {"A_FP_Spear_Thrust": 7, "A_FP_Spear_Swing": 9}.get(name, -99)

K = 0.7                                               # weapon_parts.WEAPON_SCALE["Spear"]
TIP = Vector((0.013, -1.64, 0.015)) * K               # остриё (уровень 3), пространство оружия
AXIS = Vector((0, -1, 0))                             # древко к острию
FLAT_N = Vector((0, 0, 1))                            # нормаль плоскости лезвия (лезвие широкое по X, тонкое по Z)
H_TAN, V_TAN = 1.0, 9 / 16

arm = bpy.data.objects["Armature"]
scene = bpy.context.scene
act = bpy.data.actions[name]
arm.animation_data.action = act
f0, f1 = map(int, act.frame_range)
wb = arm.data.bones["weapon"]
pts, hands = [], []
for f in range(f0, f1 + 1):
    scene.frame_set(f)
    hands.append(sum((arm.pose.bones[f"hand_{s}"].head for s in "lr"), Vector()) / 2)
    D = arm.pose.bones["weapon"].matrix @ wb.matrix_local.inverted()
    pts.append((D @ TIP, (D.to_3x3() @ AXIS).normalized(), (D.to_3x3() @ FLAT_N).normalized()))

def scr(p):
    d = -p.y
    return (-p.x / d / H_TAN, p.z / d / V_TAN) if d > 1e-3 else (9, 9)   # x экрана вправо = −X камеры

print(f"ATTACK {name}")
for i, (p, ax, fn) in enumerate(pts):
    f = f0 + i
    v = (pts[min(i + 1, len(pts) - 1)][0] - pts[max(i - 1, 0)][0]) / 2
    sp = v.length * 30
    along = math.degrees(math.acos(max(-1, min(1, abs(v.normalized().dot(ax)))))) if sp > 0.05 else float("nan")
    flat = math.degrees(math.asin(min(1, abs(v.normalized().dot(fn))))) if sp > 0.05 else float("nan")
    sx, sy = scr(p)
    mark = " <— урон" if f == HIT else ""
    print(f"  {f:2d}  экран ({sx:+.2f},{sy:+.2f})  скорость {sp:4.1f} м/с  ось {along:5.1f}°  плашмя {flat:5.1f}°{mark}")

# размах: путь острия по экрану против пути кистей (у маха руками остриё должно уходить заметно дальше кистей)
tip_path = sum((Vector(scr(pts[i + 1][0])) - Vector(scr(pts[i][0]))).length for i in range(len(pts) - 1))
hand_path = sum((Vector(scr(hands[i + 1])) - Vector(scr(hands[i]))).length for i in range(len(hands) - 1))
print(f"  размах: остриё прошло по экрану в {tip_path / max(hand_path, 1e-6):.1f} раза больше кистей")

if out:                                               # рисует системный Python (в Blender нет PIL)
    import json, subprocess
    data = {"name": name, "hit": HIT, "f0": f0, "pts": [list(scr(p)) for p, _, _ in pts]}
    subprocess.run(["python", __file__.replace("analyze_attacks.py", "draw_tip_path.py"), json.dumps(data), out], check=True)
