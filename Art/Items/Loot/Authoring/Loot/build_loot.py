# Лут Rise Above It!: мусор и части врагов, из которых собираются улучшения оружия на верстаке.
# Запуск: blender.exe -b --factory-startup --python Loot/build_loot.py  →  Loot/Export/SM_Loot_*.fbx + Loot/Loot.blend
# Тун-вид как у оружия (T_Palette_Toon + чёрный контур), размеры — как у деталей на оружии: подобрал шестерёнку —
# такая же встанет гардой. Начало координат — центр низа (предмет лежит на земле), лежат «как упали».
import bpy, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "Shared"))
sys.path.insert(0, os.path.join(HERE, "..", "Weapons"))
import lowpoly as lp
import weapon_kit as wk
import weapon_parts as wp
K = wp.WEAPON_SCALE["Spear"]          # детали на оружии в игре уменьшены (WEAPON_SCALE) — лут в том же масштабе
import weapon_parts as wp

OUT = os.path.join(HERE, "Export")
OUTLINE = 0.005
V = Vector

def tape(mb):
    """Рулончик скотча — нужен в каждом улучшении (им всё приматывается)."""
    wk.ring(mb, V((0, 0, 0.045)), (0, 0, 1), 0.075, 0.075, 0.03, "tape", "root", up=(1, 0, 0), seg=14, sides=6)
    mb.box(V((0.07, -0.01, 0.02)), (0.3, -1, 0), (0, 0, 1), 0.09, 0.03, 0.003, 0.028, 0.003, sw="tape", bone="root")

def gear(mb):
    """Шестерёнка из часов — гарда копья, барабан арбалета, кастет."""
    wk.gear(mb, V((0, 0, 0.012)), (0, 0, 1), 0.17, 22, 0.012, "brass", "root", up=(1, 0, 0), spokes=4)

def razor(mb):
    """Обломок лезвия бритвы — второй клинок копья."""
    wp.razor(mb, V((0, 0.2, 0.008)), 1.0)

def ball(mb):
    """Шарик подшипника — противовес копья."""
    mb.ellipsoid(V((0, 0, 0.08)), (0.08, 0.08, 0.08), 12, 8, "steel", "root")

def bead(mb):
    """Стеклянная микробусина — прицел арбалета."""
    wk.bead(mb, V((0, 0, 0.042)), 0.042, "glass", "root")

def hair(mb):
    """Свёрнутый волос — вторая тетива арбалета."""
    wk.coil(mb, V((0, 0, 0.01)), (0, 0, 1), 0.11, 0.09, 0.03, 3, 0.008, "hair", "root", wobble=0.1, seed=3)

def wire(mb):
    """Моток медной жилы из провода — крепёж, электрокастет."""
    wk.coil(mb, V((0, 0, 0.04)), (1, 0, 0), 0.04, 0.04, 0.16, 7, 0.007, "copper", "root", up=(0, 0, 1), seed=5)
    mb.tube([V((0.08, 0.035, 0.05)), V((0.15, 0.06, 0.02)), V((0.2, 0.02, 0.006))], [0.007] * 3, 4, "copper", "root")

def capacitor(mb):
    """SMD-конденсатор с платы — электрокастет."""
    mb.box(V((-0.07, 0, 0.0)), (1, 0, 0), (0, 1, 0), 0.14, 0.05, 0.045, sw="wood_dry", bone="root", bevel=0.008)
    for x in (-0.09, 0.07):
        mb.box(V((x, 0, -0.002)), (1, 0, 0), (0, 1, 0), 0.03, 0.054, 0.05, sw="steel", bone="root", bevel=0.004)

def bandage(mb):
    """Обрывок бинта — обмотки кулаков."""
    mb.tube([V((-0.1, 0, 0.045)), V((0.0, 0, 0.045)), V((0.1, 0, 0.045))], [0.045, 0.047, 0.045], 8, "bandage", "root")   # скатка
    wk.coil(mb, V((-0.1, 0, 0.045)), (1, 0, 0), 0.05, 0.05, 0.2, 4, 0.008, "bandage", "root", up=(0, 0, 1), seed=8)
    mb.tube([V((0.08, -0.04, 0.02)), V((0.2, -0.1, 0.008)), V((0.32, -0.08, 0.005))], [0.03, 0.028, 0.02], 4, "bandage", "root")

