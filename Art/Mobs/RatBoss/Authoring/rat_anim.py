# Анимации босса-крысы — динамичная версия (короткий замах, хлёсткий удар с перелётом, отдача, инерция хвоста/головы/ушей).
# Подключается из build_rat.py: exec(open('rat_anim.py').read()) после постройки скелета (нужны R, RI, LEGS, TP, TN, CO, VG, rk).
import math
from mathutils import Vector as V, Matrix as M

def ease(f, a, b):
    t = max(0., min(1., (f - a) / (b - a))); return t * t * (3 - 2 * t)
def snap(f, a, b):                       # резкий разгон — быстрый удар
    t = max(0., min(1., (f - a) / (b - a))); return 1 - (1 - t) ** 3
def back(f, a, b, k=1.7):                # с перелётом за цель и возвратом
    t = max(0., min(1., (f - a) / (b - a))); t -= 1; return 1 + t * t * ((k + 1) * t + k)
def pulse(f, a, b, c): return ease(f, a, b) * (1 - ease(f, b, c))
def settle(f, a, amp, per=6., decay=8.):   # затухающая дрожь после удара
    if f < a: return 0.
    x = f - a; return amp * math.exp(-x / decay) * math.sin(2 * math.pi * x / per)
def segment(n, a, b):
    q = (B[n].tail_local - B[n].head_local).normalized().rotation_difference((b - a).normalized())
    return M.Translation(a) @ q.to_matrix().to_4x4() @ R[n].to_quaternion().to_matrix().to_4x4()

RUN = 30; STRIDE = 2.4; DUTY = .38
PHASE = {'front_l': 0., 'front_r': .07, 'hind_l': .5, 'hind_r': .57}
SPEED = STRIDE / (RUN / 30 * DUTY)
def contact(key, f):
    p = (f / RUN + PHASE[key]) % 1
    if p <= DUTY: return V((0, -STRIDE / 2 + STRIDE * p / DUTY, 0))
    u = (p - DUTY) / (1 - DUTY)
    return V((0, STRIDE / 2 - STRIDE * u, .9 * math.sin(math.pi * u) ** 2))

def whip_yaw(f):                          # разворот всем телом: замах против, резкий разворот, возврат
    return -30 * snap(f, 0, 7) + 220 * snap(f, 7, 19) - 190 * ease(f, 30, 52)

