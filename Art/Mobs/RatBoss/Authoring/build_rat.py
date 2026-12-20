"""Босс Канавы — крыса: оригинальная low-poly модель, скелет и анимации (без геймплея).
Запуск: blender -b --factory-startup --python RatBoss/build_rat.py
Масштаб как у босса-лягушки: ~4.5 м в холке, ~9 м нос–хвост + ~8 м хвост. Смотрит в −Y (как остальные мобы).
Выход: SK_RatBoss.fbx, A_RatBoss_<Idle|Run|Intro|Attack_Bite|Attack_Swipe|Attack_TailWhip|Hit|Death>.fbx, RatBoss.blend, build_report.json.
Маркеры урона в анимациях атак: Bite / Swipe / TailWhip (кадр удара)."""
import bpy, math, sys, json, hashlib
from pathlib import Path
from mathutils import Vector as V, Matrix as M
H = Path(__file__).resolve().parent; ROOT = H.parent
sys.path[:0] = [str(ROOT / 'Shared')]
import lowpoly as lp, rigkit as rk

lp.clear_scene(); mb = lp.MeshBuilder(seed=71)
palette = ROOT / 'Shared/T_Palette.png'; original_hash = hashlib.sha256(palette.read_bytes()).hexdigest()
image = bpy.data.images.load(str(palette), check_existing=True)
mat = bpy.data.materials.new('M_RatBoss'); shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
tex = mat.node_tree.nodes.new('ShaderNodeTexImage'); tex.image = image; tex.interpolation = 'Closest'
mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color']); shader.inputs['Roughness'].default_value = .85

spec = [('root', (0, 0, 0), (0, .3, 0), None, False),
        ('pelvis', (0, 2.6, 2.9), (0, .6, 3.0), 'root', False),
        ('chest', (0, .6, 3.0), (0, -1.5, 3.15), 'pelvis', True),
        ('neck', (0, -1.5, 3.15), (0, -2.5, 3.4), 'chest', True),
        ('head', (0, -2.5, 3.4), (0, -4.2, 3.2), 'neck', True),
        ('jaw', (0, -3.0, 2.95), (0, -4.6, 2.65), 'head', False)]

def torso_weight(y):
    if y > 2.0: return {'pelvis': 1.}
    if y > .6: q = (y - .6) / 1.4; return {'pelvis': q, 'chest': 1 - q}
    if y > -1.2: return {'chest': 1.}
    q = min(1., (-y - 1.2) / .9); return {'chest': 1 - q, 'neck': q}

# ---- тело: грушевидное, тяжёлые бёдра, сутулая спина
rows = [(4.25, 2.3, .38, .36), (3.85, 2.38, 1.15, 1.1), (3.1, 2.6, 1.95, 1.85), (2.0, 2.72, 2.25, 2.05), (.7, 2.75, 2.1, 1.9),
        (-.6, 2.82, 1.8, 1.7), (-1.6, 3.0, 1.38, 1.38), (-2.35, 3.2, 1.15, 1.15)]
faces = mb.loft([(V((0, y, z)), V((1, 0, 0)), V((0, 0, 1)), w, h) for y, z, w, h in rows], 18, 'mouse_grey', 'pelvis',
                ring_weights=[torso_weight(y) for y, *_ in rows])
for i, face in enumerate(faces):                       # светлое брюхо
    if math.sin(2 * math.pi * ((i % 18) + .5) / 18) < -.35: face[mb.L_SW] = lp.SW['coat']
# ---- голова: длинная морда, нос, резцы, глаза-бусины, большие уши (одно рваное), усы
mb.loft([(V((0, y, z)), V((1, 0, 0)), V((0, 0, 1)), w, h) for y, z, w, h in
         [(-2.3, 3.45, 1.12, 1.02), (-3.1, 3.42, 1.0, .9), (-4.0, 3.2, .72, .62), (-4.8, 2.98, .45, .4), (-5.35, 2.88, .22, .21)]],
        14, 'mouse_grey', 'head')
mb.ellipsoid((0, -5.42, 2.9), (.2, .14, .16), 10, 6, 'mouse_pink', 'head')                      # нос
mb.loft([(V((0, y, z)), V((1, 0, 0)), V((0, 0, 1)), w, h) for y, z, w, h in
         [(-3.1, 2.75, .62, .18), (-4.0, 2.62, .5, .16), (-4.75, 2.6, .28, .1)]], 12, 'coat', 'jaw')
