"""Оружие третьей локации («Подвал»): те же копьё и арбалет, вид и улучшения из электроники.
Координаты и механика (хваты, тетива, болт) — как у первой локации (weapon_parts), чтобы подходили анимации рук.
Сборка: blender -b --factory-startup --python Weapons/build_assembly.py -- --set Basement
Лут под улучшения: CircuitBoard, ElectroCap, CoinBattery, LED, DCMotor (Loot/build_loot.py)."""
import math
from mathutils import Vector
import weapon_kit as wk
import weapon_parts as old

Y = old.Y
SCOPE_Y = old.SCOPE_Y

# ---------------------------------------------------------------- копьё «Обрыв»
def snap_blade(mb, origin, scale=1.0, z=0.0, bone="root"):
    """Отломанный сегмент лезвия канцелярского ножа: косой срез на конце, риски для отламывания."""
    S = lambda pts: [(x * scale, y * scale) for x, y in pts]
    o = Vector(origin) + Vector((0, 0, z))
    wk.plate(mb, S([(-.06, .08), (.06, .08), (.06, -.3), (-.06, -.44)]), o, (1, 0, 0), (0, 1, 0), .006, "steel", bone)
    wk.plate(mb, S([(.06, .08), (.075, .08), (.075, -.31), (-.06, -.46), (-.06, -.44), (.06, -.3)]), o,
             (1, 0, 0), (0, 1, 0), .003, "dew", bone)                       # заточенная кромка
    for k in range(4):                                                     # косые риски
        y0 = (.02 - k * .09) * scale
        mb.box(o + Vector((-.05 * scale, y0 + .05 * scale, .0062)), (1, -1, 0), (1, 1, 0), .14 * scale, .003, .0015, sw="trash_metal", bone=bone)

def spear_base(mb):
    """Древко — обрезок толстого сетевого кабеля, на конце торчит медная жила, клинок — сегмент ножа."""
    pts = [Y(.78), Y(.45, .004, .006), Y(.1, .008, .012), Y(-.3, .006, .012), Y(-.7, .002, .006), Y(-.86)]
    mb.tube(pts, [.032, .033, .034, .033, .031, .029], 8, "mouse_dark", "root")
    mb.tube([Y(.8), Y(.79), Y(.785)], [.02, .03, .0], 8, "copper", "root")          # торец с жилой
    for k in range(5):                                                              # распушённые жилы впереди
        a = 2 * math.pi * k / 5
        mb.tube([Y(-.84, .012 * math.cos(a), .012 * math.sin(a)), Y(-.92, .018 * math.cos(a), .016 * math.sin(a))],
                [.006, .005], 4, "copper", "root")
    snap_blade(mb, Y(-.85), 1.15)
    wk.coil(mb, Y(-.78), (0, -1, 0), .04, .033, .13, 6, .008, "copper", "root", wobble=.06)
    mb.tube([Y(.55), Y(.2), Y(-.12)], [.035, .037, .034], 8, "doll_blue", "root")     # синяя изолента
    wk.coil(mb, Y(.55), (0, -1, 0), .037, .032, .67, 8, .006, "doll_blue", "root", wobble=.04, seed=9)
    mb.tube([Y(.56, .03, -.02), Y(.6, .05, -.06), Y(.62, .045, -.1)], [.012, .01, .006], 4, "doll_blue", "root")
    for y in (.3, -.4):                                                              # маркировка кабеля
        wk.ring(mb, Y(y), (0, 1, 0), .034, .034, .004, "steel", "root", seg=10)

