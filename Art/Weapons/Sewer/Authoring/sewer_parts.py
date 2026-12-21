"""Art geometry only. Coordinates and mechanical anchors match the first-location kit."""
import math
from mathutils import Vector
import weapon_kit as wk
import weapon_parts as old

Y=old.Y

def chip(mb,center,size=.02,bone='root',seed=0,sw='steel'):
    x,y,z=center
    wk.plate(mb,[(-size,-size*.5),(size*.7,-size*.7),(size,size*.3),(-size*.5,size*.6)],(x,y,z),(1,0,0),(0,1,0),.0012,sw,bone)

def blade(mb,origin,scale=1.,z=0.,bone='root'):
    # Bent, torn steel strip: irregular notch side and a visible freshly broken edge.
    outline=[(-.062,.07),(.065,.07),(.084,-.1),(.06,-.17),(.079,-.23),(.014,-.48),(-.044,-.32),(-.073,-.3),(-.038,-.24),(-.07,-.19),(-.039,-.14),(-.064,-.08)]
    o=Vector(origin)+Vector((0,0,z))
    wk.plate(mb,[(x*scale,y*scale) for x,y in outline],o,(1,0,0),(0,1,0),.01,'brass',bone)
    wk.plate(mb,[(.084*scale,-.1*scale),(.098*scale,-.11*scale),(.025*scale,-.49*scale),(.014*scale,-.48*scale),(.079*scale,-.23*scale)],o+Vector((0,0,.003)),(1,0,0),(0,1,0),.009,'steel',bone)
    for x,y,s in [(-.018,-.04,.019),(.006,-.19,.025),(-.015,-.29,.016)]:
        chip(mb,o+Vector((x*scale,y*scale,.011)),s*scale,bone,sw='trash_metal')

def spear_base(mb):
    # Split insulation from a thin wire; grip radii/locations remain unchanged.
    pts=[Y(.78),Y(.5,.005,.008),Y(.15,.01,.016),Y(-.25,.009,.018),Y(-.65,.003,.01),Y(-.9)]
    mb.tube(pts,[.034,.035,.034,.032,.03,.027],8,'plastic_yellow','root')
    mb.tube([Y(.76,.02,.014),Y(.1,.025,.021),Y(-.55,.023,.015)],[.004]*3,3,'frog_dark','root')
    blade(mb,Y(-.85),1.15)
    wk.coil(mb,Y(-.78),(0,-1,0),.04,.032,.13,5,.008,'copper','root',wobble=.08)
    mb.tube([Y(.55),Y(.2),Y(-.12)],[.033,.035,.032],8,'bandage','root')
    wk.coil(mb,Y(.55),(0,-1,0),.035,.03,.67,8,.006,'bandage','root',wobble=.06)
    for y in (.38,.18,-.03):
        mb.tube([Y(y,.028,.012),Y(y-.025,.045,.013),Y(y-.045,.052,.007)],[.006,.004,.001],3,'coat_dirty','root')
    wk.coil(mb,Y(.7),(0,1,0),.035,.028,.065,3,.005,'copper','root')

def spear_guard(mb):
    c=Y(-.73)
    wk.ring(mb,c,(0,1,0),.15,.12,.018,'brass','root',seg=10)
    wk.plate(mb,[(-.16,-.03),(-.09,-.07),(.16,-.035),(.14,.025),(-.12,.045)],c,(1,0,0),(0,0,1),.013,'trash_metal','root')
    for s in [-1,1]:
        mb.tube([c+Vector((s*.07,-.02,0)),c+Vector((s*.13,-.05,.035)),c+Vector((s*.15,-.075,.045))],[.014,.011,.006],5,'brass','root')
    wk.coil(mb,Y(-.66),(0,-1,0),.041,.032,.055,3,.006,'copper','root')

def spear_second(mb):
    blade(mb,Y(-1.12,.015),1.1,z=.025)
    wk.coil(mb,Y(-1.06),(0,-1,0),.097,.039,.09,4,.007,'copper','root')

def spear_weight(mb):
    c=Y(.88)
    mb.tube([c+Vector((0,-.07,0)),c+Vector((0,-.025,0)),c+Vector((0,.05,0))],[.045,.085,.08],6,'trash_metal','root')
    for dy in [-.015,.025]:
        wk.ring(mb,c+Vector((0,dy,0)),(0,1,0),.087,.077,.013,'hair','root',seg=10)
    wk.coil(mb,Y(.72),(0,1,0),.034,.027,.09,4,.006,'copper','root')

