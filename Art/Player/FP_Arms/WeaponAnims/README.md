# Руки от первого лица: оружейные анимации и перемещение (toon-руки)

Все клипы сделаны на SK_FP_Arms_Toon, скелет прежний: /Game/RiseAboveIt/Player/FP_Arms/SK_FP_Arms_Skeleton. Частота 30 fps.

## Что изменилось

- **Копьё.** Новый хват: задняя рука у бедра, передняя на древке. Thrust уходит по оси древка к центру экрана, остриё проходит через прицел. Swing идёт дугой с поворотом корпуса, лезвие ведёт удар ребром, на кадре попадания остриё пересекает центр.
- **Запястья.** Во всех клипах суставы в пределах нормы: сгиб 45°, разгиб 40°, радиальное отведение 15°, ульнарное 25°, скрут 25°, скрут предплечья у локтя не больше 80°. Локти не задираются. Решение запекается прямо в кости (fix_wrists.py), IK-констрейнты в FBX не нужны.
- **Края рукавов** во время выпадов не попадают в кадр при FOV 90.
- **Кулаки, арбалет:** перепечены с тем же таймингом.
- **Новые клипы перемещения** (18 шт., пока ни к чему не подключены): Walk, Run, Jump, Fall, Land, Hit для Fists, Spear и Crossbow.

## Почему в игре руки проходят сквозь оружие (BP, для Данилы)

Анимации тут ни при чём. В Blender кость `weapon` и оружие совпадают один в один, а в игре оружие повёрнуто относительно кистей.

Причина в узле `AttachToComponent` в `WB_WeaponBase`. Он крепит актор оружия к сокету `weapon` с параметрами Location = Snap to Target, Rotation = **Keep World**. Оружие запоминает свой мировой поворот на момент экипировки и дальше носит его как постоянный перекос. На первом кадре Equip кость `weapon` у копья повёрнута примерно на 84° по X и на −90° по Z. Yaw −90° у компонента `WeaponMesh` в `WB_Weapon_Spear` и `WB_Weapon_Crossbow` маскирует только часть этого перекоса, поэтому в ударах оружие уходит в сторону от кистей.

Исправление:
1. В `WB_WeaponBase`, в узле `AttachToComponent`, поставить Rotation Rule = **Snap to Target**. Scale Rule оставить **Keep World**: у кости `root` масштаб 100, при Snap оружие вырастет в 100 раз.
2. В `WB_Weapon_Spear` и `WB_Weapon_Crossbow` у `WeaponMesh` поставить Relative Rotation = **(0, 0, 0)**. Sewer-версии наследуют это сами.

## Клык змеи

`A_FP_Crossbow_Reload_Fang` и `A_FP_Crossbow_Fire_Fang` лежат в `Weapons/Crossbow/Animations`.
- **Перезарядка:** тайминг и траектория кости `xb_bolt` как у обычной Reload. Отличия — хват за толстый корень клыка, кулак плотнее, в конце клык дожимается в желоб.
- **Выстрел:** отдача на 30% тяжелее и дольше.
- **Звуки** скопированы с обычных клипов.

Подробнее про клык — `Art/Items/Loot/README.md`.

## Длины и метки (не менялись)

| Клип | Кадров | Метка |
|---|---|---|
| Spear_Thrust | 20 | Hit 7 |
| Spear_Swing | 24 | Hit 9 |
| Crossbow_Fire | 16 | Release 1 |
| Crossbow_Reload | 52 | BoltIn |
| Fists_Jab_L | 18 | Impact 5 |
| Fists_Cross_R | 22 | Impact 8 |

Длины в UE совпадают с прежними, поэтому монтажи и звуковые метки остались на своих местах.

## Что сделано в Content

Реимпорт на месте, ссылки монтажей и звуковые метки (дорожка Sound) сохранены:

- `RiseAboveIt/Player/FP_Arms/A_FP_Fists_*`
- копии `FirstPerson/Player/Animations/A_FP_Fists_*`, на них смотрят монтажи BP_FirstPersonCharacter
- `RiseAboveIt/Weapons/Spear/Animations/A_FP_Spear_*`
- `RiseAboveIt/Weapons/Crossbow/Animations/A_FP_Crossbow_*`

Новые клипы лежат рядом, в тех же папках: `A_FP_<Fists|Spear|Crossbow>_<Walk|Run|Jump|Fall|Land|Hit>`. Превью-меш у всех — SK_FP_Arms_Toon.

**Даниле.** Логику и BP не трогали. Клипы перемещения готовы для AnimBP: Walk и Run зациклены (1.0 и 0.667 с), Jump → Fall (цикл) → Land, Hit — реакция на урон для слота монтажа.

Монтаж `RiseAboveIt/Player/FP_Arms/Montage/A_FP_Fists_Equip_Montage` уже раньше имел сегмент 0.267 с при клипе 0.467 с, UE об этом предупреждает. Игра использует копию из FirstPerson, там длины сходятся, поэтому монтаж не правили.

## Пересборка

- Исходник — Blender/FP_Arms_Toon.blend.
- Структуру Authoring сохранять: скрипты ищут `../Shared` и `../Weapons`.
- Вызов: `blender -b FP_Arms_Toon.blend --python <скрипт> -- <клипы>`.
- `anim_weapons.py` собирает все оружейные клипы. `anim_attacks.py` перезаписывает Thrust, Swing и Fire финальными версиями: `-- spear_thrust spear_swing crossbow_fire`. `settle_fists.py` собирает кулаки, `anim_move.py` — перемещение.
- Проверки: `check_wrists.py` (запястья), `check_stumps.py` (края рукавов в кадре), `analyze_attacks.py -- <action> [out.png]` (траектория острия на экране, угол к оси древка).
- Импорт в UE: `ue_import_fp_anims.py`. Можно запускать в редакторе или через `-ExecutePythonScript`; FBX берутся из папки скрипта или из env `FP_ARMS_SRC`. Скрипт реимпортирует на месте и печатает сверку длин монтажей.
- Ручной импорт: существующий скелет, Import Uniform Scale 100, Convert Scene вкл., Convert Scene Unit выкл.

## Превью

- Preview/FP_Spear_Attacks.mp4 — финальные удары копьём.
- Preview/FP_Spear_TipPaths.png — путь острия по экрану.
- Preview/FP_Arms_Review.mp4 — все оружейные клипы.
- Preview/FP_Arms_Attacks_Move.mp4 — перемещение.

## Проверено

- Позиции костей в UE после импорта совпадают с Blender, масштаб верный.
- Все 38 ассетов на SK_FP_Arms_Skeleton.
- Длины сегментов монтажей равны длинам клипов, кроме старого Fists_Equip_Montage (см. выше).
