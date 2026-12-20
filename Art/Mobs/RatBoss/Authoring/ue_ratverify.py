import unreal, json, os
E=unreal.EditorAssetLibrary; AL=unreal.AnimationLibrary; B="/Game/RiseAboveIt/Mobs/RatBoss"
m=E.load_asset(B+"/SK_RatBoss"); r={"mats":[s.get_editor_property("material_interface").get_name() for s in m.get_editor_property("materials")],"pa":bool(m.get_editor_property("physics_asset")),"anims":{}}
for a in E.list_assets(B,False):
    o=E.load_asset(a)
    if isinstance(o,unreal.AnimSequence):
        ev=AL.get_animation_notify_events(o)
        r["anims"][o.get_name()]=[len(ev),sum(1 for e in ev if e.notify and e.notify.get_editor_property("sound")),[str(x) for x in AL.get_unique_marker_names(o)],o.get_editor_property("skeleton").get_name()]
r["waves"]=len([a for a in E.list_assets("/Game/RiseAboveIt/Audio/Enemies/RatBoss",False)])
unreal.log("[RatV] "+json.dumps(r,ensure_ascii=False))
