# Собирает библиотеку звуков игры из скачанных CC0-паков (только читает их как аудио через ffmpeg).
#   python -I build_sound_library.py <папка_паков> <папка_выхода>
# Выход: <out>/<Категория>/<Сущность>/S_<Имя>_NN.wav — mono (музыка stereo), 44.1 kHz, 16 bit, громкость выровнена.
import sys, os, subprocess, re, glob, json

SRC, OUT = sys.argv[1], sys.argv[2]
FF = ["ffmpeg", "-hide_banner", "-v", "error", "-y", "-threads", "2"]
IDLE = 0x40
made, problems = [], []

def P(*parts):
    hits = glob.glob(os.path.join(SRC, *parts), recursive=True)
    if not hits:
        problems.append("нет " + "/".join(parts))
        return None
    return sorted(hits)[0]

def render(src, dst, start=None, dur=None, semis=0.0, gain_db=0.0, fade=0.02, stereo=False, loudness=-18.0, loop=False, repeat=0):
    """Вырезать кусок, сдвинуть высоту на semis полутонов, выровнять громкость (loudnorm), короткие фейды."""
    if not src:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    pre = ["-stream_loop", str(repeat)] if repeat else []
    if start is not None:
        pre += ["-ss", f"{start:.3f}"]
    if dur is not None:
        pre += ["-t", f"{dur:.3f}"]
    af = []
    if semis:
        r = 2 ** (semis / 12)
        af += [f"asetrate=44100*{r:.5f}", "aresample=44100"]
    af += [f"loudnorm=I={loudness}:TP=-1.5:LRA=11"]
    if gain_db:
        af += [f"volume={gain_db}dB"]
    if not loop and fade:
        af += [f"afade=t=in:d={fade}", "areverse", f"afade=t=in:d={fade if fade < 0.01 else max(fade, 0.04)}", "areverse"]
    cmd = FF + pre + ["-i", src, "-af", ",".join(af), "-ar", "44100", "-ac", "2" if stereo else "1", "-sample_fmt", "s16", dst]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=IDLE)
    if r.returncode or not os.path.exists(dst):
        problems.append(f"{dst}: {r.stderr[-200:]}")
    else:
        made.append(os.path.relpath(dst, OUT))

def segments(src, noise=-35, d=0.08, min_len=0.08, max_len=2.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-threads", "2", "-i", src, "-af", f"silencedetect=noise={noise}dB:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True, creationflags=IDLE)
    starts = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    segs, t0 = [], 0.0
    for s in ends:
        if s - t0 >= min_len:
            segs.append((max(t0 - 0.02, 0), min(s - t0 + 0.06, max_len)))
        nxt = [e for e in starts if e > s]
        if not nxt:
            break
        t0 = nxt[0]
    return segs

K = lambda pack, name: P(f"x_{pack}", "**", name)              # Kenney
O = lambda pack, name: P(f"oga_{pack}", "**", name)            # OpenGameArt
def k_many(pack, stem, n):
    return sorted(glob.glob(os.path.join(SRC, f"x_{pack}", "**", f"{stem}*"), recursive=True))[:n]
def o_many(pack, stem, n):
    return sorted(glob.glob(os.path.join(SRC, f"oga_{pack}", "**", f"{stem}*"), recursive=True))[:n]
glob_r = lambda *a: None

# ---------------- нарезка монтажей
swish_src = O("swish-bamboo-stick-weapon-swhoshes", "swishes.mp3")
swishes = segments(swish_src, noise=-30, d=0.06, max_len=0.9) if swish_src else []
hurt_src = O("15-vocal-male-strainhurtpainjump-sounds", "sls.mp3")
hurts = segments(hurt_src, noise=-28, d=0.04, max_len=0.9) if hurt_src else []

def E(*p):
    return os.path.join(OUT, *p)