def chitin(mb):
    """Обломок щитка клеща — дроп с клеща (валюта крафта, позже — тир оружия)."""
    wk.shell(mb, 0.17, -0.17, 0.2, 1.05, 0.02, "scutum", "root", z=0.2, seed=11, inner_sw="body_red")

def proboscis(mb):
    """Обломок хоботка комара — дроп с комара."""
    mb.tube([V((0, 0.2, 0.025)), V((0, 0.0, 0.03)), V((0.01, -0.22, 0.02)), V((0.02, -0.34, 0.012))],
            [0.034, 0.028, 0.016, 0.0], 6, "mosquito", "root")
    mb.ellipsoid(V((0, 0.21, 0.035)), (0.055, 0.05, 0.04), 8, 5, "joints", "root")   # обломанное основание

# ---------- «Канава»: части врагов ----------

def snake_fang(mb):
    """Клык змеи — дроп со змеи, он же снаряд арбалета (Weapons/Projectiles/SM_Proj_SnakeFang)."""
    wp.fang(mb, V((0, 0.3, 0.09)))

def snake_scale(mb):
    """Лоскут сброшенной змеиной шкуры: изогнутая полоса с ромбами чешуи, светлое брюхо снизу."""
    rnd = __import__("random").Random(4)
    for i in range(6):                                            # полоса из чешуй, слегка волной
        for j in range(-2, 3):
            x, y = j * 0.055 + (0.027 if i % 2 else 0), 0.16 - i * 0.065
            z = 0.012 + 0.012 * math.cos(j * 0.6) + 0.006 * math.sin(i * 1.3) + 0.004 * (i % 2)
            sw = "frog_dark" if (i + j) % 3 == 0 else "grass"
            wk.plate(mb, [(0, 0.05), (0.034, 0), (0, -0.045), (-0.034, 0)], V((x, y, z)), (1, 0, 0.12 * j), (0, 1, 0.15),
                     0.0025 + rnd.uniform(0, 0.001), sw, "root")
    wk.plate(mb, [(-0.14, 0.2), (0.14, 0.2), (0.15, -0.2), (-0.13, -0.21)], V((0, 0, 0.006)), (1, 0, 0), (0, 1, 0),
             0.005, "frog_belly", "root")

def lizard_plate(mb):
    """Костяная бляшка с хребта ящерицы: бугристый щиток с гребнем-шипом."""
    mb.ellipsoid(V((0, 0, 0.04)), (0.13, 0.16, 0.05), 10, 6, "frog_green", "root", noise=0.012)
    for x, y in ((-0.06, 0.06), (0.05, 0.07), (-0.05, -0.07), (0.06, -0.05), (0.0, 0.0)):
        mb.ellipsoid(V((x, y, 0.07)), (0.035, 0.035, 0.022), 6, 4, "leaf_dark", "root")
    wk.spike(mb, V((0, 0.05, 0.07)), V((0, -0.02, 0.2)), 0.04, "mud", "root", sides=5)

def toad_gland(mb):
    """Ядовитая железа жабы: бугристый мешочек с капающим жёлтым ядом."""
    mb.ellipsoid(V((0, 0, 0.07)), (0.11, 0.09, 0.075), 10, 7, "mud", "root", noise=0.015)
    for x, y, r in ((0.05, 0.03, 0.03), (-0.04, 0.05, 0.026), (0.0, -0.05, 0.03), (-0.06, -0.02, 0.022)):
        mb.ellipsoid(V((x, y, 0.12)), (r, r, r * 0.8), 6, 4, "frog_belly", "root")    # бородавки
    mb.ellipsoid(V((0.1, -0.02, 0.03)), (0.03, 0.03, 0.045), 6, 4, "frog_lime", "root")  # капля яда
    mb.ellipsoid(V((0.14, -0.05, 0.008)), (0.045, 0.035, 0.008), 6, 3, "frog_lime", "root")  # лужица

