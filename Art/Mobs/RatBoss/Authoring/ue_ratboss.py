# Босс-крыса Канавы → /Game/RiseAboveIt/Mobs/RatBoss (UE 5.8, без окна): меш (свой скелет, физика), M_Palette,
# 8 анимаций, звуки в Audio/Enemies/RatBoss, метки PlaySound (дорожка «Sound») и маркеры ударов (дорожка «Damage»).
import unreal, os, json, glob
E = unreal.EditorAssetLibrary; AT = unreal.AssetToolsHelpers.get_asset_tools(); AL = unreal.AnimationLibrary
SRC = os.environ["RAI_RAT_SRC"]; LIB = os.environ["RAI_SOUND_LIB"]
BASE = "/Game/RiseAboveIt/Mobs/RatBoss"; SND = "/Game/RiseAboveIt/Audio/Enemies/RatBoss"
meta = json.load(open(os.path.join(SRC, "build_report.json"), encoding="utf-8"))
rep = {"errors": []}
def task(path, dest, ui=None):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=path, destination_path=dest, automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    if ui: t.set_editor_property("options", ui)
    AT.import_asset_tasks([t])
def fbx_ui(anim, skeleton=None):
    typ = unreal.FBXImportType.FBXIT_ANIMATION if anim else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    ui = unreal.FbxImportUI()
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=typ, original_import_type=typ, import_mesh=not anim,
                     import_as_skeletal=True, import_animations=anim, import_materials=False, import_textures=False,
                     create_physics_asset=not anim).items():
        ui.set_editor_property(k, v)
    if skeleton: ui.set_editor_property("skeleton", skeleton)
    for n in ("skeletal_mesh_import_data", "anim_sequence_import_data"):
        d = ui.get_editor_property(n); d.set_editor_property("import_uniform_scale", 100.0); d.set_editor_property("convert_scene_unit", False); d.set_editor_property("convert_scene", True)
    return ui
unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX False")
try:
    task(os.path.join(SRC, "SK_RatBoss.fbx"), BASE, fbx_ui(False))
    mesh = E.load_asset(f"{BASE}/SK_RatBoss"); sk = mesh.get_editor_property("skeleton")
    slots = list(mesh.get_editor_property("materials"))
    for s in slots: s.set_editor_property("material_interface", E.load_asset("/Game/RiseAboveIt/Materials/M_Palette"))
    mesh.set_editor_property("materials", slots); E.save_loaded_asset(mesh, False); E.save_loaded_asset(sk, False)
    anims = {}
    for name in meta["clips"]:
        task(os.path.join(SRC, f"A_RatBoss_{name}.fbx"), BASE, fbx_ui(True, sk))
        a = E.load_asset(f"{BASE}/A_RatBoss_{name}"); anims[name] = a
        if abs(a.get_play_length() - meta["clips"][name]["seconds"]) > .02: rep["errors"].append(f"{name} длина {a.get_play_length()}")
finally:
    unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX True")
for a in anims.values():
    a.set_preview_skeletal_mesh(mesh)
# звуки
att = E.load_asset("/Game/RiseAboveIt/Audio/Classes/ATT_World"); sc = E.load_asset("/Game/RiseAboveIt/Audio/Classes/SC_SFX")
W = {}
for f in sorted(glob.glob(os.path.join(LIB, "Enemies", "RatBoss", "*.wav"))):
    task(f, SND); n = os.path.splitext(os.path.basename(f))[0]; w = E.load_asset(f"{SND}/{n}")
    w.set_editor_property("sound_class_object", sc); w.set_editor_property("attenuation_settings", att); E.save_loaded_asset(w, False); W[n] = w
