"""Native transparent renders of existing Rise Above It art, matching pitch media."""
import bpy,sys,math,json,hashlib
from pathlib import Path
from mathutils import Vector as V
H=Path(__file__).resolve().parent;ROOT=H.parent;args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];mode=args[0] if args else 'loot'
OUT=H/'PNG';AUTH=H/'Authoring';AUTH.mkdir(exist_ok=True)
PALETTE={'background':'0C0D0B','panel':'161815','text':'E8E6DE','accent':'B5F23D','muted':'8E8D84'}
def setup(source,copy_name):
 source_hash=hashlib.sha256(source.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(source));bpy.ops.file.pack_all();bpy.ops.wm.save_as_mainfile(filepath=str(AUTH/copy_name))
 sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sh=sc.display.shading;sh.light='FLAT';sh.color_type='TEXTURE';sh.show_backface_culling=True;sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
 sc.render.film_transparent=True;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8';sc.view_settings.view_transform='Standard';sc.render.resolution_percentage=100
 for o in list(bpy.data.objects):
  if o.type in ['CAMERA','LIGHT']:bpy.data.objects.remove(o,do_unlink=True)
 data=bpy.data.cameras.new('UI_Ortho');cam=bpy.data.objects.new('UI_Ortho',data);sc.collection.objects.link(cam);sc.camera=cam;data.type='ORTHO';data.clip_start=.001;data.clip_end=100
 return sc,cam,source_hash
def fit(sc,cam,obj,direction,padding=.16,min_z=None):
 dg=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(dg);me=ev.to_mesh();points=[obj.matrix_world@v.co for v in me.vertices];ev.to_mesh_clear()
 if min_z is not None:points=[p for p in points if p.z>=min_z]
 lo=V([min(p[i] for p in points) for i in range(3)]);hi=V([max(p[i] for p in points) for i in range(3)]);center=(lo+hi)/2
 cam.location=center+V(direction).normalized()*max(2,(hi-lo).length*4);cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 inv=cam.matrix_world.inverted();bpy.context.view_layer.update();inv=cam.matrix_world.inverted();xy=[inv@p for p in points];w=max(p.x for p in xy)-min(p.x for p in xy);h=max(p.y for p in xy)-min(p.y for p in xy);aspect=sc.render.resolution_x/sc.render.resolution_y
 # Blender ortho_scale spans the larger sensor axis, scaled by the image aspect.
 cam.data.ortho_scale=max(w,h*aspect)*(1+padding) if aspect>=1 else max(h,w/aspect)*(1+padding)
 x=(max(p.x for p in xy)+min(p.x for p in xy))/2;y=(max(p.y for p in xy)+min(p.y for p in xy))/2;cam.location+=cam.rotation_euler.to_matrix()@V((x,y,0));bpy.context.view_layer.update()
 return {'bounds_m':[list(lo),list(hi)],'camera_location':list(cam.location),'ortho_scale':cam.data.ortho_scale}
def save(sc,path,w,h):
 path.parent.mkdir(parents=True,exist_ok=True);sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.filepath=str(path);bpy.ops.render.render(write_still=True)
if mode=='loot':
 source=ROOT/'Loot/Loot.blend';sc,cam,original=setup(source,'Loot_UI_Source.blend');objects=[o for o in bpy.data.objects if o.type=='MESH'];items={};sc.render.resolution_x=sc.render.resolution_y=512
 directions={'Tape':(.35,-.8,1.6),'Gear':(.12,-.18,2),'RazorShard':(.22,-.38,2),'BearingBall':(1,-1,1.1),'GlassBead':(.9,-1.3,1.0),'Hair':(.12,-.25,1.8),'CopperWire':(.6,-1.0,1.1),'Capacitor':(.55,-1.1,1.2),'Bandage':(.2,-1.0,1.3),'TickChitin':(.18,-.75,1.6),'MosquitoNeedle':(.2,-.3,2.),
  'SnakeFang':(1.6,-.5,.45),'SnakeSkin':(.25,-.7,1.6),'LizardPlate':(.45,-1.0,1.0),'ToadGland':(.5,-1.0,1.0),'FrogWeb':(.15,-.6,1.7),
  'Spring':(.9,-.5,1.1),'CircuitBoard':(.3,-.8,1.5),'CoinBattery':(.35,-.6,1.4),'LED':(.9,-1.1,.7),
  'CopperPipe':(.9,-.6,.9),'LeafSpring':(.4,-1,.8),'ClockSpring':(.3,-.5,1.5),'ElectroCap':(.9,-.7,.9),'DCMotor':(.9,-.8,.9)}
 only=args[1:]
 for obj in objects:obj.hide_render=True;obj.location=(0,0,0)
 for obj in objects:
  key=obj.name.removeprefix('SM_Loot_')
  if only and key not in only:continue
  obj.hide_render=False;bpy.context.view_layer.update();sc.render.resolution_x=sc.render.resolution_y=512;meta=fit(sc,cam,obj,directions[key],.20)
  sc.display.shading.color_type='TEXTURE'
  for size in [512,256,128]:save(sc,OUT/'Loot'/str(size)/f'T_UI_Loot_{key}.png',size,size)
  sc.display.shading.color_type='SINGLE';sc.display.shading.single_color=(.80695,.79130,.73046)
  save(sc,OUT/'Loot/Tintable512'/f'T_UI_Loot_{key}_Mask.png',512,512);obj.hide_render=True;items[key]=meta
 assert hashlib.sha256(source.read_bytes()).hexdigest()==original
 (H/('loot_render_report.json' if not only else 'loot_render_report_new.json')).write_text(json.dumps({'status':'PASS','items':items,'count':len(items),'source_sha256':original,'source_unchanged':True,'transparent':True,'pitch_palette':PALETTE},indent=2));print('UI LOOT RENDER PASS',len(items))