# ---------------- ВРАГИ
# Клещ: мелкие лапки, стрекот, укус, писк, смерть
for i, f in enumerate(k_many("impact-sounds", "footstep_grass", 4)):
    render(f, E("Enemies", "Tick", f"S_Tick_Step_{i+1:02d}.wav"), semis=7, gain_db=-1)
for i, f in enumerate(o_many("80-cc0-creture-sfx-2", "bug", 3)):
    render(f, E("Enemies", "Tick", f"S_Tick_Chitter_{i+1:02d}.wav"), semis=3, gain_db=-4)
for i, f in enumerate(o_many("80-cc0-creture-sfx-2", "attack", 2)):
    render(f, E("Enemies", "Tick", f"S_Tick_Bite_{i+1:02d}.wav"), semis=5)
for i, f in enumerate(o_many("80-cc0-creature-sfx", "hurt", 2)):
    render(f, E("Enemies", "Tick", f"S_Tick_Hurt_{i+1:02d}.wav"), semis=6)
render(O("80-cc0-creture-sfx-2", "die_01*") or O("80-cc0-creture-sfx-2", "die*"), E("Enemies", "Tick", "S_Tick_Death_01.wav"), semis=4)
render(K("impact-sounds", "impactSoft_heavy_000*"), E("Enemies", "Tick", "S_Tick_BodyFall_01.wav"), semis=4, gain_db=-4)

# Комар: жужжание (петля 2 с), пике, укус, писк, смерть
mos = O("birdcricketfrog-and-mosquito-sounds", "distressedMosquito.wav")
render(mos, E("Enemies", "Mosquito", "S_Mosquito_Buzz_01.wav"), dur=2.0, gain_db=-6, fade=0.15, repeat=6)
render(mos, E("Enemies", "Mosquito", "S_Mosquito_DiveBuzz_01.wav"), dur=0.9, semis=3, fade=0.05, repeat=3)
render(O("80-cc0-creature-sfx", "spit_01*") or O("80-cc0-creature-sfx", "spit*"), E("Enemies", "Mosquito", "S_Mosquito_Bite_01.wav"), semis=4)
render(O("insect-or-alien-scream", "insectoralien.flac"), E("Enemies", "Mosquito", "S_Mosquito_Hurt_01.wav"), dur=0.5, semis=5)
render(O("insect-or-alien-scream", "insectoralien.flac"), E("Enemies", "Mosquito", "S_Mosquito_Death_01.wav"), dur=1.2, semis=2)
render(K("impact-sounds", "impactSoft_medium_000*"), E("Enemies", "Mosquito", "S_Mosquito_BodyFall_01.wav"), semis=3, gain_db=-4)

# Лягушка-босс: кваканье (низкое), язык, урон, смерть
croaks = o_many("frog-croaks", "croak", 3) + o_many("ribbit-frog-sounds", "ribbit", 3)
for i, f in enumerate(croaks[:3]):
    render(f, E("Enemies", "FrogBoss", f"S_FrogBoss_Croak_{i+1:02d}.wav"), semis=-7)
render(O("80-cc0-creature-sfx", "spit_02*") or O("80-cc0-creature-sfx", "spit*"), E("Enemies", "FrogBoss", "S_FrogBoss_TongueLash_01.wav"), semis=-5)
render(O("80-cc0-creture-sfx-2", "slime_01*") or O("80-cc0-creture-sfx-2", "slime*"), E("Enemies", "FrogBoss", "S_FrogBoss_TongueSlurp_01.wav"), semis=-3)
render(O("80-cc0-creature-sfx", "grunt_01*") or O("80-cc0-creature-sfx", "grunt*"), E("Enemies", "FrogBoss", "S_FrogBoss_Hurt_01.wav"), semis=-6)
render(O("80-cc0-creture-sfx-2", "die_02*") or O("80-cc0-creture-sfx-2", "die*"), E("Enemies", "FrogBoss", "S_FrogBoss_Death_01.wav"), semis=-8)
render(K("impact-sounds", "impactSoft_heavy_001*"), E("Enemies", "FrogBoss", "S_FrogBoss_BodyFall_01.wav"), semis=-6)
render(K("impact-sounds", "impactSoft_heavy_002*"), E("Enemies", "FrogBoss", "S_FrogBoss_Land_01.wav"), semis=-9)