# метки: секунды
SOUNDS = {
    "Idle": [(.4, "S_Rat_Sniff_01", .6, 1.0), (2.3, "S_Rat_Squeak_01", .45, 1.05), (3.0, "S_Rat_Sniff_01", .5, 1.1)],
    "Run": [(0.0, "S_Rat_Step_01", .7, 1.0), (.03, "S_Rat_Claw_01", .5, 1.0), (.43, "S_Rat_Step_02", .8, .95), (.5, "S_Rat_Step_03", .8, 1.0),
            (.53, "S_Rat_Claw_02", .5, 1.0), (.93, "S_Rat_Step_04", .7, 1.05)],
    "Intro": [(.1, "S_Rat_Snarl_01", .8, 1.0), (.27, "S_Rat_Whoosh_01", .8, .9), (.72, "S_Rat_Squeal_01", 1.0, 1.0),
              (1.87, "S_Rat_Step_01", 1.0, .85), (1.9, "S_Rat_BodyFall_01", .6, 1.2), (2.0, "S_Rat_Snarl_02", .8, 1.0)],
    "Attack_Bite": [(.05, "S_Rat_Snarl_01", .8, 1.05), (.33, "S_Rat_Whoosh_02", .9, 1.0), (.46, "S_Rat_Bite_01", 1.0, 1.0), (.55, "S_Rat_Snarl_02", .7, 1.1)],
    "Attack_Swipe": [(.1, "S_Rat_Snarl_02", .8, .95), (.47, "S_Rat_Whoosh_03", .9, 1.0), (.56, "S_Rat_Slam_01", 1.0, 1.0), (.58, "S_Rat_Step_02", .8, .8)],
    "Attack_TailWhip": [(.0, "S_Rat_Snarl_01", .8, .9), (.25, "S_Rat_Claw_01", .6, 1.0), (.3, "S_Rat_Whoosh_01", 1.0, .85), (.4, "S_Rat_TailCrack_01", 1.0, 1.0)],
    "Hit": [(0.0, "S_Rat_Hurt_01", 1.0, 1.0)],
    "Death": [(.05, "S_Rat_Death_01", 1.0, 1.0), (1.13, "S_Rat_BodyFall_01", 1.0, 1.0)],
}
fps = 30.
cnt = 0
for name, a in anims.items():
    for tr in ("Sound", "Damage"):
        try: AL.remove_animation_notify_track(a, tr)
        except Exception: pass
    AL.add_animation_notify_track(a, "Sound", unreal.LinearColor(.7, .95, .25, 1))
    for t, snd, vol, pitch in SOUNDS.get(name, []):
        n = AL.add_animation_notify_event(a, "Sound", min(t, a.get_play_length() - .02), unreal.AnimNotify_PlaySound)
        n.set_editor_property("sound", W[snd]); n.set_editor_property("volume_multiplier", vol); n.set_editor_property("pitch_multiplier", pitch); cnt += 1
    marks = dict(meta["markers"]).get(name, [])
    if marks:
        AL.add_animation_notify_track(a, "Damage", unreal.LinearColor(1, .3, .2, 1))
        for mname, frame in marks:
            AL.add_animation_sync_marker(a, mname, frame / fps, "Damage")
    E.save_loaded_asset(a, False)
b = mesh.get_bounds()
pa = mesh.get_editor_property("physics_asset")
rep.update(mesh=mesh.get_path_name(), skeleton=sk.get_path_name(), size_cm=[round(b.box_extent.x * 2), round(b.box_extent.y * 2), round(b.box_extent.z * 2)],
           physics=pa.get_name() if pa else None, clips={n: round(a.get_play_length(), 3) for n, a in anims.items()}, waves=len(W), sound_notifies=cnt,
           markers={n: [str(m) for m in AL.get_unique_marker_names(a)] for n, a in anims.items() if dict(meta["markers"]).get(n)})
json.dump(rep, open(os.path.join(os.environ["TEMP"], "rai_ratboss_ue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
unreal.log("[Rat] " + json.dumps(rep, ensure_ascii=False))
unreal.SystemLibrary.quit_editor()
