import unreal
E=unreal.EditorAssetLibrary; B="/Game/RiseAboveIt/Mobs/RatBoss"
m=E.load_asset(B+"/SK_RatBoss"); ss=unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
pa=ss.create_physics_asset(m)
unreal.log("[RatPA] created=%s"%(pa.get_path_name() if pa else None))
m=E.load_asset(B+"/SK_RatBoss"); pa=m.get_editor_property("physics_asset")
if pa:
    E.save_loaded_asset(pa,False)
E.save_loaded_asset(m,False)