def bolt(mb,back,length,r,bone='root'):
    b=Vector(back);t=b+Vector((0,-length,0))
    mb.tube([b,b.lerp(t,.8),t],[r*.75,r*.65,.001],5,'steel',bone)
    wk.plate(mb,[(-r*1.6,0),(r*1.6,0),(0,-length*.17)],t+Vector((0,length*.12,0)),(1,0,0),(0,1,0),r*.3,'brass',bone)
    for s in [-1,1]:
        wk.plate(mb,[(0,0),(r*2*s,.015),(r*2.3*s,.075),(0,.06)],b+Vector((0,-.07,0)),(1,0,0),(0,1,0),.002,'bandage',bone)

def shoulder(mb,pts,widths):
    # Flat, laminated strips instead of wooden splinters.
    wk.splinter(mb,pts,widths,'brass','root',flat=.27,jitter=.06,twist=0)
    for a,b in zip(pts,pts[1:]):
        mb.tube([Vector(a)+Vector((0,0,.011)),Vector(b)+Vector((0,0,.011))],[.004,.004],4,'steel','root')

def crossbow_base(mb):
    wk.shell(mb,.42,-.56,.065,1.95,.016,'plastic_yellow','root',z=-.035,seed=6,inner_sw='coat_dirty')
    mb.box(Y(.36,0,-.01),(0,.6,-.4),(1,0,0),.34,.032,.03,.04,.06,sw='plastic_yellow',bone='root',bevel=.012)
    wk.splinter(mb,[Y(.03,0,-.03),Y(.07,0,-.13),Y(.11,0,-.22)],[.026,.024,.022],'hair','root',flat=.75,seed=12)
    wk.coil(mb,Y(.06,0,-.07),(0,.4,-1),.028,.022,.13,7,.007,'bandage','root')
    mb.tube([Y(-.02,0,-.04),Y(-.035,0,-.09),Y(0,0,-.115)],[.008]*3,4,'trash_metal','root')
    for s in [-1,1]:
        shoulder(mb,[Y(-.5,s*.03,.01),Y(-.49,s*.18,.01),Y(-.45,s*.33,.01),Y(-.37,s*.46,.01)],[.034,.028,.022,.015])
        wk.ring(mb,old.XB_TIP(s),(0,0,1),.025,.025,.005,'copper','root',seg=8)
    wk.coil(mb,Y(-.44,0,.03),(0,-1,0),.08,.06,.09,5,.007,'copper','root')
    mb.box(Y(.03,0,-.01),(0,-1,0),(1,0,0),.08,.034,.026,sw='trash_metal',bone='root',bevel=.008)
    for s,bone in [(1,'string_l'),(-1,'string_r')]:
        tip=old.XB_TIP(s)
        mb.tube([tip,tip.lerp(old.XB_NUT,.5)+Vector((0,0,.008)),old.XB_NUT],[.008]*3,4,'hair',bone)
    bolt(mb,old.XB_BOLT,old.XB_BOLT_LEN,.016,'bolt')
    for y in [-.29,.18]:
        wk.plate(mb,[(-.052,-.045),(.053,-.03),(.045,.035),(-.05,.04)],Y(y,0,-.008),(1,0,0),(0,1,0),.008,'brass','root')
        wk.coil(mb,Y(y+.035),(0,-1,0),.067,.042,.05,2,.006,'copper','root')
    for x,y in [(.047,-.18),(-.04,.28)]:
        chip(mb,Y(y,x,.02),.014,sw='coat_dirty')

def crossbow_scope(mb):
    c=Y(old.SCOPE_Y,0,.13)
    # An asymmetric shard of green bottle glass, held by bent wire.
    wk.plate(mb,[(-.025,-.03),(.02,-.035),(.034,.014),(.008,.04),(-.034,.019)],c,(1,0,0),(0,0,1),.009,'glass','root')
    wk.ring(mb,c,(0,1,0),.043,.047,.007,'copper','root',seg=8)
    for s in [-1,1]:
        mb.tube([Y(old.SCOPE_Y,s*.028,.025),Y(old.SCOPE_Y,s*.03,.1)],[.006]*2,4,'brass','root')

def crossbow_drum(mb):
    c=Y(.1,.1,.03)
    wk.ring(mb,c,(1,0,0),.112,.112,.022,'hair','root',seg=12)
    wk.ring(mb,c+Vector((.015,0,0)),(1,0,0),.092,.092,.011,'brass','root',seg=10)
    mb.tube([Y(.1,.055,.03),c+Vector((.027,0,0))],[.015]*2,6,'steel','root')
    for k in range(3):
        a=math.radians(90+120*k);d=Vector((0,math.cos(a),math.sin(a)))
        mb.tube([c,c+d*.085],[.012,.01],4,'brass','root')
        bolt(mb,c+Vector((.025,.05,0))+d*.08,.42,.013)

