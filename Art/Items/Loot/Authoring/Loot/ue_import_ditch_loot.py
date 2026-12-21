# UE 5.8: лут «Канавы» + детали электроники, клык змеи (снаряд и заряд в желобе), иконки, портрет торговца Канавы,
# клипы рук под клык и обновлённая тун-палитра (слот 61 pcb_green). Раскладка как у лута первой локации.
# Запуск: UnrealEditor.exe <uproject> -ExecutePythonScript=Loot/ue_import_ditch_loot.py ; env RAI_SRC = корень RiseAboveIt.
import os
import unreal

SRC = os.environ.get("RAI_SRC", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
E = unreal.EditorAssetLibrary
AL = unreal.AnimationLibrary
L = lambda s: unreal.log("[DitchLoot] " + str(s))

NEW_LOOT = ["SnakeFang", "SnakeSkin", "LizardPlate", "ToadGland", "FrogWeb", "Spring", "CircuitBoard", "CoinBattery", "LED"]
MATS = {"M_Palette_Toon": "/Game/RiseAboveIt/Materials/M_Palette_Toon", "M_Outline": "/Game/RiseAboveIt/Materials/M_Outline"}
SKELETON = "/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Skeleton"
XB_ANIMS = "/Game/RiseAboveIt/Weapons/Crossbow/Animations"

def task(path, dest, options=None, name=None):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", path)
    t.set_editor_property("destination_path", dest)
    if name:
        t.set_editor_property("destination_name", name)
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

def static_mesh(fbx, dest):
    ui = fbx_ui(unreal.FBXImportType.FBXIT_STATIC_MESH, 1.0)   # UE 5.8 (Interchange) сам переводит метры в см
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
    b = sm.get_bounds()
    L(f"SM {dest}/{name}: слоты {[str(s.get_editor_property('material_slot_name')) for s in slots]}, размер {b.box_extent}")

def texture(png, dest, like):
    task(png, dest)
    name = os.path.splitext(os.path.basename(png))[0]
    t = E.load_asset(f"{dest}/{name}")
    ref = E.load_asset(like)
    for k in ("compression_settings", "lod_group", "srgb", "mip_gen_settings", "filter", "address_x", "address_y", "never_stream"):
        t.set_editor_property(k, ref.get_editor_property(k))
    E.save_loaded_asset(t)
    L(f"TEX {dest}/{name} {t.blueprint_get_size_x()}x{t.blueprint_get_size_y()}")

def copy_notifies(src_path, dst):
    src = E.load_asset(src_path)
    AL.copy_anim_notifies_from_sequence(src, dst)
    return len(AL.get_animation_notify_events(dst))

def anim(fbx, dest, sound_from):
    ui = fbx_ui(unreal.FBXImportType.FBXIT_ANIMATION)
    ui.set_editor_property("import_mesh", False)
    ui.set_editor_property("import_as_skeletal", True)
    ui.set_editor_property("import_animations", True)
    ui.set_editor_property("skeleton", E.load_asset(SKELETON))
    ui.get_editor_property("anim_sequence_import_data").set_editor_property(
        "animation_length", unreal.FBXAnimationLengthImportType.FBXALIT_EXPORTED_TIME)
    task(fbx, dest, ui)
    name = os.path.splitext(os.path.basename(fbx))[0]
    a = E.load_asset(f"{dest}/{name}")
    a.set_preview_skeletal_mesh(E.load_asset("/Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Toon"))
    for tr in AL.get_animation_notify_track_names(a):         # повторный запуск — метки не дублируем
        if str(tr) == "Sound":
            AL.remove_animation_notify_track(a, tr)
    n = copy_notifies(sound_from, a)
    E.save_loaded_asset(a)
    L(f"ANIM {dest}/{name}: {a.get_editor_property('sequence_length'):.3f} c, звуковых меток {n} (из {sound_from.split('/')[-1]})")

# 1. палитра: новый цвет pcb_green в запасном слоте 61, остальные пиксели прежние
texture(os.path.join(SRC, "Shared", "T_Palette_Toon.png"), "/Game/RiseAboveIt/Textures", "/Game/RiseAboveIt/Textures/T_Palette_Toon")
# 2. меши лута — рядом с лутом первой локации
for n in NEW_LOOT:
    static_mesh(os.path.join(SRC, "Loot", "Export", f"SM_Loot_{n}.fbx"), "/Game/RiseAboveIt/Loot")
# 3. клык-снаряд и клык в желобе
for n in ("SM_Proj_SnakeFang", "SM_Crossbow_SnakeFang"):
    static_mesh(os.path.join(SRC, "Weapons", "Projectiles", f"{n}.fbx"), "/Game/RiseAboveIt/Weapons/Projectiles")
# 4. иконки и силуэты
for n in NEW_LOOT:
    texture(os.path.join(SRC, "UI_Art", "PNG", "Loot", "512", f"T_UI_Loot_{n}.png"), "/Game/UI/Images/Icons/Loot",
            "/Game/UI/Images/Icons/Loot/T_UI_Loot_Gear")
    texture(os.path.join(SRC, "UI_Art", "PNG", "Loot", "Tintable512", f"T_UI_Loot_{n}_Mask.png"),
            "/Game/UI/Images/Icons/Loot/Silhouettes", "/Game/UI/Images/Icons/Loot/Silhouettes/T_UI_Loot_Gear_Mask")
# 5. портрет торговца Канавы — как у таракана
for n in ("T_UI_DitchShopkeeper_Bust", "T_UI_DitchShopkeeper_Full"):
    texture(os.path.join(SRC, "UI_Art", "PNG", "Dialogue", f"{n}.png"), "/Game/UI/Images/Dialogue",
            "/Game/UI/Images/Dialogue/T_UI_RoachCrafter_Bust")
# 6. руки: перезарядка и выстрел клыком, звуки как у обычных клипов
anim(os.path.join(SRC, "FP_Arms", "A_FP_Crossbow_Reload_Fang.fbx"), XB_ANIMS, f"{XB_ANIMS}/A_FP_Crossbow_Reload")
anim(os.path.join(SRC, "FP_Arms", "A_FP_Crossbow_Fire_Fang.fbx"), XB_ANIMS, f"{XB_ANIMS}/A_FP_Crossbow_Fire")
L("готово")
