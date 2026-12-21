# Лут «Канавы», новые детали и клык змеи для арбалета

Раскладка повторяет лут первой локации: меши лежат в `Content/RiseAboveIt/Loot`, иконки в `Content/UI/Images/Icons/Loot`, силуэты в `.../Loot/Silhouettes`. Стиль тот же: тун-палитра `M_Palette_Toon`, чёрный контур `M_Outline`, размер деталей как на оружии в игре.

## Новый лут (9 предметов)

| Предмет | С кого / зачем | Меш | Иконка |
|---|---|---|---|
| Клык змеи | змея; снаряд арбалета | `SM_Loot_SnakeFang` | `T_UI_Loot_SnakeFang` |
| Сброшенная шкура | змея | `SM_Loot_SnakeSkin` | `T_UI_Loot_SnakeSkin` |
| Костяная бляшка | ящерица | `SM_Loot_LizardPlate` | `T_UI_Loot_LizardPlate` |
| Ядовитая железа | жаба | `SM_Loot_ToadGland` | `T_UI_Loot_ToadGland` |
| Перепонка с лапы | лягушка | `SM_Loot_FrogWeb` | `T_UI_Loot_FrogWeb` |
| Пружина из ручки | мусор, механика | `SM_Loot_Spring` | `T_UI_Loot_Spring` |
| Обломок платы | мусор, электроника | `SM_Loot_CircuitBoard` | `T_UI_Loot_CircuitBoard` |
| Батарейка-таблетка | мусор, электроника | `SM_Loot_CoinBattery` | `T_UI_Loot_CoinBattery` |
| Светодиод | мусор, электроника | `SM_Loot_LED` | `T_UI_Loot_LED` |

Иконки сделаны в 512 (импортирована в UE), 256 и 128 px. К каждой есть силуэт `T_UI_Loot_<X>_Mask`. PNG лежат в `Art/UI/LootAndDialogue/PNG/Loot`.

Для платы в общую палитру добавлен цвет `pcb_green` в запасной слот 61. `Content/RiseAboveIt/Textures/T_Palette_Toon` переимпортирована; остальные пиксели не изменились, существующие ассеты выглядят как прежде.

## Клык змеи как снаряд арбалета

- `Content/RiseAboveIt/Weapons/Projectiles/SM_Proj_SnakeFang`: клык в полёте, как `SM_Proj_Bolt`. Смотрит в +X, начало координат в центре.
- `Content/RiseAboveIt/Weapons/Projectiles/SM_Crossbow_SnakeFang`: клык, заряженный в желоб. Крепить к кости `xb_bolt` меша арбалета с параметрами Location = Snap to Target, Rotation = Snap to Target, Scale = Keep World (у костей масштаб 100). Обычный болт на это время спрятать: `HideBoneByName(xb_bolt)` или скрыть болт в меше. Клык едет с костью `xb_bolt`, поэтому оружейные `A_Crossbow_Reload_L*` и Sewer подходят без изменений.
- Руки: `Weapons/Crossbow/Animations/A_FP_Crossbow_Reload_Fang` (52 кадра, метка BoltIn 44) и `A_FP_Crossbow_Fire_Fang` (16 кадров, Release 1). Длины совпадают с обычными, звуковые метки скопированы с них. Монтажи для них нужно создать так же, как для обычных Reload и Fire.

## Что подключить в игре (Данила)

BP и таблицы не менялись. Нужно:
- завести `BP_Loot_*` и строки в таблицах для новых предметов;
- выпадение назначить: клык и шкуру — змее, бляшку — ящерице, железу — жабе, перепонку — лягушке;
- пружину, плату, батарейку и светодиод добавить в общий мусор или в рецепты улучшений;
- клык как тип патрона: при заряде клыком играть Reload_Fang и Fire_Fang, а выпускать `SM_Proj_SnakeFang`.

## Исходники

- `Authoring/Loot/build_loot.py` собирает весь лут. Можно собрать часть: `-- SnakeFang LED`.
- `Authoring/Weapons/build_projectiles.py` собирает снаряды и клык в желобе. Общая форма клыка — `weapon_parts.fang`.
- `Authoring/Loot/ue_import_ditch_loot.py` импортирует всё перечисленное в UE 5.8. Статика идёт с масштабом 1: Interchange сам переводит метры в сантиметры.
- `Preview/Loot_Ditch_Tech_sheet.png` — лист новых предметов.

## 21.12: лут по локациям

| Локация | Лут | Идёт в улучшения |
|---|---|---|
| Земля | мусор: Tape, Gear, RazorShard, BearingBall, GlassBead, Hair, CopperWire, Capacitor, Bandage; с мобов TickChitin, MosquitoNeedle | оружие Земли |
| Канава | пружины и медь: Spring, **CopperPipe**, **LeafSpring**, **ClockSpring**; с мобов SnakeFang, SnakeSkin, LizardPlate, ToadGland, FrogWeb | оружие Канавы (`Art/Weapons/Sewer`) |
| Подвал | электроника: CircuitBoard, CoinBattery, LED, **ElectroCap**, **DCMotor** | оружие Подвала (`Art/Weapons/Basement`) |

Новые (жирные): `Content/RiseAboveIt/Loot/SM_Loot_*`, иконки `Content/UI/Images/Icons/Loot/T_UI_Loot_*`, силуэты `.../Silhouettes/T_UI_Loot_*_Mask`. FBX — `FBX/`, превью — `Preview/Loot_Location_Tiers_new.png`. Список по локациям — `TIERS` в `Authoring/Loot/build_loot.py`.