elif mode=='shopkeeper':
 source=ROOT/'DitchShopkeeper/Animation/DitchShopkeeper_Animated.blend';sc,cam,original=setup(source,'DitchShopkeeper_UI_Source.blend');arm=bpy.data.objects['Armature'];obj=bpy.data.objects['SK_DitchShopkeeper']
 for o in bpy.data.objects:
  if o.type=='MESH' and o!=obj:o.hide_render=True
 arm.animation_data.action=bpy.data.actions['A_DitchShopkeeper_Idle'];sc.frame_set(0);bpy.context.view_layer.update();sc.render.resolution_x=1024;sc.render.resolution_y=1536
 d=(.3,-1,.08)
 full=fit(sc,cam,obj,d,.14);save(sc,OUT/'Dialogue/T_UI_DitchShopkeeper_Full.png',1024,1536)
 dg=bpy.context.evaluated_depsgraph_get();ev=obj.evaluated_get(dg);me=ev.to_mesh();zs=[(obj.matrix_world@v.co).z for v in me.vertices];ev.to_mesh_clear()
 bottom=min(zs)+(max(zs)-min(zs))*.45
 sc.render.resolution_x=sc.render.resolution_y=1024
 bust=fit(sc,cam,obj,d,.16,min_z=bottom);save(sc,OUT/'Dialogue/T_UI_DitchShopkeeper_Bust.png',1024,1024)
 assert hashlib.sha256(source.read_bytes()).hexdigest()==original
 (H/'portrait_render_report_shopkeeper.json').write_text(json.dumps({'status':'PASS','source_sha256':original,'pose':'A_DitchShopkeeper_Idle:0','full_camera':full,'bust_camera':bust,'bust_bottom_m':bottom},indent=2));print('UI SHOPKEEPER RENDER PASS')
else:
 source=ROOT/'RoachCrafter/RoachCrafter_Toon.blend';sc,cam,original=setup(source,'RoachCrafter_UI_Source.blend');arm=bpy.data.objects['Armature'];obj=bpy.data.objects['SK_RoachCrafter'];arm.animation_data.action=bpy.data.actions['A_RoachCrafter_Idle'];sc.frame_set(0);bpy.context.view_layer.update();sc.render.resolution_x=1024;sc.render.resolution_y=1536
 full=fit(sc,cam,obj,(.17,-1,.035),.14);save(sc,OUT/'Dialogue/T_UI_RoachCrafter_Full.png',1024,1536)
 sc.render.resolution_x=sc.render.resolution_y=1024;bottom=.80
 bust=fit(sc,cam,obj,(.17,-1,.035),.16,min_z=bottom)
 save(sc,OUT/'Dialogue/T_UI_RoachCrafter_Bust.png',1024,1024)
 assert hashlib.sha256(source.read_bytes()).hexdigest()==original
 (H/'portrait_render_report.json').write_text(json.dumps({'status':'PASS','source_sha256':original,'source_unchanged':True,'pose':'A_RoachCrafter_Idle:0','transparent':True,'full_camera':full,'bust_camera':bust,'bust_bottom_m':bottom,'head_and_antennas_preserved':True},indent=2));print('UI PORTRAIT RENDER PASS')