# Жаба (Канава): кваканье повыше, шаги-шлепки
for i, f in enumerate(o_many("ribbit-frog-sounds", "ribbit", 2)):
    render(f, E("Enemies", "Toad", f"S_Toad_Croak_{i+1:02d}.wav"), semis=-3)
for i, f in enumerate(o_many("80-cc0-creture-sfx-2", "slime", 3)[1:3]):
    render(f, E("Enemies", "Toad", f"S_Toad_Step_{i+1:02d}.wav"), semis=2, gain_db=-8)
render(O("80-cc0-creature-sfx", "spit_03*") or O("80-cc0-creature-sfx", "spit*"), E("Enemies", "Toad", "S_Toad_TongueLash_01.wav"), semis=-2)
render(O("80-cc0-creature-sfx", "hurt_03*") or O("80-cc0-creature-sfx", "hurt*"), E("Enemies", "Toad", "S_Toad_Hurt_01.wav"), semis=-3)
render(O("80-cc0-creture-sfx-2", "die_03*") or O("80-cc0-creture-sfx-2", "die*"), E("Enemies", "Toad", "S_Toad_Death_01.wav"), semis=-4)

# Змея: шипение, укус, ползание
render(O("alien-sounds-0", "alien_hiss*"), E("Enemies", "Snake", "S_Snake_Hiss_01.wav"))
render(O("80-cc0-creture-sfx-2", "attack_03*") or O("80-cc0-creture-sfx-2", "attack*"), E("Enemies", "Snake", "S_Snake_Bite_01.wav"), semis=2)
for i, f in enumerate(k_many("impact-sounds", "footstep_snow", 2)):
    render(f, E("Enemies", "Snake", f"S_Snake_Slither_{i+1:02d}.wav"), semis=-4, gain_db=-10)
render(O("80-cc0-creature-sfx", "hurt_04*") or O("80-cc0-creature-sfx", "hurt*"), E("Enemies", "Snake", "S_Snake_Hurt_01.wav"), semis=3)
render(O("80-cc0-creture-sfx-2", "die_04*") or O("80-cc0-creture-sfx-2", "die*"), E("Enemies", "Snake", "S_Snake_Death_01.wav"), semis=2)

# Ящерица: тяжёлые шаги, рык, укус
for i, f in enumerate(k_many("impact-sounds", "footstep_concrete", 3)):
    render(f, E("Enemies", "Lizard", f"S_Lizard_Step_{i+1:02d}.wav"), semis=-5, gain_db=-6)
render(O("80-cc0-creature-sfx", "roar_01*") or O("80-cc0-creature-sfx", "roar*"), E("Enemies", "Lizard", "S_Lizard_Roar_01.wav"), semis=2)
render(O("80-cc0-creture-sfx-2", "attack_04*") or O("80-cc0-creture-sfx-2", "attack*"), E("Enemies", "Lizard", "S_Lizard_Bite_01.wav"), semis=-3)
render(O("80-cc0-creature-sfx", "grunt_02*") or O("80-cc0-creature-sfx", "grunt*"), E("Enemies", "Lizard", "S_Lizard_Hurt_01.wav"))
render(O("80-cc0-creature-sfx", "monster_02*") or O("80-cc0-creature-sfx", "monster*"), E("Enemies", "Lizard", "S_Lizard_Death_01.wav"), semis=-2)