mb.ellipsoid((0, -4.1, 2.72), (.42, .55, .03), 10, 5, 'blood', 'jaw')                            # пасть
for s in (1, -1):                                                                                 # резцы
    mb.tube([(s * .09, -5.1, 2.72), (s * .1, -5.18, 2.35), (s * .08, -5.12, 2.12)], [.09, .08, .03], 5, 'plastic_yellow', 'head')
    mb.tube([(s * .08, -4.68, 2.66), (s * .08, -4.8, 2.88)], [.07, .02], 5, 'plastic_yellow', 'jaw')
for side, s in [('l', 1), ('r', -1)]:
    eye = V((s * .7, -3.75, 3.75)); spec.append(('eye_' + side, eye, eye + V((s * .12, 0, 0)), 'head', False))
    mb.ellipsoid(eye, (.2, .26, .22), 10, 6, 'eye_black', 'eye_' + side)
    mb.ellipsoid(eye + V((s * .1, -.08, .1)), (.05, .05, .05), 6, 4, 'dew', 'eye_' + side)           # блик
    ear = V((s * .7, -2.7, 4.05)); spec.append(('ear_' + side, ear, ear + V((s * .3, .1, .6)), 'head', False))
    mb.ellipsoid(ear + V((s * .2, .1, .45)), (.12, .62, .62), 10, 6, 'mouse_grey', 'ear_' + side)
    mb.ellipsoid(ear + V((s * .25, -.02, .45)), (.05, .48, .48), 10, 6, 'mouse_pink', 'ear_' + side)
    if side == 'r':                                                                                # рваное ухо: тёмная зазубрина
        mb.ellipsoid(ear + V((s * .25, -.42, .85)), (.08, .2, .22), 6, 4, 'mouse_dark', 'ear_' + side)
    for k in range(4):                                                                             # усы
        a = math.radians(-18 + 12 * k)
        st = V((s * .32, -5.0, 2.98 + .05 * k))
        mb.tube([st, st + V((s * 1.6 * math.cos(a), -.35, 1.6 * math.sin(a)))], [.02, .004], 4, 'quartz', 'head')
mb.tube([(.55, -3.3, 4.05), (.9, -4.05, 3.6)], [.05, .04], 4, 'blood', 'head')                    # шрам над глазом
# ---- шерсть на загривке и спине (тёмные клочья) — силуэт босса
for k, (y, x) in enumerate([(2.9, .15), (2.1, -.2), (1.2, .1), (.3, -.15), (-.6, .2), (-1.4, 0)]):   # редкие клочья вдоль хребта
    bone = 'pelvis' if y > 1.2 else 'chest'; ztop = 2.72 + 2.05 if y > 0 else 2.82 + 1.7
    mb.ellipsoid((x, y, ztop - .05), (.22, .38, .16), 6, 4, 'mouse_dark', bone)
