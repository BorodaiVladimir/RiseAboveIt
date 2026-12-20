# «Подвал» в UE 5.8 одним запуском: импорт SM_Basement_* (UCX-коллизия из FBX) в /Game/RiseAboveIt/Arena_Basement,
# материалы по имени слота, карта /Game/RiseAboveIt/Maps/L_Arena_Basement по ArenaBasement_Layout.csv + свет подвала.
# Папка с FBX и CSV — переменная окружения RAI_BASEMENT_EXPORT (по умолчанию Export рядом со скриптом).
# Повторный запуск переимпортирует меши и расставляет папку Arena_Basement в карте заново.
import unreal, os, csv, json

SRC = os.environ.get("RAI_BASEMENT_EXPORT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "Export"))
DEST = "/Game/RiseAboveIt/Arena_Basement"
MAP = "/Game/RiseAboveIt/Maps/L_Arena_Basement"
MAT = "/Game/RiseAboveIt/Materials"
FOLDER = "Arena_Basement"
E = unreal.EditorAssetLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()
rep = {"errors": [], "meshes": {}, "actors": 0}

def legacy_fbx(on):
    unreal.SystemLibrary.execute_console_command(None, f"Interchange.FeatureFlags.Import.FBX {'False' if on else 'True'}")

def import_static(path):
    ui = unreal.FbxImportUI()
    t = unreal.FBXImportType.FBXIT_STATIC_MESH
    for k, v in dict(automated_import_should_detect_type=False, mesh_type_to_import=t, original_import_type=t, import_mesh=True,
                     import_as_skeletal=False, import_animations=False, import_materials=False, import_textures=False).items():
        ui.set_editor_property(k, v)
    d = ui.get_editor_property("static_mesh_import_data")
    for k, v in dict(convert_scene=True, convert_scene_unit=False, import_uniform_scale=100.0, combine_meshes=True,
                     auto_generate_collision=False).items():
        d.set_editor_property(k, v)
    task = unreal.AssetImportTask()
    for k, v in dict(filename=path, destination_path=DEST, automated=True, replace_existing=True, save=True, options=ui).items():
        task.set_editor_property(k, v)
    AT.import_asset_tasks([task])

legacy_fbx(True)
try:
    for f in sorted(os.listdir(SRC)):
        if f.startswith("SM_Basement_") and f.endswith(".fbx"):
            import_static(os.path.join(SRC, f))
finally:
    legacy_fbx(False)
for f in sorted(os.listdir(SRC)):
    if not (f.startswith("SM_Basement_") and f.endswith(".fbx")):
        continue
    sm = E.load_asset(f"{DEST}/{f[:-4]}")
    if not sm:
        rep["errors"].append(f"нет {f[:-4]}"); continue
    slots = list(sm.get_editor_property("static_materials"))
    for s in slots:
        name = str(s.get_editor_property("material_slot_name"))
        mat = E.load_asset(f"{MAT}/{name}") if E.does_asset_exist(f"{MAT}/{name}") else None
        if mat: s.set_editor_property("material_interface", mat)
        else: rep["errors"].append(f"{sm.get_name()}: слот {name} без материала")
    sm.set_editor_property("static_materials", slots)
    if f.startswith("SM_Basement_Cobwebs"):            # паутина без коллизии
        sm.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)
    E.save_loaded_asset(sm, False)
    bs = sm.get_editor_property("body_setup")
    rep["meshes"][sm.get_name()] = dict(slots=[str(s.get_editor_property("material_slot_name")) for s in slots],
                                        ucx=len(bs.get_editor_property("agg_geom").get_editor_property("convex_elems")))

# ---------- карта
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
if E.does_asset_exist(MAP):
    les.load_level(MAP)
    for a in actors.get_all_level_actors():
        if str(a.get_folder_path()).startswith(FOLDER):
            actors.destroy_actor(a)
else:
    les.new_level(MAP)

def spawn(cls, label, loc, rot=(0, 0, 0), sub="", obj=None):
    v, r = unreal.Vector(*loc), unreal.Rotator(roll=rot[0], pitch=rot[1], yaw=rot[2])
    a = actors.spawn_actor_from_object(obj, v, r) if obj else actors.spawn_actor_from_class(cls, v, r)
    a.set_actor_label(label)
    a.set_folder_path(FOLDER + ("/" + sub if sub else ""))
    rep["actors"] += 1
    return a

def point(a, cd, rgb, radius, shadows=True, vol=1.0):
    c = a.point_light_component
    c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
    c.set_editor_property("intensity", cd)
    c.set_editor_property("light_color", unreal.Color(r=rgb[0], g=rgb[1], b=rgb[2], a=255))
    c.set_editor_property("attenuation_radius", radius)
    c.set_editor_property("cast_shadows", shadows)
    c.set_editor_property("volumetric_scattering_intensity", vol)