def pose(kind, f):
    breath = .06 * math.sin(2 * math.pi * f / 120) if kind == 'Idle' else 0.
    crouch = surge = pitch = roll = jaw = rear = flex = 0.; head_p = head_y = head_r = 0.; ear = 0.; root_yaw = 0.; bob = 0.
    raise_paw = {}; tail_lift = 0.; front_follow = 0.
    if kind == 'Idle':
        sniff = math.sin(2 * math.pi * f / 6) * (pulse(f, 10, 14, 26) + pulse(f, 84, 88, 100))
        head_p = 5 * sniff + 3 * math.sin(2 * math.pi * f / 120)
        head_y = 22 * (snap(f, 30, 35) - snap(f, 60, 66)) - 16 * (snap(f, 66, 71) - snap(f, 96, 102))
        ear = 14 * pulse(f, 44, 46, 52) - 10 * pulse(f, 104, 106, 112)
    elif kind == 'Run':
        ph = 2 * math.pi * f / RUN
        bob = .38 * max(0., math.sin(ph * 2 - .6)); pitch = 9 * math.sin(ph); flex = -14 * math.sin(ph + .5)
        head_p = -8 * math.sin(ph); ear = -18; crouch = .1
    elif kind == 'Intro':
        crouch = .55 * ease(f, 0, 8) * (1 - snap(f, 8, 14)) + .45 * pulse(f, 54, 58, 66)
        rear = back(f, 8, 18, 1.3) * (1 - snap(f, 48, 56))
        jaw = 34 * pulse(f, 20, 24, 46); head_p = -24 * pulse(f, 18, 24, 48)
        head_y = 14 * math.sin(2 * math.pi * f / 4) * pulse(f, 22, 26, 44); ear = 20 * pulse(f, 16, 20, 50)
        flail = math.sin(2 * math.pi * f / 8) * pulse(f, 20, 24, 46)
        raise_paw['front_l'] = (.5 + .5 * flail, .3 * flail); raise_paw['front_r'] = (.5 - .5 * flail, -.3 * flail)
        head_p += settle(f, 58, 10, 5, 5)
    elif kind == 'Attack_Bite':
        wind = ease(f, 0, 9) * (1 - snap(f, 9, 13)); strike = back(f, 9, 14) * (1 - ease(f, 26, 42))
        crouch = .4 * wind + .12 * strike; surge = .7 * wind - 2.0 * strike; pitch = -9 * wind + 10 * strike
        jaw = 34 * ease(f, 2, 9) * (1 - snap(f, 12, 14)) + 6 * pulse(f, 30, 34, 40)
        head_p = 16 * wind - 14 * strike + settle(f, 14, 8, 5, 6)
        head_y = 20 * math.sin(2 * math.pi * (f - 14) / 5) * pulse(f, 14, 16, 27)
        front_follow = .75
    elif kind == 'Attack_Swipe':
        rear = .7 * back(f, 0, 9, 1.2) * (1 - snap(f, 13, 18)) + .12 * pulse(f, 14, 17, 30)
        cock = ease(f, 3, 11) * (1 - snap(f, 13, 17))
        slam = snap(f, 13, 17) * (1 - ease(f, 26, 44))
        raise_paw['front_r'] = (2.0 * cock, .5 * cock - 1.4 * slam)
        crouch = .35 * pulse(f, 16, 18, 26); pitch = 10 * slam
        jaw = 24 * pulse(f, 6, 14, 24); head_p = -16 * cock + 10 * slam + settle(f, 17, 8, 5, 6); ear = -16 * cock
        roll = -8 * slam
    elif kind == 'Attack_TailWhip':
        root_yaw = whip_yaw(f); tail_lift = 1.3 * pulse(f, 5, 14, 34)
        crouch = .3 * pulse(f, 0, 7, 14) + .2 * pulse(f, 18, 22, 30); roll = 10 * pulse(f, 8, 16, 26)
        head_y = -26 * pulse(f, 4, 16, 34); ear = -18 * pulse(f, 6, 14, 34); jaw = 18 * pulse(f, 14, 20, 28)
    elif kind == 'Hit':
        h = snap(f, 0, 2) * (1 - ease(f, 4, 16))
        surge = .8 * h; crouch = .35 * h; pitch = -12 * h + settle(f, 4, 4, 5, 5); jaw = 22 * h; ear = -24 * h
        head_p = -24 * h + settle(f, 3, 10, 5, 5); head_y = 10 * h
    elif kind == 'Death':
        h = snap(f, 0, 3) * (1 - ease(f, 6, 14))
        buckle = ease(f, 10, 24); fall = back(f, 20, 34, 1.1)
        surge = .7 * h; crouch = .5 * h + 1.15 * buckle; roll = 78 * fall + settle(f, 34, 5, 6, 8)
        jaw = 26 * ease(f, 2, 12); head_p = -20 * h - 18 * buckle; ear = -16 * buckle
    hip = R['pelvis'].translation
    d = M.Translation((0, surge, breath + bob - crouch)) @ rk.about(hip, rk.rot(pitch - 60 * rear, 0, roll))
    dc = d @ rk.about(R['chest'].translation, rk.rot(flex, 0, 0))            # изгиб спины (бег)
    out = {'root': R['root'], 'pelvis': d @ R['pelvis'], 'chest': dc @ R['chest'], 'neck': dc @ R['neck']}
    hd = dc @ rk.about(R['head'].translation, rk.rot(head_p + 44 * rear * (kind == 'Intro'), head_y, head_r))
    out['head'] = hd @ R['head']
    out['jaw'] = hd @ rk.about(R['jaw'].translation, rk.rot(jaw, 0, 0)) @ R['jaw']
    for s, sg in (('l', 1), ('r', -1)):
        out['eye_' + s] = hd @ R['eye_' + s]
        out['ear_' + s] = hd @ rk.about(R['ear_' + s].translation, rk.rot(ear, 0, sg * ear * .6)) @ R['ear_' + s]
    # хвост
    pts = [d @ TP[0]]
    for i in range(TN):
        a = TP[i + 1] - TP[i]; t = (i + .5) / TN
        if kind == 'Run': wave = 7 * math.sin(2 * math.pi * f / RUN - 4 * t) * math.sin(math.pi * t)
        elif kind == 'Idle': wave = 6 * math.sin(2 * math.pi * f / 60 - 3 * t) * math.sin(math.pi * t)
        elif kind == 'Attack_TailWhip':                     # хвост — вытянутая дуга, отстаёт от корпуса и «щёлкает» кончиком
            lag = .32 * (i + 1); wave = .5 * (whip_yaw(f) - whip_yaw(f - lag))
            wave -= 38 * t * t * pulse(f, 18, 21, 28)          # корпус встал — кончик пролетает дальше
        elif kind == 'Death': wave = 8 * ease(f, 20, 50) * math.sin(2 * math.pi * t) + 3 * math.sin(f * .9) * pulse(f, 40, 50, 66) * t
        elif kind in ('Hit', 'Attack_Bite', 'Attack_Swipe', 'Intro'): wave = 5 * math.sin(2 * math.pi * f / 10 - 3 * t) * math.sin(math.pi * t) * (1 if kind != 'Intro' else 2)
        else: wave = 0.
        t1 = (i + 1) / TN; z = TP[i + 1].z + (pts[0].z - TP[0].z) * (1 - t1) ** 2 + tail_lift * (.35 + .65 * t1)
        dz = z - pts[-1].z; xy = math.sqrt(max(0., a.length_squared - dz * dz))
        heading = math.atan2(a.x, a.y) - math.radians(wave)
        pts.append(pts[-1] + V((xy * math.sin(heading), xy * math.cos(heading), dz)))
        out[f'tail_{i+1:02d}'] = segment(f'tail_{i+1:02d}', pts[i], pts[i + 1])
    # лапы
    for key, (a, b, c, s, parent, pole0) in LEGS.items():
        hipw = (dc if key.startswith('front') else d) @ a; target = c.copy()
        if kind == 'Run': target += contact(key, f)
        if key.startswith('front') and front_follow: target += V((0, surge * front_follow, 0))
        if key.startswith('front') and rear > 0:
            chest_pt = dc @ V((s * 1.0, -1.9, 2.4)); target = target.lerp(chest_pt, min(1., rear * 1.15))
        if key in raise_paw:
            lift, fwd = raise_paw[key]; target += V((0, fwd, lift))
        if kind == 'Death': target = target.lerp(d @ (c + V((s * .4, 0, .3))), ease(f, 16, 40)) + V((0, 0, .15 * math.sin(f * 1.3) * pulse(f, 40, 48, 64)))
        u = target - hipw; L = u.length; l1 = (b - a).length; l2 = (c - b).length
        if L > l1 + l2 - .02: target = hipw + u.normalized() * (l1 + l2 - .02); u = target - hipw; L = u.length
        un = u.normalized(); pole = (pole0 - un * pole0.dot(un)).normalized()
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); hgt = math.sqrt(max(0., l1 * l1 - x * x)); knee = hipw + un * x + pole * hgt
        out[key + '_upper'] = segment(key + '_upper', hipw, knee); out[key + '_lower'] = segment(key + '_lower', knee, target)
        foot_rot = d.to_quaternion() if (key.startswith('front') and rear > .3) or kind == 'Death' else M().to_quaternion()
        out[key + '_foot'] = M.Translation(target) @ foot_rot.to_matrix().to_4x4() @ M.Translation(-c) @ R[key + '_foot']
    if root_yaw:                                   # разворот всем телом вокруг бёдер (визуально, без root motion)
        W = rk.about(V((0, hip.y, 0)), rk.rot(0, root_yaw, 0)); out = {n: W @ m for n, m in out.items()}
    deform = {n: m @ RI[n] for n, m in out.items()}
    bottom = min(sum(((deform[n] @ co) * w for n, w in vg), V()).z for co, vg in zip(CO, VG))
    if bottom < 0:
        lift = M.Translation((0, 0, -bottom + .002)); out = {n: (m if n == 'root' else lift @ m) for n, m in out.items()}
    return out, bottom

ANIMS = [('Idle', 120, True), ('Run', RUN, True), ('Intro', 75, False), ('Attack_Bite', 45, False), ('Attack_Swipe', 48, False),
         ('Attack_TailWhip', 54, False), ('Hit', 20, False), ('Death', 70, False)]
MARKERS = {'Attack_Bite': [('Bite', 14)], 'Attack_Swipe': [('Swipe', 17)], 'Attack_TailWhip': [('TailWhip', 12)], 'Intro': [('Squeal', 22)]}
