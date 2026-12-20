# Звуки торговца Канавы: импорт Audio/NPC/DitchShopkeeper и метки PlaySound на A_DitchShopkeeper_Greet/Idle/Work
# (дорожка «Sound», времена — доли длины анимации). Остальные звуки и анимации не трогает.
import unreal, os, glob
E = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
AL = unreal.AnimationLibrary
LIB = os.environ["RAI_SOUND_LIB"]
DST = "/Game/RiseAboveIt/Audio/NPC/DitchShopkeeper"
att = E.load_asset("/Game/RiseAboveIt/Audio/Classes/ATT_World")
sc = E.load_asset("/Game/RiseAboveIt/Audio/Classes/SC_SFX")
tasks = []
for f in sorted(glob.glob(os.path.join(LIB, "NPC", "DitchShopkeeper", "*.wav"))):
    t = unreal.AssetImportTask()
    for k, v in dict(filename=f, destination_path=DST, automated=True, replace_existing=True, save=True).items():
        t.set_editor_property(k, v)
    tasks.append(t)
AT.import_asset_tasks(tasks)
W = {}
for f in sorted(glob.glob(os.path.join(LIB, "NPC", "DitchShopkeeper", "*.wav"))):
    n = os.path.splitext(os.path.basename(f))[0]
    w = E.load_asset(f"{DST}/{n}")
    w.set_editor_property("sound_class_object", sc)
    w.set_editor_property("attenuation_settings", att)
    E.save_loaded_asset(w, False)
    W[n] = w
A = "/Game/RiseAboveIt/DitchShopkeeper"
PLAN = {  # доля длины, звук, громкость, высота
    "A_DitchShopkeeper_Greet": [(0.12, "S_Shopkeeper_Greet_01", 1.0, 1.0), (0.5, "S_Shopkeeper_Greet_02", .7, 1.03)],
    "A_DitchShopkeeper_Idle": [(0.3, "S_Shopkeeper_Idle_01", .4, 1.0), (0.78, "S_Shopkeeper_Idle_02", .35, 1.0)],
    "A_DitchShopkeeper_Work": [(0.1, "S_Shopkeeper_Work_Write_01", .5, 1.0), (0.42, "S_Shopkeeper_Work_Page_01", .6, 1.0),
                               (0.7, "S_Shopkeeper_Work_Write_02", .5, .97)],
}
out = []
for name, evs in PLAN.items():
    a = E.load_asset(f"{A}/{name}")
    L = a.get_play_length()
    try:
        AL.remove_animation_notify_track(a, "Sound")
    except Exception:
        pass
    AL.add_animation_notify_track(a, "Sound", unreal.LinearColor(0.7, 0.95, 0.25, 1))
    for frac, snd, vol, pitch in evs:
        n = AL.add_animation_notify_event(a, "Sound", round(frac * L, 3), unreal.AnimNotify_PlaySound)
        n.set_editor_property("sound", W[snd]); n.set_editor_property("volume_multiplier", vol); n.set_editor_property("pitch_multiplier", pitch)
    E.save_loaded_asset(a, False)
    cnt = sum(1 for ev in AL.get_animation_notify_events(a) if isinstance(ev.get_editor_property("notify"), unreal.AnimNotify_PlaySound)
              and ev.get_editor_property("notify").get_editor_property("sound"))
    out.append(f"{name} {L:.2f}s: {cnt} меток @ {[round(f * L, 2) for f, *_ in evs]}")
unreal.log(f"[Shop] waves {len(W)} | " + " | ".join(out))
unreal.SystemLibrary.quit_editor()
