# Кадры блокаута «Подвала» только из выгрузки (Export/*.fbx + ArenaBasement_Layout.csv), как это соберёт UE.
#   blender.exe -b --factory-startup --python Arena_Basement/verify_basement.py -- [out_dir]
# Маркеры: зелёный — PlayerStart, красные — мыши/крысы, жёлтые — пауки, синие — летучие мыши, фиолетовый — босс, белый — лут.
# Workbench без теней: это блокаут, свет ставится в UE.
import bpy, os, sys, csv, math
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import basement_shape as S

EXP = os.path.join(HERE, "Export")
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else os.path.join(HERE, "verify")
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
for f in sorted(os.listdir(EXP)):
    if f.startswith("SM_Basement_") and f.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=os.path.join(EXP, f))
for o in scene.objects:
    if o.name.startswith("UCX_") or o.name.startswith("SM_Basement_Boundary"):
        o.hide_render = True

def marker(name, loc, yaw_ue, rgb, s=1.0):
    bpy.ops.mesh.primitive_cone_add(radius1=0.6 * s, depth=1.6 * s, location=loc + Vector((0, 0, 0.8 * s)))
    c = bpy.context.object
    c.name = name
    c.rotation_euler = (0, math.radians(90), -math.radians(yaw_ue))
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    c.data.materials.append(m)
    c["marker"] = True

COL = dict(PlayerStart=(0.1, 0.9, 0.2), Ground=(1.0, 0.15, 0.1), Spider=(1.0, 0.85, 0.1), Bat=(0.15, 0.4, 1.0),
           Boss=(0.65, 0.1, 0.95), Loot=(1, 1, 1))
rows = list(csv.DictReader(open(os.path.join(EXP, "ArenaBasement_Layout.csv"), encoding="utf-8")))
for r in rows:
    loc = Vector((float(r["X"]) / 100, -float(r["Y"]) / 100, float(r["Z"]) / 100))
    if r["Kind"] in ("PlayerStart", "TargetPoint"):
        key = next((k for k in COL if k in r["Label"]), "Ground")
        marker(r["Label"], loc, float(r["Yaw"]), COL[key])
    elif r["Asset"] == "SM_Safe_Workbench":                       # верстак — коричневый брусок-заглушка
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc + Vector((0, 0, 0.48)))
        b = bpy.context.object
        b.scale = (2.6, 1.6, 0.96)
        m = bpy.data.materials.new("bench")
        m.diffuse_color = (0.45, 0.28, 0.15, 1)
        b.data.materials.append(m)
        b["marker"] = True

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_shadows, sh.show_cavity = False, True
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.color = (0.05, 0.05, 0.06)
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
for o in scene.objects:
    if o.get("marker"):
        o.color = o.data.materials[0].diffuse_color
ceiling = [o for o in scene.objects if o.name.startswith("SM_Basement_Ceiling")]

cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 3000
cam.data.clip_start = 0.05

def shot(name, eye, target, lens=24, ortho=None, hide_ceiling=False):
    for o in ceiling:
        o.hide_render = hide_ceiling
    cam.location = Vector(eye)
    d = Vector(target) - Vector(eye)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    else:
        cam.data.type, cam.data.lens = "PERSP", lens
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("VERIFY shot", name)

shot("top", (-3, -5, 200), (-3, -4.99, 0), ortho=158, hide_ceiling=True)
shot("overview", (-95, -60, 70), (-5, 0, 0), lens=22, hide_ceiling=True)
scene.objects["PlayerStart"].hide_render = True           # кадр — глазами игрока со старта
shot("start", (S.START[0], S.START[1], 1.7), (-40, -1, 2.5), lens=18)
scene.objects["PlayerStart"].hide_render = False
shot("safezone", (-63, -1, 2.6), (-75.5, 9.6, 2.2), lens=18)
shot("junk", (-58, -11, 6), (-36, 5, 1), lens=18)
shot("tube", (-35, -4.6, 1.7), (-20, -4, 1.6), lens=18)
shot("tube_inside", (-27, -4, 1.4), (-10, -4, 1.4), lens=16)
shot("rack", (-8, -12.5, 3.5), (12, 8, 9), lens=16)
shot("under_shelf", (-7, 9.6, 1.4), (20, 9.6, 1.0), lens=18)
shot("shelf_top", (S.PLANK_X, 5.0, 13.3), (26, 10.5, 11.6), lens=18)
shot("from_shelf", (26, 7.5, 13.3), (48, -4, 2), lens=18)
shot("boss", (32, -7, 3.0), (62, 4, 6), lens=18)
