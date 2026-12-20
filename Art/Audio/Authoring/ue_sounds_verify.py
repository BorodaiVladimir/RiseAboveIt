# Проверка звуков после перезапуска: метки PlaySound на месте и со звуком, волны с классами, музыка на картах.
import unreal, json, os
E = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
rep = json.load(open(os.path.join(os.environ["TEMP"], "rai_sounds_report.json"), encoding="utf-8"))
fails, total = [], 0
for p in rep["anims"]:
    a = E.load_asset("/Game/" + p)
    evs = [ev for ev in AL.get_animation_notify_events(a) if isinstance(ev.get_editor_property("notify"), unreal.AnimNotify_PlaySound)]
    empty = [ev for ev in evs if ev.get_editor_property("notify").get_editor_property("sound") is None]
    total += len(evs)
    if not evs or empty:
        fails.append(f"{p}: {len(evs)} меток, пустых {len(empty)}")
waves = [x for x in E.list_assets("/Game/RiseAboveIt/Audio", recursive=True, include_folder=False)]
w_objs = [E.load_asset(x.split(".")[0]) for x in waves]
sw = [w for w in w_objs if isinstance(w, unreal.SoundWave)]
no_class = [w.get_name() for w in sw if w.get_editor_property("sound_class_object") is None]
loops = sorted(w.get_name() for w in sw if w.get_editor_property("looping"))
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
maps = {}
for lv in ("/Game/RiseAboveIt/Maps/L_Arena_Ditch", "/Game/UI/Menu"):
    LES.load_level(lv)
    maps[lv.rsplit("/", 1)[1]] = [a.get_component_by_class(unreal.AudioComponent).get_editor_property("sound").get_name()
                                   for a in EAS.get_all_level_actors() if isinstance(a, unreal.AmbientSound)]
if no_class:
    fails.append(f"волны без класса: {no_class[:5]}")
unreal.log(f"[SndV] anims {len(rep['anims'])}, notifies {total}, waves {len(sw)}, looping {loops}, maps {maps} || " + ("PASS" if not fails else "FAIL " + " | ".join(fails[:6])))
unreal.SystemLibrary.quit_editor()