# Крыса-босс Канавы: голос — мышиный писк ниже по тону (крупный зверь), тяжёлые шаги с когтями, низкие взмахи
mouse = O("mouse-imitation", "mouse-2.wav")
render(mouse, E("Enemies", "RatBoss", "S_Rat_Squeak_01.wav"), semis=-5)
render(mouse, E("Enemies", "RatBoss", "S_Rat_Squeal_01.wav"), semis=-3, gain_db=2)
render(mouse, E("Enemies", "RatBoss", "S_Rat_Hurt_01.wav"), dur=.45, semis=-2, gain_db=1)
render(O("80-cc0-creature-sfx", "scream_02*"), E("Enemies", "RatBoss", "S_Rat_Death_01.wav"), semis=-3)
for i, f in enumerate(o_many("80-cc0-creture-sfx-2", "grunt_0", 9)[0:2]):
    render(f, E("Enemies", "RatBoss", f"S_Rat_Snarl_{i+1:02d}.wav"), semis=2)
render(O("80-cc0-creature-sfx", "nose*"), E("Enemies", "RatBoss", "S_Rat_Sniff_01.wav"), semis=3, gain_db=-4)
render(O("80-cc0-creature-sfx", "eat_01*"), E("Enemies", "RatBoss", "S_Rat_Bite_01.wav"), semis=-3, gain_db=2)
for i, f in enumerate(k_many("impact-sounds", "impactSoft_heavy", 4)):
    render(f, E("Enemies", "RatBoss", f"S_Rat_Step_{i+1:02d}.wav"), semis=-4, gain_db=-3)
for i, f in enumerate(k_many("impact-sounds", "footstep_concrete", 2)):
    render(f, E("Enemies", "RatBoss", f"S_Rat_Claw_{i+1:02d}.wav"), semis=2, gain_db=-8)
for i, (st, du) in enumerate(swishes[10:13]):
    render(swish_src, E("Enemies", "RatBoss", f"S_Rat_Whoosh_{i+1:02d}.wav"), start=st, dur=du, semis=-7, gain_db=1)
render(K("impact-sounds", "impactPunch_heavy_002*"), E("Enemies", "RatBoss", "S_Rat_Slam_01.wav"), semis=-6, gain_db=2)
render(K("impact-sounds", "impactWood_heavy_000*"), E("Enemies", "RatBoss", "S_Rat_TailCrack_01.wav"), semis=3, gain_db=1)
render(K("impact-sounds", "impactSoft_heavy_004*"), E("Enemies", "RatBoss", "S_Rat_BodyFall_01.wav"), semis=-8, gain_db=2)

# ---------------- ОРУЖИЕ (руки)
for i, (s, d) in enumerate(swishes[:6]):
    render(swish_src, E("Weapons", "Common", f"S_Swing_{i+1:02d}.wav"), start=s, dur=d, gain_db=-2)
for i, (s, d) in enumerate(swishes[:3]):
    render(swish_src, E("Weapons", "Fists", f"S_Fists_Whoosh_{i+1:02d}.wav"), start=s, dur=d, semis=5, gain_db=-5)
for i, f in enumerate(k_many("rpg-audio", "cloth", 3)):
    render(f, E("Weapons", "Common", f"S_Equip_Cloth_{i+1:02d}.wav"), gain_db=-6)
for i, f in enumerate(k_many("rpg-audio", "drawKnife", 2)):
    render(f, E("Weapons", "Spear", f"S_Spear_Draw_{i+1:02d}.wav"), semis=-3, gain_db=-3)