def frog_web(mb):
    """Перепонка с лапы лягушки: три тонких пальца с шариками на концах, между ними перепонка."""
    tips = [V((-0.13, -0.2, 0.012)), V((0.0, -0.25, 0.012)), V((0.13, -0.2, 0.012))]
    base = V((0, 0.08, 0.018))
    for t in tips:
        mb.tube([base, base.lerp(t, 0.5) + V((0, 0, 0.01)), t], [0.022, 0.016, 0.012], 5, "frog_green", "root")
        mb.ellipsoid(t, (0.025, 0.025, 0.016), 6, 4, "frog_lime", "root")
    for a, b in zip(tips, tips[1:]):                              # перепонка — тонкая пластина между пальцами
        mid = (a + b) / 2 + V((0, 0.06, 0))
        wk.plate(mb, [(0, 0), ((a - base).x, (a - base).y * 0.92), ((mid - base).x, (mid - base).y),
                      ((b - base).x, (b - base).y * 0.92)], base + V((0, 0, -0.004)), (1, 0, 0), (0, 1, 0),
                 0.004, "frog_belly", "root")
    mb.ellipsoid(base + V((0, 0.03, 0)), (0.05, 0.05, 0.028), 7, 4, "frog_green", "root")   # обрывок лапы

# ---------- детали покруче: электроника и механика ----------

def spring(mb):
    """Пружина из шариковой ручки — возвратный механизм, усиление натяжения арбалета."""
    wk.coil(mb, V((0, 0.17, 0.035)), (0, -1, 0), 0.035, 0.03, 0.34, 11, 0.006, "steel", "root", up=(0, 0, 1),
            sides=5, seed=2)

def circuit(mb):
    """Обломок печатной платы: зелёная плата, чёрный чип с ножками, медные дорожки, рваный край."""
    wk.plate(mb, [(-0.17, 0.12), (0.12, 0.13), (0.17, 0.05), (0.13, -0.02), (0.16, -0.12), (-0.16, -0.13),
                  (-0.12, 0.0)], V((0, 0, 0.008)), (1, 0, 0), (0, 1, 0), 0.008, "pcb_green", "root")
    mb.box(V((-0.05, 0, 0.016)), (1, 0, 0), (0, 0, 1), 0.1, 0.08, 0.02, sw="char", bone="root", bevel=0.004)
    for k in range(5):                                            # ножки чипа
        for s in (1, -1):
            mb.box(V((-0.045 + k * 0.02, s * 0.045, 0.017)), (0, s, 0), (0, 0, 1), 0.018, 0.007, 0.004,
                   sw="steel", bone="root")
    for y0, x1 in ((0.07, 0.15), (-0.08, 0.13), (0.1, -0.15)):    # дорожки
        mb.box(V((0.06 if x1 > 0 else -0.06, y0, 0.0165)), (1 if x1 > 0 else -1, 0, 0), (0, 0, 1), abs(x1) - 0.06,
               0.01, 0.002, sw="brass", bone="root")
    mb.ellipsoid(V((0.1, -0.05, 0.03)), (0.018, 0.018, 0.018), 6, 4, "steel", "root")    # капля припоя
    mb.box(V((0.08, 0.04, 0.016)), (1, 0, 0), (0, 0, 1), 0.05, 0.025, 0.02, sw="wood_dry", bone="root", bevel=0.003)

def battery(mb):
    """Батарейка-таблетка (CR2032): плоский стальной диск с выпуклым «плюсом» и надписью-полосой."""
    mb.tube([V((0, 0, 0.0)), V((0, 0, 0.002)), V((0, 0, 0.034)), V((0, 0, 0.036))], [0.12, 0.13, 0.13, 0.12], 16,
            "steel", "root")
    mb.tube([V((0, 0, 0.034)), V((0, 0, 0.04)), V((0, 0, 0.041))], [0.1, 0.1, 0.0], 16, "tape", "root")
    for f, t in (((1, 0, 0), 0.05), ((0, 1, 0), 0.05)):           # «+»
        mb.box(V((0, 0, 0.041)) - V(f) * t / 2, f, (0, 0, 1), t, 0.012, 0.004, sw="char", bone="root")

def led(mb):
    """Красный светодиод: купол-колпачок с ободком и двумя ножками, одна длиннее (анод)."""
    mb.tube([V((0, 0, 0.0)), V((0, 0, 0.012)), V((0, 0, 0.016))], [0.06, 0.06, 0.05], 10, "cap_red", "root")
    mb.tube([V((0, 0, 0.016)), V((0, 0, 0.09)), V((0, 0, 0.12)), V((0, 0, 0.135))], [0.05, 0.05, 0.035, 0.0], 10,
            "emissive", "root")
    for x, L in ((-0.02, 0.22), (0.02, 0.16)):
        mb.tube([V((x, 0, 0.0)), V((x, 0, -0.01)), V((x + 0.01, -L * 0.6, -0.01)), V((x + 0.02, -L, -0.005))],
                [0.006] * 4, 4, "steel", "root")

