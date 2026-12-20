# UE 5.8: импорт/реимпорт анимаций рук от первого лица из FP_Arms/*.fbx на SK_FP_Arms_Skeleton.
# Существующие A_FP_* перезаписываются на месте (ссылки монтажей сохраняются), новые кладутся рядом с остальными клипами оружия.
# Запуск: UnrealEditor.exe RiseAboveIt.uproject -ExecutePythonScript=ue_import_fp_anims.py  (env FP_ARMS_SRC = папка с FBX)
import os
import unreal

SRC = os.environ.get("FP_ARMS_SRC", os.path.dirname(os.path.abspath(__file__)))
SKELETON = "/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Skeleton"
PREVIEW = "/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Toon"
DEST = {
    "Fists": "/Game/RiseAboveIt/Player/FP_Arms",
    "Spear": "/Game/RiseAboveIt/Weapons/Spear/Animations",
    "Crossbow": "/Game/RiseAboveIt/Weapons/Crossbow/Animations",
}
# копии кулаков, на которые смотрят монтажи в BP_FirstPersonCharacter — обновляем им только данные анимации
EXTRA = "/Game/FirstPerson/Player/Animations"

eal = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()

def ui_for(skeleton):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("original_import_type", unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_mesh", False)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("skeleton", skeleton)
    d = ui.get_editor_property("anim_sequence_import_data")
    d.set_editor_property("convert_scene", True)
    d.set_editor_property("convert_scene_unit", False)
    d.set_editor_property("import_uniform_scale", 100.0)
    d.set_editor_property("animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    d.set_editor_property("remove_redundant_keys", False)
    d.set_editor_property("delete_existing_morph_target_curves", True)
    return ui

def run(fbx, dest, skeleton):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", fbx)
    t.set_editor_property("destination_path", dest)
    t.set_editor_property("destination_name", os.path.splitext(os.path.basename(fbx))[0])
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    t.set_editor_property("options", ui_for(skeleton))
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return list(t.get_editor_property("imported_object_paths"))

def length(path):
    a = eal.load_asset(path)
    return round(a.get_editor_property("sequence_length"), 3) if a else None

skeleton = eal.load_asset(SKELETON)
preview = eal.load_asset(PREVIEW)
unreal.log(f"[FPAnims] skeleton {skeleton}, preview {preview}")
done = []
for f in sorted(os.listdir(SRC)):
    if not (f.startswith("A_FP_") and f.endswith(".fbx")):
        continue
    name = f[:-4]
    weapon = name.split("_")[2]
    targets = [DEST[weapon]]
    if eal.does_asset_exist(f"{EXTRA}/{name}"):
        targets.append(EXTRA)
    for dest in targets:
        path = f"{dest}/{name}"
        old = length(path) if eal.does_asset_exist(path) else None
        out = run(os.path.join(SRC, f), dest, skeleton)
        a = eal.load_asset(path)
        if a is None:
            unreal.log_error(f"[FPAnims] {path}: импорт не создал ассет ({out})")
            continue
        if preview:
            a.set_preview_skeletal_mesh(preview)
        a.set_editor_property("enable_root_motion", False)
        eal.save_loaded_asset(a)
        new = length(path)
        done.append(path)
        unreal.log(f"[FPAnims] {path}: {'реимпорт' if old is not None else 'НОВЫЙ'} {old} -> {new} c, кости {a.get_editor_property('skeleton').get_name()}")

# монтажи: длина сегмента против длины клипа
for p in reg.get_assets_by_path("/Game", recursive=True):
    if str(p.asset_class_path.asset_name) != "AnimMontage":
        continue
    m = p.get_asset()
    for track in m.get_editor_property("slot_anim_tracks"):
        for seg in track.get_editor_property("anim_track").get_editor_property("anim_segments"):
            ref = seg.get_editor_property("anim_reference")
            if ref is None or ref.get_path_name().split(".")[0] not in done:
                continue
            end = seg.get_editor_property("anim_end_time")
            L = ref.get_editor_property("sequence_length")
            flag = "OK" if abs(end - L) < 1e-3 else "РАЗНИЦА"
            unreal.log(f"[FPAnims] MONTAGE {m.get_path_name()} -> {ref.get_name()}: сегмент {end:.3f}, клип {L:.3f} {flag}")
unreal.log(f"[FPAnims] готово: {len(done)} клипов")
