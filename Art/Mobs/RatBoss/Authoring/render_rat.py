# Превью крысы: лист ключевых кадров всех анимаций или кадры для ролика.
#   blender -b RatBoss/RatBoss.blend --python RatBoss/render_rat.py -- sheet      → preview/sheet/<anim>_<f>.png
#   blender -b RatBoss/RatBoss.blend --python RatBoss/render_rat.py -- video      → preview/video/f_####.png (все анимации подряд)
import bpy, sys, json
from pathlib import Path
from mathutils import Vector as V
H = Path(__file__).resolve().parent; mode = sys.argv[sys.argv.index('--') + 1]
meta = json.loads((H / 'build_report.json').read_text(encoding='utf-8')); sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'
sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.background_type = 'WORLD'
sc.world = sc.world or bpy.data.worlds.new('World'); sc.world.color = (.18, .19, .17); sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = (640, 400) if mode == 'sheet' else (960, 600)
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, -.02)); g = bpy.data.materials.new('Ground'); g.diffuse_color = (.26, .27, .24, 1)
bpy.context.object.data.materials.append(g)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
look = V((0, 1.0, 3.9)); cam.location = V((17, -17, 8.5)); cam.rotation_euler = (look - cam.location).to_track_quat('-Z', 'Y').to_euler()
order = ['Idle', 'Run', 'Intro', 'Attack_Bite', 'Attack_Swipe', 'Attack_TailWhip', 'Hit', 'Death']
out = H / 'preview' / mode; out.mkdir(parents=True, exist_ok=True)
k = 0
for name in order:
    end = meta['clips'][name]['frames']
    frames = [0, end // 3, (2 * end) // 3, end] if mode == 'sheet' else range(end + 1)
    if mode == 'sheet' and name in ('Attack_Bite', 'Attack_Swipe', 'Attack_TailWhip', 'Intro'):
        m = dict(meta['markers'])[name][0][1]; frames = [0, m - 8, m, end]
    arm.animation_data.action = bpy.data.actions['A_RatBoss_' + name]
    for f in frames:
        sc.frame_set(f); bpy.context.view_layer.update()
        sc.render.filepath = str(out / (f'{name}_{f:03d}.png' if mode == 'sheet' else f'f_{k:04d}.png')); bpy.ops.render.render(write_still=True); k += 1
print('RAT RENDER PASS', mode, k)