# ---------- лут по локациям (2026-12-21): Земля — мусор (выше), Канава — пружины и медь, Подвал — электроника ----------

def copper_pipe(mb):
    """Обрезок медной трубки с патиной — второе остриё копья и прицел арбалета Канавы."""
    a, b = V((0, 0.2, 0.035)), V((0, -0.16, 0.035))
    mb.tube([a, a.lerp(b, 0.5), b], [0.035, 0.035, 0.035], 10, "copper", "root")
    mb.tube([b, V((0, -0.22, 0.04)), V((0, -0.3, 0.05))], [0.035, 0.024, 0.0], 10, "copper", "root")   # косой срез
    wk.ring(mb, a, (0, 1, 0), 0.035, 0.035, 0.007, "char", "root", seg=10)                          # тёмный торец
    for y in (0.08, -0.06):
        wk.ring(mb, V((0, y, 0.035)), (0, 1, 0), 0.037, 0.037, 0.006, "frog_lime", "root", seg=8)    # пятна патины

def leaf_spring(mb):
    """Рессора: три изогнутых стальных листа, стянутых медным хомутом, — вторые плечи арбалета Канавы."""
    for k, ln in enumerate((1.0, 0.72, 0.45)):
        pts = [V((-0.3 * ln, 0, 0.012 + 0.06 * ln ** 2 + k * 0.014)), V((-0.15 * ln, 0, 0.012 + 0.015 * ln + k * 0.014)),
               V((0.0, 0, 0.012 + k * 0.014)), V((0.15 * ln, 0, 0.012 + 0.015 * ln + k * 0.014)),
               V((0.3 * ln, 0, 0.012 + 0.06 * ln ** 2 + k * 0.014))]
        wk.splinter(mb, pts, [0.03 * (0.9 + 0.1 * ln)] * 5, "steel", "root", flat=0.25, jitter=0, twist=0, seed=60 + k)
    mb.box(V((-0.03, 0, 0.03)), (1, 0, 0), (0, 1, 0), 0.06, 0.04, 0.03, sw="copper", bone="root", bevel=0.006)

def clock_spring(mb):
    """Заводная спираль из будильника — барабан арбалета Канавы."""
    pts = []
    for i in range(61):
        t = i / 60
        a = t * 2 * math.pi * 3.5
        r = 0.02 + 0.09 * t
        pts.append(V((r * math.cos(a), r * math.sin(a), 0.012)))
    mb.tube(pts, [0.007] * len(pts), 4, "steel", "root")
    mb.tube([pts[-1], pts[-1] + V((0.04, 0.03, 0)), pts[-1] + V((0.06, 0.02, 0.0))], [0.007] * 3, 4, "steel", "root")
    mb.tube([V((0, 0, 0)), V((0, 0, 0.03))], [0.015, 0.015], 6, "brass", "root")                       # ось

def electro_cap(mb):
    """Электролитический конденсатор: синий бочонок, светлая полоса «−», крестик на торце, две ножки — копьё Подвала."""
    mb.tube([V((0, 0.07, 0.03)), V((0, 0.065, 0.03)), V((0, -0.06, 0.03)), V((0, -0.07, 0.03))],
            [0.024, 0.03, 0.03, 0.026], 10, "doll_blue", "root")
    mb.box(V((0.028, -0.055, 0.03)), (0, 1, 0), (0, 0, 1), 0.11, 0.012, 0.004, sw="bandage", bone="root")
    mb.tube([V((0, -0.07, 0.03)), V((0, -0.074, 0.03))], [0.024, 0.0], 10, "steel", "root")
    for dx, L in ((-0.01, 0.17), (0.01, 0.13)):
        mb.tube([V((dx, 0.07, 0.03)), V((dx, 0.07 + L * 0.5, 0.02)), V((dx * 2, 0.07 + L, 0.005))], [0.004] * 3, 4,
                "steel", "root")