mb.ellipsoid((.3, -4.6, 3.2), (.14, .1, .08), 6, 4, 'grass_dry', 'head')                         # крошки приманки на морде
# ---- хвост: длинный голый, кольца чешуи
TN = 16; TP = [V((.25 * math.sin(math.pi * i / TN), 3.6 + 8.2 * i / TN, .45 + 1.9 * (1 - i / TN) ** 1.6)) for i in range(TN + 1)]
for i in range(TN): spec.append((f'tail_{i+1:02d}', TP[i], TP[i + 1], 'pelvis' if i == 0 else f'tail_{i:02d}', i > 0))
tr, tw = [], []
for j in range(TN * 3 + 1):
    t = j / (TN * 3); i = min(j // 3, TN - 1); q = j / 3 - i; c = TP[i].lerp(TP[i + 1], q); r = .5 * (1 - t) ** 1.1 + .03
    tr.append((c, V((1, 0, 0)), V((0, 0, 1)), r, r))
    w = {f'tail_{i+1:02d}': 1.}
    if q < .5 and i > 0: w = {f'tail_{i:02d}': .5 - q, f'tail_{i+1:02d}': .5 + q}
    if q > .5 and i < TN - 1: w = {f'tail_{i+1:02d}': 1.5 - q, f'tail_{i+2:02d}': q - .5}
    tw.append(w)
tf = mb.loft(tr, 10, 'rat_tail', 'tail_01', ring_weights=tw)
for i, face in enumerate(tf):
    if (i // 10) % 3 == 0: face[mb.L_SW] = lp.SW['mouse_pink']
# ---- лапы: 2-костный IK; задние — длинная стопа вперёд, передние — ладошки с пальцами
LEGS = {}
for typ in ('front', 'hind'):
    for side, s in [('l', 1), ('r', -1)]:
        key = typ + '_' + side; parent = 'chest' if typ == 'front' else 'pelvis'
        if typ == 'front':
            a, b, c, foot, pole = V((s * 1.25, -1.1, 2.55)), V((s * 1.55, -.6, 1.35)), V((s * 1.4, -1.5, .32)), V((0, -.75, 0)), V((s * .6, 3., 0))
        else:
            a, b, c, foot, pole = V((s * 1.65, 2.4, 2.55)), V((s * 2.0, 1.2, 1.5)), V((s * 1.8, 2.6, .36)), V((0, -1.5, 0)), V((s * .8, -3., 0))
        LEGS[key] = (a, b, c, s, parent, pole)
        for n, aa, bb, p, con in [(key + '_upper', a, b, parent, False), (key + '_lower', b, c, key + '_upper', True),
                                   (key + '_foot', c, c + foot, key + '_lower', True)]: spec.append((n, aa, bb, p, con))
        lr, lw = [], []
        for t in (0., .25, .5, .75, 1., 1.25, 1.5, 1.75, 2.):
            v = a.lerp(b, t) if t <= 1 else b.lerp(c, t - 1); axis = (b - a if t < 1 else c - b).normalized()
            u = axis.cross(V((0, 0, 1))).normalized(); up = axis.cross(u).normalized()
            r = (.85 if typ == 'hind' else .6) * (1.0 if t < .5 else .78 if t < 1.3 else .48)
            lr.append((v, u, up, r, r * .85)); blend = max(0., min(1., (t - .6) / .8)); lw.append({key + '_upper': 1 - blend, key + '_lower': blend})
        mb.loft(lr, 10, 'mouse_grey', key + '_upper', ring_weights=lw)
        mb.ellipsoid(c + foot * .5 + V((0, 0, -.12)), (.32 if typ == 'front' else .4, foot.length * .55 + .15, .14), 10, 6, 'mouse_pink', key + '_foot')
        for toe in range(4 if typ == 'front' else 5):
            x = (toe - (1.5 if typ == 'front' else 2)) * .14; st = c + foot + V((x, .05, -.14)); en = st + V((x * .4, -.35, -.06))
            mb.tube([st, en], [.06, .02], 5, 'mouse_pink', key + '_foot')
obj = mb.finish('SK_RatBoss', [mat], smooth_angle=40)
arm = lp.build_armature('SKEL_RatBoss', spec, roll_up_prefixes=('tail_',)); lp.bind_rigid(mb, arm)
B = arm.data.bones; R = {b.name: b.matrix_local.copy() for b in B}; RI = {n: m.inverted() for n, m in R.items()}; sc = bpy.context.scene
VG = [[(obj.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in obj.data.vertices]
CO = [v.co.copy() for v in obj.data.vertices]

exec(open(str(H / 'rat_anim.py'), encoding='utf-8').read())   # анимации — в rat_anim.py

def main():
    lp.export_mesh(arm, obj, str(H / 'SK_RatBoss.fbx'))
    lifts = {}
    for name, end, loop in ANIMS:
        key = rk.Keyer(arm, 'A_RatBoss_' + name); worst = 0.
        for f in range(end + 1):
            desired, bottom = pose(name, 0 if loop and f == end else f); worst = min(worst, bottom)
            for b in B: key._key(b.name, desired[b.name], desired[b.parent.name] if b.parent else None, f)
        lifts[name] = round(worst, 3)
        rk.export_anim(sc, arm, obj.name, str(H / f'A_RatBoss_{name}.fbx'), end, markers=MARKERS.get(name, []))
    arm.animation_data.action = bpy.data.actions['A_RatBoss_Idle']; sc.frame_set(0)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=str(H / 'RatBoss.blend'))
    assert hashlib.sha256(palette.read_bytes()).hexdigest() == original_hash
    dims = [max(v.co[i] for v in obj.data.vertices) - min(v.co[i] for v in obj.data.vertices) for i in range(3)]
    report = {'status': 'PASS', 'bones': len(B), 'triangles': sum(len(p.vertices) - 2 for p in obj.data.polygons),
              'size_m': [round(x, 2) for x in dims], 'clips': {n: {'frames': e, 'seconds': round(e / 30, 3), 'loop': q} for n, e, q in ANIMS},
              'markers': MARKERS, 'run_reference_speed_m_s': round(SPEED, 2), 'floor_lift_needed_m': lifts, 'root_motion': False}
    (H / 'build_report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8'); print('RAT BUILD PASS', json.dumps(report, ensure_ascii=False))

if __name__ == '__main__': main()
