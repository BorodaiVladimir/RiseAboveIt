# UE 5.8: оружие локаций с крафтом из местного лута.
#   Канава (Sewer)  — улучшения из пружин и меди: SK_<W>_Sewer(+_L0..3) и 40 анимаций реимпортируются НА МЕСТЕ
#                     (ссылки BP_DitchShopkeeper / WB_Weapon_*_Sewer сохраняются, звуковые метки проверяются).
#   Подвал (Basement) — новое: /Game/RiseAboveIt/Weapons/Basement/<W>/..., раскладка как у Sewer, звуки — копия с Земли.
#   Лут по локациям: SM_Loot_CopperPipe/LeafSpring/ClockSpring (Канава), ElectroCap/DCMotor (Подвал) + иконки.
# Запуск: UnrealEditor.exe <uproject> -ExecutePythonScript=Weapons/ue_import_location_weapons.py ; env RAI_SRC = корень RiseAboveIt.
import os
import unreal

SRC = os.environ.get("RAI_SRC", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
E = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
L = lambda s: unreal.log("[LocWeapons] " + str(s))
SKELETON = "/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Skeleton"
PREVIEW = "/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Toon"
MATS = {"M_Palette_Toon": "/Game/RiseAboveIt/Materials/M_Palette_Toon", "M_Outline": "/Game/RiseAboveIt/Materials/M_Outline",
        "M_Palette_Sewer": "/Game/RiseAboveIt/Weapons/Sewer/Materials/M_Palette_Sewer"}
NEW_LOOT = ["CopperPipe", "LeafSpring", "ClockSpring", "ElectroCap", "DCMotor"]
SETS = ["Sewer", "Basement"]
WEAPONS = ["Spear", "Crossbow"]

def task(path, dest, options=None):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", path)
    t.set_editor_property("destination_path", dest)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("replace_existing_settings", True)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    if options:
        t.set_editor_property("options", options)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    return list(t.get_editor_property("imported_object_paths"))

def fbx_ui(kind, scale=100.0):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("automated_import_should_detect_type", False)
    ui.set_editor_property("mesh_type_to_import", kind)
    ui.set_editor_property("original_import_type", kind)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    for data in ("static_mesh_import_data", "skeletal_mesh_import_data", "anim_sequence_import_data"):
        d = ui.get_editor_property(data)
        d.set_editor_property("convert_scene", True)
        d.set_editor_property("convert_scene_unit", False)
        d.set_editor_property("import_uniform_scale", scale)
    return ui

def skeletal(fbx, dest, scale):
    ui = fbx_ui(unreal.FBXImportType.FBXIT_SKELETAL_MESH, scale)
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("create_physics_asset", False)
    ui.set_editor_property("skeleton", E.load_asset(SKELETON))
    task(fbx, dest, ui)
    return E.load_asset(f"{dest}/{os.path.splitext(os.path.basename(fbx))[0]}")

def mesh(fbx, dest, physics):
    """Скелетный меш оружия; размер сверяется с ожиданием (копьё ~90 см полудлины): Interchange и масштаб."""
    sk = skeletal(fbx, dest, 100.0)
    ext = sk.get_bounds().box_extent
    if max(ext.x, ext.y, ext.z) > 1000:                      # Interchange уже перевёл м→см — масштаб 1
        sk = skeletal(fbx, dest, 1.0)
        ext = sk.get_bounds().box_extent
    mats = list(sk.get_editor_property("materials"))
    for m in mats:
        target = MATS.get(str(m.get_editor_property("material_slot_name")))
        if target:
            m.set_editor_property("material_interface", E.load_asset(target))
    sk.set_editor_property("materials", mats)
    if physics:
        sk.set_editor_property("physics_asset", E.load_asset(physics))
    E.save_loaded_asset(sk)
    L(f"SK {sk.get_path_name().split('.')[0]}: полуразмер {ext.x:.1f} {ext.y:.1f} {ext.z:.1f} см, "
      f"слоты {[str(m.get_editor_property('material_slot_name')) for m in mats]}, скелет {sk.get_editor_property('skeleton').get_name()}")

def anim(fbx, dest, sound_from, preview):
    ui = fbx_ui(unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_mesh", False)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("skeleton", E.load_asset(SKELETON))
    ui.get_editor_property("anim_sequence_import_data").set_editor_property(
        "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    name = os.path.splitext(os.path.basename(fbx))[0]
    path = f"{dest}/{name}"
    existed = E.does_asset_exist(path)
    task(fbx, dest, ui)
    a = E.load_asset(path)
    a.set_preview_skeletal_mesh(E.load_asset(preview))
    a.set_editor_property("enable_root_motion", False)
    src = E.load_asset(sound_from) if sound_from and E.does_asset_exist(sound_from) else None
    want = len(AL.get_animation_notify_events(src)) if src else 0
    have = len(AL.get_animation_notify_events(a))
    if src and have != want:                                  # метки потерялись/задвоились — взять заново с Земли
        for tr in AL.get_animation_notify_track_names(a):
            AL.remove_animation_notify_track(a, tr)
        AL.copy_anim_notifies_from_sequence(src, a)
    E.save_loaded_asset(a)
    L(f"ANIM {path}: {'реимпорт' if existed else 'НОВАЯ'} {a.get_editor_property('sequence_length'):.3f} c, "
      f"меток {len(AL.get_animation_notify_events(a))}/{want}")

def static_mesh(fbx, dest):
    ui = fbx_ui(unreal.FBXImportType.FBXIT_STATIC_MESH, 1.0)    # UE 5.8 (Interchange) сам переводит метры в см
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_animations", False)
    smd = ui.get_editor_property("static_mesh_import_data")
    smd.set_editor_property("combine_meshes", True)
    smd.set_editor_property("auto_generate_collision", True)
    task(fbx, dest, ui)
    name = os.path.splitext(os.path.basename(fbx))[0]
    sm = E.load_asset(f"{dest}/{name}")
    slots = list(sm.get_editor_property("static_materials"))
    for s in slots:
        target = MATS.get(str(s.get_editor_property("material_slot_name")))
        if target:
            s.set_editor_property("material_interface", E.load_asset(target))
    sm.set_editor_property("static_materials", slots)
    E.save_loaded_asset(sm)
    L(f"SM {dest}/{name}: размер {sm.get_bounds().box_extent}")

def texture(png, dest, like):
    task(png, dest)
    name = os.path.splitext(os.path.basename(png))[0]
    t = E.load_asset(f"{dest}/{name}")
    ref = E.load_asset(like)
    for k in ("compression_settings", "lod_group", "srgb", "mip_gen_settings", "filter", "address_x", "address_y", "never_stream"):
        t.set_editor_property(k, ref.get_editor_property(k))
    E.save_loaded_asset(t)
    L(f"TEX {dest}/{name} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")

for s in SETS:
    for w in WEAPONS:
        folder = os.path.join(SRC, "Weapons", s, w)
        dest = f"/Game/RiseAboveIt/Weapons/{s}/{w}"
        physics = f"{dest}/SK_{w}_{s}_PhysicsAsset"
        if not E.does_asset_exist(physics):                   # как у Канавы: копия земного (скелет общий)
            E.duplicate_asset(f"/Game/RiseAboveIt/Weapons/{w}/SK_{w}_PhysicsAsset", physics)
            L(f"PHYS {physics} (копия земного)")
        for suffix in ("", "_L0", "_L1", "_L2", "_L3"):
            mesh(os.path.join(folder, f"SK_{w}_{s}{suffix}.fbx"), dest, physics)
        for f in sorted(os.listdir(folder)):
            if f.startswith(f"A_{w}_{s}_") and f.endswith(".fbx"):
                earth = f"/Game/RiseAboveIt/Weapons/{w}/Animations/Weapon/" + f[:-4].replace(f"_{s}_", "_", 1)
                anim(os.path.join(folder, f), f"{dest}/Animations/Weapon", earth, f"{dest}/SK_{w}_{s}")
for n in NEW_LOOT:
    static_mesh(os.path.join(SRC, "Loot", "Export", f"SM_Loot_{n}.fbx"), "/Game/RiseAboveIt/Loot")
    texture(os.path.join(SRC, "UI_Art", "PNG", "Loot", "512", f"T_UI_Loot_{n}.png"), "/Game/UI/Images/Icons/Loot",
            "/Game/UI/Images/Icons/Loot/T_UI_Loot_Gear")
    texture(os.path.join(SRC, "UI_Art", "PNG", "Loot", "Tintable512", f"T_UI_Loot_{n}_Mask.png"),
            "/Game/UI/Images/Icons/Loot/Silhouettes", "/Game/UI/Images/Icons/Loot/Silhouettes/T_UI_Loot_Gear_Mask")
L("готово")