render(K("rpg-audio", "beltHandle1*"), E("Weapons", "Spear", "S_Spear_Holster_01.wav"), gain_db=-4)
render(K("sci-fi-sounds", "laserRetro_000*"), E("Weapons", "Crossbow", "S_Crossbow_Twang_01.wav"), semis=-12, dur=0.35, gain_db=-1)
render(K("impact-sounds", "impactPlank_medium_000*"), E("Weapons", "Crossbow", "S_Crossbow_Thunk_01.wav"), semis=3, gain_db=-3)
render(K("rpg-audio", "creak1*"), E("Weapons", "Crossbow", "S_Crossbow_Draw_01.wav"), semis=3, gain_db=-3)
render(K("rpg-audio", "metalLatch*"), E("Weapons", "Crossbow", "S_Crossbow_Latch_01.wav"), gain_db=-2)
render(K("rpg-audio", "metalClick*"), E("Weapons", "Crossbow", "S_Crossbow_BoltIn_01.wav"), gain_db=-2)
render(K("rpg-audio", "beltHandle2*"), E("Weapons", "Crossbow", "S_Crossbow_Equip_01.wav"), gain_db=-4)
# попадание (для BP: оружие по врагу)
for i, f in enumerate(k_many("impact-sounds", "impactPunch_medium", 3)):
    render(f, E("Weapons", "Common", f"S_Hit_Flesh_{i+1:02d}.wav"), gain_db=-2)
for i, f in enumerate(k_many("impact-sounds", "impactPunch_heavy", 2)):
    render(f, E("Weapons", "Common", f"S_Hit_Heavy_{i+1:02d}.wav"), gain_db=-2)

# ---------------- ИГРОК
for i, (s, d) in enumerate(hurts[:5]):
    render(hurt_src, E("Player", f"S_Player_Hurt_{i+1:02d}.wav"), start=s, dur=d)
for i, f in enumerate(k_many("impact-sounds", "footstep_grass", 5)):
    render(f, E("Player", f"S_Player_Step_Grass_{i+1:02d}.wav"), gain_db=-6)
render(hurt_src, E("Player", "S_Player_Death_01.wav"), start=hurts[-1][0] if hurts else 0, dur=hurts[-1][1] if hurts else 0.8, semis=-2)

# ---------------- NPC: таракан-мастер
for i, f in enumerate(o_many("80-cc0-creature-sfx", "cute", 4)):
    render(f, E("NPC", "RoachCrafter", f"S_Roach_Greet_{i+1:02d}.wav"), semis=2)
for i, f in enumerate(o_many("80-cc0-creature-sfx", "misc", 3)):
    render(f, E("NPC", "RoachCrafter", f"S_Roach_Idle_{i+1:02d}.wav"), semis=4, gain_db=-8)
for i, f in enumerate(k_many("interface-sounds", "scratch", 3)):
    render(f, E("NPC", "RoachCrafter", f"S_Roach_Work_Scratch_{i+1:02d}.wav"), gain_db=-6)
render(K("rpg-audio", "metalClick*"), E("NPC", "RoachCrafter", "S_Roach_Work_Click_01.wav"), semis=4, gain_db=-6)

# ---------------- NPC: торговец Канавы (зелёный жук) — голос ниже таракана, работа — страницы и письмо
for i, f in enumerate(o_many("80-cc0-creature-sfx", "cute", 10)[5:8]):
    render(f, E("NPC", "DitchShopkeeper", f"S_Shopkeeper_Greet_{i+1:02d}.wav"), semis=-4)
for i, f in enumerate(o_many("80-cc0-creature-sfx", "burble", 2)):
    render(f, E("NPC", "DitchShopkeeper", f"S_Shopkeeper_Idle_{i+1:02d}.wav"), semis=-2, gain_db=-6)
for i, f in enumerate(k_many("rpg-audio", "bookFlip", 3)):
    render(f, E("NPC", "DitchShopkeeper", f"S_Shopkeeper_Work_Page_{i+1:02d}.wav"), gain_db=-6)
for i, f in enumerate(k_many("interface-sounds", "scratch", 5)[3:5]):
    render(f, E("NPC", "DitchShopkeeper", f"S_Shopkeeper_Work_Write_{i+1:02d}.wav"), semis=3, gain_db=-8)