def crossbow_double(mb):
    for s,bone in [(1,'string2_l'),(-1,'string2_r')]:
        shoulder(mb,[Y(-.43,s*.03,-.07),Y(-.42,s*.17,-.075),Y(-.38,s*.3,-.075),Y(-.31,s*.42,-.07)],[.03,.025,.02,.014])
        tip=old.XB_TIP2(s)
        mb.tube([tip,tip.lerp(old.XB_NUT2,.5),old.XB_NUT2],[.0075]*3,4,'hair',bone)
    mb.box(Y(-.47,0,-.07),(0,1,0),(1,0,0),.1,.03,.02,sw='trash_metal',bone='root',bevel=.008)
    wk.coil(mb,Y(-.46,0,-.07),(0,1,0),.045,.03,.07,5,.007,'copper','root')
    mb.box(Y(-.04,0,-.06),(0,1,0),(1,0,0),.06,.02,.014,sw='trash_metal',bone='root')

# ---------------- улучшения второй локации: пружины и медь (2026-12-21) ----------------
# В палитре канавы 'brass' читается как красная медь, 'copper' — как зелёная патина.
# Лут под них: Spring, CopperPipe, ClockSpring, LeafSpring (Loot/build_loot.py).

def spring_guard(mb):
    """1: гарда — медное кольцо с пружинами-усами в стороны, за ним толстая пружина на древке (амортизирует парирование)."""
    c=Y(-.73)
    wk.ring(mb,c,(0,1,0),.13,.11,.022,'brass','root',seg=12,sides=5)
    wk.ring(mb,c,(0,1,0),.13,.11,.024,'copper','root',seg=4,sides=4)          # пятна патины
    for s in (-1,1):
        wk.coil(mb,c+Vector((s*.1,0,0)),(s,0,0),.03,.03,.13,6,.0075,'steel','root',sides=5,seed=40+s)
        mb.ellipsoid(c+Vector((s*.245,0,0)),(.028,.028,.028),6,4,'brass','root')
    wk.coil(mb,Y(-.705),(0,1,0),.05,.05,.045,3,.009,'steel','root',sides=5,seed=44)

def copper_pipe_tip(mb):
    """2: второе остриё — медная трубка, срезанная наискось, примотана поверх клинка проволокой."""
    a,b=Y(-.98,0,.045),Y(-1.42,0,.045)
    mb.tube([a,a.lerp(b,.5),b],[.032,.032,.032],8,'brass','root')
    mb.tube([b,Y(-1.5,0,.05),Y(-1.64,0,.062)],[.032,.022,0.],8,'brass','root')
    wk.ring(mb,a,(0,1,0),.032,.032,.006,'copper','root',seg=10)                  # тёмный торец трубки
    for y in (-1.12,-1.3):
        wk.ring(mb,Y(y,0,.045),(0,1,0),.034,.034,.007,'copper','root',seg=8)
    wk.coil(mb,Y(-1.04,0,.02),(0,-1,0),.09,.065,.09,4,.0065,'brass','root',seed=45)

def spring_counterweight(mb):
    """3: противовес — заглушка от медной трубы на амортизирующей пружине: удар хвостом отпружинивает."""
    wk.coil(mb,Y(.77),(0,1,0),.044,.044,.09,4,.009,'steel','root',sides=5,seed=46)
    mb.tube([Y(.86),Y(.87),Y(.97),Y(.99)],[.05,.064,.064,.05],10,'brass','root')
    mb.tube([Y(.99),Y(1.0),Y(1.01)],[.05,.04,0.],10,'copper','root')
    wk.ring(mb,Y(.9),(0,1,0),.066,.066,.008,'copper','root',seg=12)

def copper_tube_sight(mb):
    """1: прицел — обрезок медной трубки с линзой из бутылочного стекла, на двух проволочных стойках."""
    c=Y(old.SCOPE_Y,0,.13)
    mb.tube([c+Vector((0,.06,0)),c,c+Vector((0,-.06,0))],[.03,.03,.03],10,'brass','root')
    wk.plate(mb,[(-.026,-.026),(.026,-.026),(.026,.026),(-.026,.026)],c+Vector((0,-.062,0)),(1,0,0),(0,0,1),.004,'glass','root')
    for dy in (.045,-.045):
        wk.ring(mb,c+Vector((0,dy,0)),(0,1,0),.032,.032,.006,'copper','root',seg=10)
    for s in (-1,1):
        mb.tube([Y(old.SCOPE_Y,s*.028,.025),Y(old.SCOPE_Y,s*.024,.11)],[.006]*2,4,'brass','root')