# свет: лампочка над ареной, луч из продуха, огонь топки, светодиод в коробке, слабые холодные заливки
LIGHTS = {
    "Light_Bulb": (900.0, (255, 196, 128), 4500.0, True, 2.0),
    "Light_Furnace": (120.0, (255, 110, 40), 1400.0, True, 1.0),
    "SafeZone_Light": (60.0, (255, 196, 120), 1200.0, True, 1.0),
    "Light_Fill_01": (25.0, (150, 175, 220), 3200.0, False, 0.3),
    "Light_Fill_02": (25.0, (150, 175, 220), 3200.0, False, 0.3),
    "Light_Fill_03": (25.0, (150, 175, 220), 3200.0, False, 0.3),
}
rows = list(csv.DictReader(open(os.path.join(SRC, "ArenaBasement_Layout.csv"), encoding="utf-8")))
for r in rows:
    loc, yaw, kind, lab = (float(r["X"]), float(r["Y"]), float(r["Z"])), float(r["Yaw"]), r["Kind"], r["Label"]
    try:
        if kind == "StaticMesh":
            path = f"{DEST}/{r['Asset']}" if E.does_asset_exist(f"{DEST}/{r['Asset']}") else f"/Game/RiseAboveIt/Arena_Earth/{r['Asset']}"
            a = spawn(None, lab, loc, (0, 0, yaw), "SafeZone" if "SafeZone" in lab else "", E.load_asset(path))
            if r["Asset"].endswith("_Boundary"):
                a.set_actor_hidden_in_game(True)
            if r["Asset"].endswith("_Cobwebs"):
                a.static_mesh_component.set_collision_profile_name("NoCollision")
        elif kind == "PlayerStart":
            spawn(unreal.PlayerStart, lab, loc, (0, 0, yaw))
        elif kind == "PointLight":
            a = spawn(unreal.PointLight, lab, loc, sub="Lighting")
            point(a, *LIGHTS[lab])
        elif kind == "SpotLight":
            a = spawn(unreal.SpotLight, lab, loc, (0, -58, 90), "Lighting")    # из окна на стене вниз, в комнату (+Y UE)
            c = a.spot_light_component
            c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
            c.set_editor_property("intensity", 2500.0)
            c.set_editor_property("light_color", unreal.Color(r=170, g=200, b=255, a=255))
            c.set_editor_property("attenuation_radius", 6000.0)
            c.set_editor_property("inner_cone_angle", 8.0)
            c.set_editor_property("outer_cone_angle", 18.0)
            c.set_editor_property("volumetric_scattering_intensity", 4.0)
        elif kind == "TriggerBox":
            a = spawn(unreal.TriggerBox, lab, loc, sub="Triggers")
            size = [float(v) for v in r["Note"].split(": ")[1].split(" ")[0].split("x")]
            a.collision_component.set_editor_property("box_extent", unreal.Vector(size[0] / 2, size[1] / 2, size[2] / 2))
        else:
            spawn(unreal.TargetPoint, lab, loc, (0, 0, yaw), "Spawns")
    except Exception as e:
        rep["errors"].append(f"{lab}: {e}")

fog = spawn(unreal.ExponentialHeightFog, "Fog", (0, 0, 0), sub="Lighting")
fc = fog.component
for k, v in dict(fog_density=0.035, fog_height_falloff=0.08, enable_volumetric_fog=True, volumetric_fog_extinction_scale=1.5,
                 fog_inscattering_luminance=unreal.LinearColor(0.02, 0.022, 0.03, 1)).items():
    fc.set_editor_property(k, v)
ppv = spawn(unreal.PostProcessVolume, "PostProcess", (0, 0, 2000), sub="Lighting")
ppv.set_editor_property("unbound", True)
s = ppv.get_editor_property("settings")
for k, v in dict(override_auto_exposure_min_brightness=True, auto_exposure_min_brightness=0.6,
                 override_auto_exposure_max_brightness=True, auto_exposure_max_brightness=2.0,
                 override_vignette_intensity=True, vignette_intensity=0.7).items():
    try: s.set_editor_property(k, v)
    except Exception as e: rep["errors"].append(f"PPV {k}: {e}")
ppv.set_editor_property("settings", s)
les.save_current_level()
E.save_directory(DEST, True, True)
rep["rows"] = len(rows)
json.dump(rep, open(os.path.join(os.environ["TEMP"], "rai_basement_ue.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
unreal.log("[Basement] " + json.dumps(rep, ensure_ascii=False))
unreal.SystemLibrary.quit_editor()
