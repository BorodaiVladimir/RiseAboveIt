# Музыка на картах, которые сейчас никто не правит: L_Arena_Ditch (музыка + эмбиент), Menu (музыка меню).
# Актор AmbientSound в папке Outliner «Audio»; при повторном запуске старые акторы из этой папки удаляются.
import unreal
E = unreal.EditorAssetLibrary
LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
A = "/Game/RiseAboveIt/Audio/Music"
JOBS = {"/Game/RiseAboveIt/Maps/L_Arena_Ditch": [("Music_Ditch", "S_Music_Ditch", 0.55), ("Ambience_Ditch", "S_Ambience_Ditch", 0.45)],
        "/Game/UI/Menu": [("Music_Menu", "S_Music_Menu", 0.6)]}
for level, items in JOBS.items():
    LES.load_level(level)
    for a in EAS.get_all_level_actors():
        if str(a.get_folder_path()) == "Audio":
            EAS.destroy_actor(a)
    for label, snd, vol in items:
        w = E.load_asset(f"{A}/{snd}")
        act = EAS.spawn_actor_from_object(w, unreal.Vector(0, 0, 300))
        act.set_actor_label(label)
        act.set_folder_path("Audio")
        c = act.get_component_by_class(unreal.AudioComponent)
        c.set_editor_property("volume_multiplier", vol)
        c.set_editor_property("auto_activate", True)
        c.set_editor_property("is_ui_sound", level.endswith("Menu"))
    LES.save_current_level()
    names = [(a.get_actor_label(), a.get_component_by_class(unreal.AudioComponent).get_editor_property("sound").get_name())
             for a in EAS.get_all_level_actors() if str(a.get_folder_path()) == "Audio"]
    unreal.log(f"[Music] {level.rsplit('/', 1)[1]}: {names}")
unreal.SystemLibrary.quit_editor()
