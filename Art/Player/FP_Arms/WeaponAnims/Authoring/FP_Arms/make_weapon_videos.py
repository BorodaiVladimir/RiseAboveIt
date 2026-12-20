# Ролик рук с оружием: python FP_Arms/make_weapon_videos.py  (после preview_weapons.py по всем A_FP_*)
# FP_Arms/FP_Weapons_All.mp4: слева вид из игры (FOV 90), справа сбоку; удары и смена оружия повторяются в замедлении ×0.5.
# Смена оружия склеена так, как её будет играть игра: Unequip старого → Equip нового встык.
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = "C\\:/Windows/Fonts/arialbd.ttf"
CLIPS = [  # [анимации встык], подпись, повторить замедленно
    (["A_FP_Fists_Idle"], "Кулаки: стойка", False),
    (["A_FP_Fists_Jab_L"], "Кулаки: джеб левой (удар на кадре 5)", True),
    (["A_FP_Fists_Cross_R"], "Кулаки: прямой правой (удар на кадре 8)", True),
    (["A_FP_Fists_Unequip", "A_FP_Spear_Equip"], "Смена: кулаки → копьё (Fists_Unequip + Spear_Equip)", True),
    (["A_FP_Spear_Idle"], "Копьё: стойка", False),
    (["A_FP_Spear_Thrust"], "Копьё: укол (урон на кадре 7)", True),
    (["A_FP_Spear_Swing"], "Копьё: мах (урон на кадре 9)", True),
    (["A_FP_Spear_Unequip", "A_FP_Crossbow_Equip"], "Смена: копьё → арбалет (Spear_Unequip + Crossbow_Equip)", True),
    (["A_FP_Crossbow_Idle"], "Арбалет: стойка", False),
    (["A_FP_Crossbow_Fire"], "Арбалет: выстрел (болт вылетает на кадре 1)", True),
    (["A_FP_Crossbow_Reload"], "Арбалет: перезарядка (болт в желобе на кадре 44)", False),
    (["A_FP_Crossbow_Unequip", "A_FP_Fists_Equip"], "Смена: арбалет → кулаки (Crossbow_Unequip + Fists_Equip)", True),
]

REVIEW = [  # ролик правок 22.12: хваты, запястья, удары без обрубков рук (python make_weapon_videos.py review)
    (["A_FP_Spear_Idle"], "Копьё: новый хват — задняя у бедра, кулаки сверху, большие пальцы к острию", False),
    (["A_FP_Spear_Thrust"], "Копьё: укол — замах, толчок задней, древко скользит в передней (урон 7)", True),
    (["A_FP_Spear_Swing"], "Копьё: мах справа налево корпусом (урон 9)", True),
    (["A_FP_Spear_Walk"], "Копьё: шаг", False),
    (["A_FP_Spear_Run"], "Копьё: бег", False),
    (["A_FP_Crossbow_Idle"], "Арбалет: хват — рукоять наискосок по ладони, левая под ложем", False),
    (["A_FP_Crossbow_Fire"], "Арбалет: выстрел (кадр 1)", True),
    (["A_FP_Fists_Jab_L"], "Кулаки: джеб — скрутку кисти забрало предплечье", True),
    (["A_FP_Fists_Cross_R"], "Кулаки: прямой правой", True),
]
SPEAR = [  # удары копья v3 (python make_weapon_videos.py spear)
    (["A_FP_Spear_Idle"], "Копьё: стойка", False),
    (["A_FP_Spear_Thrust"], "Укол: доворот на прицел и замах → удар строго вдоль древка, остриё в прицел (урон 7)", True),
    (["A_FP_Spear_Swing"], "Мах: замах вправо → дуга корпусом через прицел влево-вниз, ребром лезвия (урон 9)", True),
]
if len(sys.argv) > 1 and sys.argv[1] == "review":
    CLIPS = REVIEW
elif len(sys.argv) > 1 and sys.argv[1] == "spear":
    CLIPS = SPEAR

def frames(act, view):
    d = os.path.join(HERE, "preview", f"{act}_{view}")
    return [os.path.join(d, f) for f in sorted(os.listdir(d))]

tmp = tempfile.mkdtemp()
clips = []
for n, (acts, label, slow) in enumerate(CLIPS):
    seq = {}
    for view in ("fp", "side"):                     # кадры встык; на стыке последний кадр первой = первый второй — один выкидываем
        d = os.path.join(tmp, f"{n}_{view}")
        os.makedirs(d)
        fl = []
        for i, act in enumerate(acts):
            fl += frames(act, view)[1 if i else 0:]
        for i, f in enumerate(fl):
            shutil.copy(f, os.path.join(d, f"f_{i:04d}.png"))
        seq[view] = d
    for speed in ((1, 2) if slow else (1,)):
        txt = os.path.join(tmp, f"{n}_{speed}.txt")
        with open(txt, "w", encoding="utf-8") as f:
            f.write(label + ("   ×0.5" if speed == 2 else ""))
        tf = txt.replace("\\", "/").replace(":", "\\:")
        out = os.path.join(tmp, f"{n}_{speed}.mp4")
        vf = (f"[0][1]hstack,setpts={speed}*PTS,tpad=stop_mode=clone:stop_duration=0.5,"
              f"drawbox=x=0:y=0:w=iw:h=40:color=black@0.55:t=fill,"
              f"drawtext=fontfile='{FONT}':textfile='{tf}':x=14:y=9:fontsize=22:fontcolor=0xffe36b")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-start_number", "0", "-i", seq["fp"] + "/f_%04d.png",
                        "-framerate", "30", "-start_number", "0", "-i", seq["side"] + "/f_%04d.png",
                        "-filter_complex", vf, "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", out], check=True)
        clips.append(out)
lst = os.path.join(tmp, "list.txt")
with open(lst, "w", encoding="utf-8") as f:
    f.writelines(f"file '{c}'\n" for c in clips)
out = os.path.join(HERE, {id(REVIEW): "FP_Arms_Review.mp4", id(SPEAR): "FP_Spear_Attacks.mp4"}.get(id(CLIPS), "FP_Weapons_All.mp4"))
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print("VIDEO", out)