def circuit_guard(mb):
    """1: гарда — обломок печатной платы поперёк древка: чип, дорожки, капли припоя."""
    c = Y(-.73)
    wk.plate(mb, [(-.17, -.05), (-.1, -.07), (.16, -.06), (.18, .0), (.15, .055), (-.12, .06), (-.18, .02)], c,
             (1, 0, 0), (0, 0, 1), .009, "pcb_green", "root")
    for x in (-.09, .09):
        mb.box(c + Vector((x - .03, -.012, 0)), (1, 0, 0), (0, 0, 1), .06, .028, .012, sw="char", bone="root", bevel=.004)
    for x, zz in ((-.15, .03), (.03, -.04), (.13, .035)):
        mb.box(c + Vector((x, -.01, zz)), (1, 0, 0), (0, 0, 1), .05, .012, .008, sw="brass", bone="root")
    for x, zz in ((-.13, -.03), (.06, .04), (.15, -.03)):
        mb.ellipsoid(c + Vector((x, -.012, zz)), (.012, .012, .012), 6, 4, "steel", "root")
    wk.coil(mb, Y(-.66), (0, -1, 0), .041, .034, .05, 3, .006, "copper", "root", seed=21)

def capacitor_blade(mb):
    """2: второй сегмент ножа внахлёст + электролитический конденсатор сбоку, выводы припаяны к лезвию — бьёт искрой."""
    snap_blade(mb, Y(-1.12, .012), 1.1, z=.016)
    c = Y(-.98, .07, .02)
    mb.tube([c + Vector((0, .05, 0)), c + Vector((0, .045, 0)), c + Vector((0, -.04, 0)), c + Vector((0, -.05, 0))],
            [.02, .028, .028, .022], 10, "doll_blue", "root")
    mb.box(c + Vector((.026, -.04, 0)), (0, 1, 0), (0, 0, 1), .085, .012, .004, sw="bandage", bone="root")  # полоса «−»
    for dx in (-.008, .008):
        mb.tube([c + Vector((dx, -.05, 0)), c + Vector((dx - .03, -.09, -.005)), Y(-1.14, dx * .5, .02)],
                [.004] * 3, 4, "steel", "root")
    wk.coil(mb, Y(-1.06), (0, -1, 0), .1, .055, .09, 4, .006, "copper", "root", seed=31)

def battery_counterweight(mb):
    """3: противовес — столбик из батареек-таблеток в клетке из медной жилы."""
    for k in range(4):
        y = .82 + k * .042
        mb.tube([Y(y), Y(y + .003), Y(y + .036), Y(y + .04)], [.07, .075, .075, .07], 14, "steel", "root")
        mb.tube([Y(y + .036), Y(y + .039)], [.06, .06], 14, "tape", "root")
    for a in (0, 60, 120):
        ax = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        wk.ring(mb, Y(.9), ax, .085, .1, .005, "copper", "root", up=(0, 1, 0), seg=14)
    for s, sw in ((1, "cap_red"), (-1, "char")):                     # провода «+» и «−» к древку
        mb.tube([Y(.83, s * .07, 0), Y(.78, s * .06, .02), Y(.72, s * .035, .01)], [.007] * 3, 4, sw, "root")
    wk.coil(mb, Y(.72), (0, 1, 0), .036, .03, .08, 4, .006, "copper", "root", seed=41)

# ---------------------------------------------------------------- арбалет «Пульт»
def nail(mb, back, length, r, bone="root"):
    """Болт — гвоздик: стальной стержень с остриём и шляпкой, хвост из изоленты."""
    b, t = Vector(back), Vector(back) + Vector((0, -length, 0))
    mb.tube([b, b.lerp(t, .85), t], [r * .7, r * .7, 0.0], 6, "steel", bone)
    mb.tube([b + Vector((0, .006, 0)), b, b + Vector((0, -.006, 0))], [r * 1.4, r * 1.6, r * .7], 8, "steel", bone)
    for s in (-1, 1):
        wk.plate(mb, [(0, 0), (r * 2.2 * s, .015), (r * 2.4 * s, .07), (0, .055)], b + Vector((0, -.075, 0)),
                 (1, 0, 0), (0, 1, 0), .002, "doll_blue", bone)