# ---------------- КРАФТ (сборка на верстаке, срывы, меню)
render(swish_src, E("Craft", "S_Craft_PartFly_01.wav"), start=swishes[3][0] if len(swishes) > 3 else 0, dur=swishes[3][1] if len(swishes) > 3 else 0.4, semis=4, gain_db=-4)
render(K("impact-sounds", "impactMetal_light_000*"), E("Craft", "S_Craft_PartPress_01.wav"))
for i, f in enumerate(k_many("interface-sounds", "scratch", 5)):
    render(f, E("Craft", f"S_Craft_Tape_{i+1:02d}.wav"), semis=-2, gain_db=-3)
render(K("interface-sounds", "pluck_001*"), E("Craft", "S_Craft_Pop_01.wav"))
render(K("music-jingles", "jingles_PIZZI00*"), E("Craft", "S_Craft_Success_01.wav"), gain_db=-3)
render(K("impact-sounds", "impactMetal_heavy_000*"), E("Craft", "S_Craft_Break_01.wav"))
render(K("impact-sounds", "impactGlass_medium_000*"), E("Craft", "S_Craft_Shatter_01.wav"), gain_db=-3)
for i, f in enumerate(k_many("impact-sounds", "impactMetal_medium", 3)):
    render(f, E("Craft", f"S_Craft_PartBounce_{i+1:02d}.wav"), gain_db=-6)
render(K("music-jingles", "jingles_PIZZI10*"), E("Craft", "S_Craft_Fail_01.wav"), gain_db=-3)
for i, f in enumerate(k_many("casino-audio", "dice-shake", 2)):
    render(f, E("Craft", f"S_Craft_Gamble_{i+1:02d}.wav"), gain_db=-4)
render(K("casino-audio", "chips-stack-1*"), E("Craft", "S_Craft_Pay_01.wav"), gain_db=-4)

# ---------------- ЛУТ
for i, f in enumerate(k_many("interface-sounds", "confirmation", 2)):
    render(f, E("Loot", f"S_Loot_Pickup_{i+1:02d}.wav"), gain_db=-4)
render(O("80-cc0-rpg-sfx", "item_gem_01*") or O("80-cc0-rpg-sfx", "item_gem*"), E("Loot", "S_Loot_Pickup_Rare_01.wav"), gain_db=-4)
render(K("interface-sounds", "drop_001*"), E("Loot", "S_Loot_Drop_01.wav"), gain_db=-6)

# ---------------- UI
for name, stem in (("Click", "click_001"), ("Select", "select_001"), ("Back", "back_001"), ("Open", "open_001"),
                   ("Close", "close_001"), ("Error", "error_001"), ("Toggle", "toggle_001")):
    render(K("interface-sounds", stem + "*"), E("UI", f"S_UI_{name}_01.wav"), gain_db=-6, fade=0.002)

# ---------------- МУЗЫКА (stereo, петли без фейдов)
render(O("insect-factory-wii-style-music", "insect_factory.wav"), E("Music", "S_Music_Menu.wav"), stereo=True, loudness=-20, loop=True)
render(O("awake-megawall-10", "awake10_megaWall*.mp3"), E("Music", "S_Music_Earth.wav"), stereo=True, loudness=-20, loop=True)
render(O("battle-theme-a", "battleThemeA*.mp3"), E("Music", "S_Music_Ditch.wav"), stereo=True, loudness=-20, loop=True)
render(O("dungeon-ambience", "dungeon002.ogg"), E("Music", "S_Ambience_Ditch.wav"), stereo=True, loudness=-26, loop=True)
render(O("boss-battle-2-symphonic-metal", "*metal_loop.wav"), E("Music", "S_Music_Boss_Loop.wav"), stereo=True, loudness=-19, loop=True)
render(O("boss-battle-2-symphonic-metal", "*metal_opening.wav"), E("Music", "S_Music_Boss_Intro.wav"), stereo=True, loudness=-19, loop=True)

json.dump({"made": made, "problems": problems, "swish_segments": swishes, "hurt_segments": hurts},
          open(os.path.join(OUT, "_build_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(made), "files,", len(problems), "problems")
for p in problems:
    print("  !", p)
