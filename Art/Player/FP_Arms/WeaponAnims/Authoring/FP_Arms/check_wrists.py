# Проверка запястий: blender.exe -b <blend> --python check_wrists.py -- <action,...> [шаг]
# По каждому клипу — худший кадр по каждой руке: сгиб/разгиб, отклонение, скрутка (см. wrist.py) и PASS/FAIL.
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from arms_pose import arm, scene, AX, SIDES
from wrist import wrist_angles, violation
args = sys.argv[sys.argv.index("--") + 1:]
step = int(args[1]) if len(args) > 1 else 1
bad = 0
for name in args[0].split(","):
    act = bpy.data.actions[name]
    arm.animation_data.action = act
    f0, f1 = map(int, act.frame_range)
    worst = {s: (0.0, 0, None) for s, _ in SIDES}
    for f in range(f0, f1 + 1, step):
        scene.frame_set(f)
        for s, _ in SIDES:
            a = wrist_angles(arm, s, AX)
            v = violation(a)
            if v >= worst[s][0]:
                worst[s] = (v, f, a)
    for s, (v, f, a) in worst.items():
        ok = v <= 1.0
        bad += not ok
        print(f"WRIST {name} {s}: {'PASS' if ok else 'FAIL'} x{v:.2f} кадр {f}  сгиб {a['flex']:+.0f}° откл {a['dev']:+.0f}° скрутка {a['twist']:+.0f}°")
print("WRIST", "PASS" if not bad else f"FAIL ({bad})")