def crossbow_base(mb):
    """Ложе — корпус пульта ДУ желобом вверх с резиновыми кнопками, плечи — полосы от корпуса компьютера
    с дырками под винты, тетива — лакированная медная жила, болт — гвоздик."""
    wk.shell(mb, .42, -.56, .065, 1.95, .016, "mouse_dark", "root", z=-.035, seed=7, inner_sw="char")
    for k, (x, y) in enumerate(((.05, .3), (-.05, .3), (.05, .22), (-.05, .22), (.0, .14))):
        mb.box(Y(y, x * .7, -.09), (0, 0, 1), (1, 0, 0), .022, .016, .013,
               sw="cap_red" if k == 4 else "mouse_grey", bone="root", bevel=.004)              # резиновые кнопки в желобе
    mb.box(Y(.36, 0, -.01), (0, .6, -.4), (1, 0, 0), .34, .032, .03, .04, .06, sw="mouse_dark",
           bone="root", bevel=.012)                                                          # крышка батарейного отсека
    mb.box(Y(.03, 0, -.03), (0, .4, -1), (1, 0, 0), .2, .026, .024, sw="mouse_grey", bone="root", bevel=.008)  # рукоять
    wk.coil(mb, Y(.06, 0, -.07), (0, .4, -1), .03, .024, .13, 7, .007, "doll_blue", "root", seed=13)
    mb.tube([Y(-.02, 0, -.04), Y(-.035, 0, -.09), Y(0, 0, -.115)], [.008] * 3, 4, "trash_metal", "root")
    for s in (1, -1):
        pts = [Y(-.5, s * .03, .01), Y(-.49, s * .18, .01), Y(-.45, s * .33, .01), Y(-.37, s * .46, .01)]
        wk.splinter(mb, pts, [.034, .03, .026, .02], "trash_metal", "root", flat=.25, jitter=0, twist=0, seed=14 + s)
        for p in pts[1:3]:
            wk.ring(mb, Vector(p) + Vector((0, 0, .009)), (0, 0, 1), .009, .009, .003, "steel", "root", seg=6)
        wk.ring(mb, old.XB_TIP(s), (0, 0, 1), .022, .022, .005, "copper", "root", seg=8)
    wk.coil(mb, Y(-.44, 0, .03), (0, -1, 0), .08, .06, .09, 6, .007, "doll_blue", "root", seed=15)
    mb.box(Y(.03, 0, -.01), (0, -1, 0), (1, 0, 0), .08, .034, .026, sw="trash_metal", bone="root", bevel=.008)
    for s, bone in ((1, "string_l"), (-1, "string_r")):
        tip = old.XB_TIP(s)
        mb.tube([tip, tip.lerp(old.XB_NUT, .5) + Vector((0, 0, .008)), old.XB_NUT], [.007] * 3, 4, "copper", bone)
    nail(mb, old.XB_BOLT, old.XB_BOLT_LEN, .016, "bolt")

def led_sight(mb):
    """1: прицел — красный светодиод на собственных ножках, светится в темноте подвала."""
    c = Y(SCOPE_Y, 0, .1)
    mb.tube([c, c + Vector((0, 0, .012)), c + Vector((0, 0, .016))], [.045, .045, .038], 10, "cap_red", "root")
    mb.tube([c + Vector((0, 0, .016)), c + Vector((0, 0, .06)), c + Vector((0, 0, .078)), c + Vector((0, 0, .088))],
            [.038, .038, .026, 0.0], 10, "emissive", "root")
    for s in (-1, 1):
        mb.tube([c + Vector((s * .014, 0, 0)), Y(SCOPE_Y, s * .022, .06), Y(SCOPE_Y, s * .03, .025)], [.005] * 3, 4,
                "steel", "root")
    mb.ellipsoid(Y(SCOPE_Y + .04, 0, .03), (.03, .03, .012), 8, 4, "steel", "root")    # таблетка-питание под ним