def clock_spring_reel(mb):
    """2: барабан — заводная спираль из будильника в медном ободе, держит три запасных болта."""
    c=Y(.1,.1,.03)
    pts=[]
    for i in range(61):
        t=i/60;a=t*2*math.pi*3.5
        r=.02+.085*t
        pts.append(c+Vector((.012,r*math.cos(a),r*math.sin(a))))
    mb.tube(pts,[.006]*len(pts),4,'steel','root')
    wk.ring(mb,c,(1,0,0),.112,.112,.014,'brass','root',seg=14)
    wk.ring(mb,c,(1,0,0),.112,.112,.0155,'copper','root',seg=5)
    mb.tube([Y(.1,.055,.03),c+Vector((.03,0,0))],[.014]*2,6,'steel','root')
    for k in range(3):
        a=math.radians(90+120*k);d=Vector((0,math.cos(a),math.sin(a)))
        bolt(mb,c+Vector((.032,.05,0))+d*.08,.42,.013)

def leaf_spring_limbs(mb):
    """3: вторые плечи — рессора из трёх стальных листов, концы обжаты медью, тетива — медная жила."""
    z=-.07
    for s,bone in ((1,'string2_l'),(-1,'string2_r')):
        for k,(w,ln) in enumerate(((.03,1.),(.026,.75),(.022,.5))):
            pts=[Y(-.43,s*.03,z-k*.011),Y(-.42,s*(.03+.14*ln),z-.005-k*.011),Y(-.38-.05*(1-ln),s*(.03+.27*ln),z-.005-k*.011),
                 Y(-.31-.12*(1-ln),s*(.03+.39*ln),z-k*.011)]
            wk.splinter(mb,pts,[w,w*.95,w*.9,w*.8],'steel','root',flat=.28,jitter=0,twist=0,seed=50+k)
        tip=old.XB_TIP2(s)
        mb.ellipsoid(tip,(.022,.022,.022),6,4,'brass','root')
        mb.tube([tip,tip.lerp(old.XB_NUT2,.5),old.XB_NUT2],[.0075]*3,4,'brass',bone)
    mb.box(Y(-.47,0,z),(0,1,0),(1,0,0),.1,.03,.02,sw='brass',bone='root',bevel=.008)
    wk.coil(mb,Y(-.46,0,z),(0,1,0),.045,.03,.07,5,.007,'copper','root')
    mb.box(Y(-.04,0,-.06),(0,1,0),(1,0,0),.06,.02,.014,sw='trash_metal',bone='root')

WEAPONS={
    'Spear':[(0,'Base',spear_base),(1,'SpringGuard',spring_guard),(2,'CopperPipeTip',copper_pipe_tip),(3,'SpringCounterweight',spring_counterweight)],
    'Crossbow':[(0,'Base',crossbow_base),(1,'CopperTubeSight',copper_tube_sight),(2,'ClockSpringReel',clock_spring_reel),(3,'LeafSpringLimbs',leaf_spring_limbs)]
}
# прежние улучшения канавы (шайба, обломок, резина) — WEAPONS_V1, исходники в Weapons/backup_2026-12-21
WEAPONS_V1={
    'Spear':[(0,'Base',spear_base),(1,'SplitWasherGuard',spear_guard),(2,'TornSteelBlade',spear_second),(3,'RubberCounterweight',spear_weight)],
    'Crossbow':[(0,'Base',crossbow_base),(1,'GlassShardSight',crossbow_scope),(2,'RubberReel',crossbow_drum),(3,'LaminatedLimbs',crossbow_double)]
}
MATERIAL=('M_Palette_Sewer','Textures/T_Palette_Sewer.png')
ASSEMBLY={   # где намотка отличается от Земли (остальное — weapon_parts.ASSEMBLY)
    'Spear':{
        1:dict(fly=(.35,-1.1,.75),pre=(0,-.14,0),tape=(Y(-.6),(0,-1,0),.044,.036,.05,3.5,(0,0,1))),
        2:dict(fly=(.55,-.7,.8),pre=(0,0,.13),tape=(Y(-1.08,0,.03),(0,-1,0),.1,.072,.08,4,(0,0,1))),
    },
}