def dc_motor(mb):
    """Моторчик от игрушки: стальной корпус, медный торец с щёточками, вал с шестерёнкой — барабан арбалета Подвала."""
    mb.tube([V((0, 0.07, 0.05)), V((0, 0.065, 0.05)), V((0, -0.06, 0.05)), V((0, -0.065, 0.05))],
            [0.04, 0.05, 0.05, 0.04], 12, "steel", "root")
    mb.tube([V((0, 0.07, 0.05)), V((0, 0.085, 0.05))], [0.038, 0.032], 12, "brass", "root")
    for s in (-1, 1):
        mb.box(V((s * 0.022, 0.09, 0.05)), (0, 1, 0), (1, 0, 0), 0.03, 0.006, 0.012, sw="copper", bone="root")
    mb.tube([V((0, -0.065, 0.05)), V((0, -0.11, 0.05))], [0.006] * 2, 5, "steel", "root")
    wk.gear(mb, V((0, -0.11, 0.05)), (0, 1, 0), 0.045, 10, 0.008, "brass", "root", up=(0, 0, 1), spokes=0)
    for sw, dz in (("cap_red", 0.012), ("char", -0.012)):
        mb.tube([V((0.015, 0.09, 0.05 + dz)), V((0.07, 0.16, 0.02 + dz)), V((0.1, 0.2, 0.006))], [0.006] * 3, 4, sw, "root")

LOOT = [("Tape", tape), ("Gear", gear), ("RazorShard", razor), ("BearingBall", ball), ("GlassBead", bead),
        ("Hair", hair), ("CopperWire", wire), ("Capacitor", capacitor), ("Bandage", bandage),
        ("TickChitin", chitin), ("MosquitoNeedle", proboscis),
        ("SnakeFang", snake_fang), ("SnakeSkin", snake_scale), ("LizardPlate", lizard_plate),
        ("ToadGland", toad_gland), ("FrogWeb", frog_web),
        ("Spring", spring), ("CircuitBoard", circuit), ("CoinBattery", battery), ("LED", led),
        ("CopperPipe", copper_pipe), ("LeafSpring", leaf_spring), ("ClockSpring", clock_spring),
        ("ElectroCap", electro_cap), ("DCMotor", dc_motor)]
# Какой лут на какой локации (для README и иконок): Земля — мусор, Канава — пружины/медь, Подвал — электроника.
TIERS = {"Earth": ["Tape", "Gear", "RazorShard", "BearingBall", "GlassBead", "Hair", "CopperWire", "Capacitor", "Bandage",
                   "TickChitin", "MosquitoNeedle"],
         "Ditch": ["Spring", "CopperPipe", "LeafSpring", "ClockSpring",
                   "SnakeFang", "SnakeSkin", "LizardPlate", "ToadGland", "FrogWeb"],
         "Basement": ["CircuitBoard", "CoinBattery", "LED", "ElectroCap", "DCMotor"]}
ONLY = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []   # -- SnakeFang ... — только эти

lp.clear_scene()
os.makedirs(OUT, exist_ok=True)
mat = lp.palette_material("M_Palette_Toon", toon=True)
objs = []
for i, (name, fn) in enumerate(LOOT):
    if ONLY and name not in ONLY:
        continue
    mb = lp.MeshBuilder(seed=40 + i)
    fn(mb)
    obj = mb.finish(f"SM_Loot_{name}", [mat], smooth_angle=35)
    lo = min(v.co.z for v in obj.data.vertices)
    for v in obj.data.vertices:                                  # дно на z = 0, масштаб как у оружия в игре
        v.co.z -= lo
        v.co *= K
    lp.toonify(obj)
    lp.add_outline(obj, OUTLINE)
    objs.append(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, obj.name + ".fbx"), use_selection=True, object_types={"MESH"},
                             apply_scale_options="FBX_SCALE_ALL", bake_anim=False, mesh_smooth_type="FACE",
                             use_mesh_modifiers=True)
    d = obj.dimensions
    print(f"LOOT {obj.name}: tris={sum(len(p.vertices) - 2 for p in obj.data.polygons)} size={d.x:.2f}x{d.y:.2f}x{d.z:.2f} m")
for i, o in enumerate(objs):                                     # раскладка для превью
    o.location = ((i % 6) * 0.6 - 1.5, (i // 6) * 0.7, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "Loot.blend"))
print("LOOT: done")