def motor_reel(mb):
    """2: барабан на моторчике от игрушки: стальной корпус, медный торец с щётками, шестерня крутит три гвоздика."""
    c = Y(.1, .1, .03)
    mb.tube([c + Vector((-.02, 0, 0)), c + Vector((-.015, 0, 0)), c + Vector((.06, 0, 0)), c + Vector((.065, 0, 0))],
            [.05, .062, .062, .05], 12, "steel", "root")
    mb.tube([c + Vector((.065, 0, 0)), c + Vector((.075, 0, 0))], [.045, .04], 12, "brass", "root")
    for s in (-1, 1):
        mb.box(c + Vector((.07, s * .028, .03)), (1, 0, 0), (0, 0, 1), .03, .01, .02, sw="copper", bone="root")
    mb.tube([c + Vector((.075, 0, 0)), c + Vector((.1, 0, 0))], [.008] * 2, 5, "steel", "root")
    wk.gear(mb, c + Vector((.1, 0, 0)), (1, 0, 0), .115, 16, .01, "brass", "root", up=(0, 0, 1), spokes=3)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        p = c + Vector((.11, 0, 0)) + Vector((0, math.cos(a), math.sin(a))) * .08
        nail(mb, p + Vector((0, .05, 0)), .42, .012)
    for sw, dz in (("cap_red", .01), ("char", -.01)):
        mb.tube([c + Vector((.072, -.03, dz)), Y(.02, .07, .0 + dz), Y(-.06, .06, -.02 + dz)], [.006] * 3, 4, sw, "root")

def pcb_limbs(mb):
    """3: вторые плечи — две полосы печатной платы с дорожками, тетива — вторая медная жила."""
    z = -.07
    for s, bone in ((1, "string2_l"), (-1, "string2_r")):
        pts = [Y(-.43, s * .03, z), Y(-.42, s * .17, z - .005), Y(-.38, s * .3, z - .005), Y(-.31, s * .42, z)]
        wk.splinter(mb, pts, [.032, .028, .024, .018], "pcb_green", "root", flat=.25, jitter=0, twist=0, seed=24 + s)
        for a, b in zip(pts, pts[1:]):
            mb.tube([Vector(a) + Vector((0, 0, .009)), Vector(b) + Vector((0, 0, .009))], [.0035] * 2, 4, "brass", "root")
        for p in pts[1:3]:
            mb.box(Vector(p) + Vector((0, 0, .012)), (0, 1, 0), (0, 0, 1), .024, .016, .006, sw="char", bone="root")
        tip, nut = old.XB_TIP2(s), old.XB_NUT2
        mb.tube([tip, tip.lerp(nut, .5), nut], [.0065] * 3, 4, "copper", bone)
    mb.box(Y(-.47, 0, z), (0, 1, 0), (1, 0, 0), .1, .03, .02, sw="trash_metal", bone="root", bevel=.008)
    wk.coil(mb, Y(-.46, 0, z), (0, 1, 0), .045, .03, .07, 5, .007, "doll_blue", "root", seed=25)
    mb.box(Y(-.04, 0, -.06), (0, 1, 0), (1, 0, 0), .06, .02, .014, sw="trash_metal", bone="root")

WEAPONS = {
    "Spear": [(0, "Base", spear_base), (1, "CircuitGuard", circuit_guard), (2, "CapacitorBlade", capacitor_blade),
              (3, "BatteryCounterweight", battery_counterweight)],
    "Crossbow": [(0, "Base", crossbow_base), (1, "LEDSight", led_sight), (2, "MotorReel", motor_reel),
                 (3, "PCBLimbs", pcb_limbs)],
}
MATERIAL = ("M_Palette_Toon", None)          # общая тун-палитра (плата pcb_green в ней есть)
ASSEMBLY = {
    "Spear": {
        2: dict(fly=(.55, -.7, .8), pre=(0, 0, .13), tape=(Y(-1.04, 0, .01), (0, -1, 0), .11, .06, .08, 4, (0, 0, 1))),
        3: dict(fly=(.45, .9, .6), pre=(0, .16, 0), tape=(Y(.68), (0, 1, 0), .044, .036, .06, 4, (0, 0, 1))),
    },
    "Crossbow": {
        2: dict(fly=(.95, .3, .5), pre=(.14, 0, 0), tape=(Y(.15, .025, .03), (0, -1, 0), .11, .08, .08, 4, (0, 0, 1))),
    },
}
