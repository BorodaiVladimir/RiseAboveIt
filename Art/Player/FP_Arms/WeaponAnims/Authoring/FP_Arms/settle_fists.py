# Кулаки без перестройки (одобренные клипы с выносом, PunchReach/): запечь запястья и перевыгрузить FBX.
#   blender.exe -b FP_Arms_Toon.blend --python settle_fists.py
# Движение кулаков не меняется — fix_wrists.settle только докручивает предплечья (скрутка уходит из запястья).
import bpy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "Shared"))
import rigkit
from arms_pose import arm, scene
from fix_wrists import settle

CLIPS = {"A_FP_Fists_Idle": [], "A_FP_Fists_Equip": [], "A_FP_Fists_Unequip": [],
         "A_FP_Fists_Jab_L": [("Impact", 5)], "A_FP_Fists_Cross_R": [("Impact", 8)]}

for name, markers in CLIPS.items():
    settle(name)
    length = int(bpy.data.actions[name].frame_range[1])
    rigkit.export_anim(scene, arm, "SK_FP_Arms", os.path.join(HERE, name + ".fbx"), length, markers=markers)

arm.animation_data.action = bpy.data.actions["A_FP_Fists_Idle"]
scene.name = "FP_Arms"
bpy.ops.wm.save_mainfile()
print("FISTS: done")
