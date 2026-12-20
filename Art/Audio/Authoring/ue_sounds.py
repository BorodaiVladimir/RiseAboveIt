# Звуки в проект (UE 5.8, без окна): импорт WAV в /Game/RiseAboveIt/Audio, классы громкости, затухание,
# метки PlaySound на анимациях (отдельная дорожка «Sound»; при повторном запуске дорожка пересоздаётся).
import unreal, os, json, glob
E = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
AL = unreal.AnimationLibrary
LIB = os.environ["RAI_SOUND_LIB"]
A = "/Game/RiseAboveIt/Audio"
rep = {"imported": 0, "notifies": 0, "anims": [], "errors": []}
log = lambda s: unreal.log(f"[Snd] {s}")

def ensure(name, path, cls, factory):
    p = f"{path}/{name}"
    return E.load_asset(p) if E.does_asset_exist(p) else AT.create_asset(name, path, cls, factory)

# ---------- классы и затухание
SC = {n: ensure(n, f"{A}/Classes", unreal.SoundClass, unreal.SoundClassFactory()) for n in ("SC_SFX", "SC_Music", "SC_UI", "SC_Voice")}
att = ensure("ATT_World", f"{A}/Classes", unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
s = att.get_editor_property("attenuation")
s.set_editor_property("attenuation_shape_extents", unreal.Vector(400, 0, 0))   # до 4 м — без затухания
s.set_editor_property("falloff_distance", 3600.0)                              # дальше — тише до 40 м
att.set_editor_property("attenuation", s)
for o in list(SC.values()) + [att]:
    E.save_loaded_asset(o, False)

# ---------- импорт
files = sorted(glob.glob(os.path.join(LIB, "**", "*.wav"), recursive=True))
tasks = []
for f in files:
    rel = os.path.relpath(os.path.dirname(f), LIB).replace("\\", "/")
    t = unreal.AssetImportTask()
    for k, v in dict(filename=f, destination_path=f"{A}/{rel}", automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    tasks.append(t)
AT.import_asset_tasks(tasks)
W = {}
for f in files:
    rel = os.path.relpath(os.path.dirname(f), LIB).replace("\\", "/")
    name = os.path.splitext(os.path.basename(f))[0]
    w = E.load_asset(f"{A}/{rel}/{name}")
    if not isinstance(w, unreal.SoundWave):
        rep["errors"].append(f"не импортировался {rel}/{name}"); continue
    top = rel.split("/")[0]
    if top == "Music":
        w.set_editor_property("looping", True)
        w.set_editor_property("sound_class_object", SC["SC_Music"])
    elif top == "UI":
        w.set_editor_property("sound_class_object", SC["SC_UI"])
    else:
        w.set_editor_property("sound_class_object", SC["SC_Voice"] if "Hurt" in name and top == "Player" else SC["SC_SFX"])
        if top not in ("Player", "Weapons"):          # руки и игрок — у камеры, без затухания
            w.set_editor_property("attenuation_settings", att)
    E.save_loaded_asset(w, False)
    W[name] = w
    rep["imported"] += 1

# ---------- метки на анимациях: (анимация, [(время, звук, громкость, высота)])
FPE = "/Game/FirstPerson/Enemy"
M = "/Game/RiseAboveIt/Mobs"
WP = "/Game/RiseAboveIt/Weapons"
FA = "/Game/RiseAboveIt/Player/FP_Arms"
RC = "/Game/RiseAboveIt/RoachCrafter"
N = {
    f"{FPE}/Tick/A_Tick_Walk": [(0.07, "S_Tick_Step_01", .45, 1.0), (0.27, "S_Tick_Step_02", .4, 1.05), (0.47, "S_Tick_Step_03", .45, .97), (0.67, "S_Tick_Step_04", .4, 1.03)],
    f"{FPE}/Tick/A_Tick_Idle": [(1.4, "S_Tick_Chitter_01", .35, 1.0)],
    f"{FPE}/Tick/A_Tick_Attack": [(0.12, "S_Tick_Chitter_02", .6, 1.1), (0.42, "S_Tick_Bite_01", 1.0, 1.0)],
    f"{FPE}/Tick/A_Tick_Hit": [(0.0, "S_Tick_Hurt_01", 1.0, 1.0)],
    f"{FPE}/Tick/A_Tick_Death": [(0.02, "S_Tick_Death_01", 1.0, 1.0), (1.0, "S_Tick_BodyFall_01", .8, 1.0)],
    f"{FPE}/Mosquito/A_Mosquito_Fly": [(0.0, "S_Mosquito_Buzz_01", .55, 1.05)],
    f"{FPE}/Mosquito/A_Mosquito_Hover": [(0.0, "S_Mosquito_Buzz_01", .5, 1.0)],
    f"{FPE}/Mosquito/A_Mosquito_Attack_Dive": [(0.15, "S_Mosquito_DiveBuzz_01", .9, 1.0), (0.48, "S_Mosquito_Bite_01", 1.0, 1.0)],
    f"{FPE}/Mosquito/A_Mosquito_Attack_Spit": [(0.4, "S_Mosquito_Bite_01", .9, 1.2)],
    f"{FPE}/Mosquito/A_Mosquito_Hit": [(0.0, "S_Mosquito_Hurt_01", 1.0, 1.0)],
    f"{FPE}/Mosquito/A_Mosquito_Death": [(0.02, "S_Mosquito_Death_01", 1.0, 1.0), (1.1, "S_Mosquito_BodyFall_01", .7, 1.0)],
    f"{M}/FrogBoss/A_FrogBoss_Idle": [(2.0, "S_FrogBoss_Croak_01", .7, 1.0)],
    f"{M}/FrogBoss/A_FrogBoss_Attack_Tongue": [(0.15, "S_FrogBoss_Croak_02", .8, 1.0), (0.6, "S_FrogBoss_TongueLash_01", 1.0, 1.0), (1.1, "S_FrogBoss_TongueSlurp_01", .8, 1.0)],
    f"{M}/FrogBoss/A_FrogBoss_Death": [(0.05, "S_FrogBoss_Death_01", 1.0, 1.0), (1.1, "S_FrogBoss_BodyFall_01", 1.0, 1.0)],
    f"{M}/Toad/A_Toad_Idle": [(1.5, "S_Toad_Croak_01", .6, 1.0)],
    f"{M}/Toad/A_Toad_Move": [(0.5, "S_Toad_Step_01", .6, 1.0), (1.3, "S_Toad_Step_02", .6, 1.0)],
    f"{M}/Toad/A_Toad_Attack_Tongue": [(0.15, "S_Toad_Croak_02", .7, 1.0), (0.6, "S_Toad_TongueLash_01", 1.0, 1.0)],
    f"{M}/Toad/A_Toad_Hit": [(0.0, "S_Toad_Hurt_01", 1.0, 1.0)],
    f"{M}/Toad/A_Toad_Death": [(0.05, "S_Toad_Death_01", 1.0, 1.0)],
    f"{M}/Snake/A_Snake_Idle": [(2.5, "S_Snake_Hiss_01", .35, 1.0)],
    f"{M}/Snake/A_Snake_Move": [(0.0, "S_Snake_Slither_01", .5, 1.0), (1.0, "S_Snake_Slither_02", .5, 1.0)],
    f"{M}/Snake/A_Snake_Coil_Enter": [(0.3, "S_Snake_Hiss_01", .8, 1.05)],
    f"{M}/Snake/A_Snake_Attack_Bite": [(0.2, "S_Snake_Hiss_01", .7, 1.1), (0.55, "S_Snake_Bite_01", 1.0, 1.0)],
    f"{M}/Snake/A_Snake_Attack_Combo": [(0.55, "S_Snake_Bite_01", 1.0, 1.0), (1.6, "S_Snake_Bite_01", 1.0, 1.1)],
    f"{M}/Snake/A_Snake_Hit": [(0.0, "S_Snake_Hurt_01", 1.0, 1.0)],
    f"{M}/Snake/A_Snake_Hit_Move": [(0.0, "S_Snake_Hurt_01", 1.0, 1.0)],
    f"{M}/Snake/A_Snake_Death": [(0.05, "S_Snake_Death_01", 1.0, 1.0)],
    f"{M}/Snake/A_Snake_Death_Move": [(0.05, "S_Snake_Death_01", 1.0, 1.0)],
    f"{M}/Lizard/A_Lizard_Move": [(0.2, "S_Lizard_Step_01", .6, 1.0), (0.8, "S_Lizard_Step_02", .6, 1.0), (1.4, "S_Lizard_Step_03", .6, 1.0), (2.0, "S_Lizard_Step_01", .6, .95)],
    f"{M}/Lizard/A_Lizard_Attack_Bite": [(0.4, "S_Lizard_Roar_01", .7, 1.0), (0.9, "S_Lizard_Bite_01", 1.0, 1.0)],
    f"{M}/Lizard/A_Lizard_Hit": [(0.0, "S_Lizard_Hurt_01", 1.0, 1.0)],
    f"{M}/Lizard/A_Lizard_Death": [(0.05, "S_Lizard_Death_01", 1.0, 1.0)],
    # руки
    f"{FA}/A_FP_Fists_Jab_L": [(0.06, "S_Fists_Whoosh_01", .8, 1.0)],
    f"{FA}/A_FP_Fists_Cross_R": [(0.12, "S_Fists_Whoosh_02", .9, .95)],
    f"{FA}/A_FP_Fists_Equip": [(0.05, "S_Equip_Cloth_01", .6, 1.0)],
    f"{FA}/A_FP_Fists_Unequip": [(0.05, "S_Equip_Cloth_02", .6, 1.0)],
    f"{WP}/Spear/Animations/A_FP_Spear_Thrust": [(0.12, "S_Swing_01", 1.0, 1.1)],
    f"{WP}/Spear/Animations/A_FP_Spear_Swing": [(0.17, "S_Swing_02", 1.0, .95)],
    f"{WP}/Spear/Animations/A_FP_Spear_Equip": [(0.1, "S_Spear_Draw_01", .8, 1.0)],
    f"{WP}/Spear/Animations/A_FP_Spear_Unequip": [(0.12, "S_Spear_Holster_01", .8, 1.0)],
    f"{WP}/Crossbow/Animations/A_FP_Crossbow_Fire": [(0.03, "S_Crossbow_Twang_01", 1.0, 1.0), (0.07, "S_Crossbow_Thunk_01", .6, 1.0)],
    f"{WP}/Crossbow/Animations/A_FP_Crossbow_Reload": [(0.45, "S_Crossbow_Draw_01", .8, 1.0), (0.8, "S_Crossbow_Latch_01", .9, 1.0), (1.47, "S_Crossbow_BoltIn_01", .9, 1.0)],
    f"{WP}/Crossbow/Animations/A_FP_Crossbow_Equip": [(0.1, "S_Crossbow_Equip_01", .7, 1.0)],
    f"{WP}/Crossbow/Animations/A_FP_Crossbow_Unequip": [(0.1, "S_Equip_Cloth_03", .6, 1.0)],
    # таракан-мастер
    f"{RC}/A_RoachCrafter_Greet": [(0.25, "S_Roach_Greet_01", 1.0, 1.0), (1.0, "S_Roach_Greet_02", .7, 1.05)],
    f"{RC}/A_RoachCrafter_Idle": [(1.2, "S_Roach_Idle_01", .4, 1.0), (3.1, "S_Roach_Idle_02", .35, 1.05)],
    "/Game/RiseAboveIt/DitchShopkeeper/A_DitchShopkeeper_Greet": [(0.24, "S_Shopkeeper_Greet_01", 1.0, 1.0), (1.0, "S_Shopkeeper_Greet_02", .7, 1.03)],
    "/Game/RiseAboveIt/DitchShopkeeper/A_DitchShopkeeper_Idle": [(1.2, "S_Shopkeeper_Idle_01", .4, 1.0), (3.12, "S_Shopkeeper_Idle_02", .35, 1.0)],
    "/Game/RiseAboveIt/DitchShopkeeper/A_DitchShopkeeper_Work": [(0.2, "S_Shopkeeper_Work_Write_01", .5, 1.0), (0.84, "S_Shopkeeper_Work_Page_01", .6, 1.0), (1.4, "S_Shopkeeper_Work_Write_02", .5, .97)],
    f"{RC}/A_RoachCrafter_Work": [(0.3, "S_Roach_Work_Scratch_01", .5, 1.0), (1.0, "S_Roach_Work_Click_01", .5, 1.0), (1.4, "S_Roach_Work_Scratch_02", .5, .95)],
    # босс-крыса: метки звуков и маркеры ударов ставит Art/Mobs/RatBoss/Authoring/ue_ratboss.py (словарь SOUNDS)
}
# сборка и срывы на верстаке — копьё и арбалет, Земля и Канава (кадры: 36 прижатие, 40–80 скотч, 94 «поп»; срыв на 33/58/79)
TAPE = [(1.40, "S_Craft_Tape_01"), (1.75, "S_Craft_Tape_02"), (2.10, "S_Craft_Tape_03"), (2.45, "S_Craft_Tape_04")]
def craft(crash):
    ev = [(0.0, "S_Craft_PartFly_01", .8, 1.0)]
    cut = {None: 99, 1: 1.1, 2: 1.93, 3: 2.63}[crash]
    if cut > 1.2:
        ev.append((1.2, "S_Craft_PartPress_01", .9, 1.0))
    ev += [(t, n, .7, 1.0) for t, n in TAPE if t < cut]
    if crash is None:
        ev += [(3.1, "S_Craft_Pop_01", 1.0, 1.0), (3.15, "S_Craft_Success_01", .8, 1.0)]
    else:
        ev += [(cut + 0.13, "S_Craft_Break_01", 1.0, 1.0), (cut + 0.15, "S_Craft_Shatter_01", .7, 1.0),
               (cut + 0.5, "S_Craft_PartBounce_01", .6, 1.0), (cut + 0.85, "S_Craft_PartBounce_02", .5, 1.0),
               (cut + 0.4, "S_Craft_Fail_01", .8, 1.0)]
    return ev
for wpn in ("Spear", "Crossbow"):
    for loc, tag in ((f"{WP}/{wpn}", f"A_{wpn}"), (f"{WP}/Sewer/{wpn}", f"A_{wpn}_Sewer")):
        for n in (1, 2, 3):
            N[f"{loc}/Animations/Weapon/{tag}_Upg{n}_Assemble"] = craft(None)
            for c in (1, 2, 3):
                N[f"{loc}/Animations/Weapon/{tag}_Upg{n}_Crash{c}"] = craft(c)

for path, evs in N.items():
    a = E.load_asset(path)
    if not isinstance(a, unreal.AnimSequence):
        rep["errors"].append(f"нет анимации {path}"); continue
    length = a.get_play_length()
    try:
        AL.remove_animation_notify_track(a, "Sound")
    except Exception:
        pass
    AL.add_animation_notify_track(a, "Sound", unreal.LinearColor(0.7, 0.95, 0.25, 1))
    for t, snd, vol, pitch in evs:
        if snd not in W:
            rep["errors"].append(f"{path}: нет звука {snd}"); continue
        t = min(max(t, 0.0), max(length - 0.02, 0.0))
        n = AL.add_animation_notify_event(a, "Sound", t, unreal.AnimNotify_PlaySound)
        n.set_editor_property("sound", W[snd])
        n.set_editor_property("volume_multiplier", vol)
        n.set_editor_property("pitch_multiplier", pitch)
        rep["notifies"] += 1
    E.save_loaded_asset(a, False)
    rep["anims"].append(path.replace("/Game/", ""))
json.dump(rep, open(os.path.join(os.environ["TEMP"], "rai_sounds_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
log(f"imported {rep['imported']}, anims {len(rep['anims'])}, notifies {rep['notifies']}, errors {len(rep['errors'])}: {rep['errors'][:6]}")
unreal.SystemLibrary.quit_editor()
