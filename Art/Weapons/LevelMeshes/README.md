# Копьё и арбалет: где что лежит

Всё по оружию собрано в его папку, как у Данилы с мобами: меши в корне, анимации в `Animations/`, монтажи в `Animations/Montage/`. Блюпринты `WB_*` и `Data/` лежат уровнем выше, в `Weapons/`.

```
Content/RiseAboveIt/Weapons/
  WB_WeaponBase, WB_Weapon_Spear, WB_Weapon_Crossbow, WB_Weapon_Fists, Data/
  Spear/
    SK_Spear_L0 … SK_Spear_L3      меши по уровням улучшения — ставить их
    SK_Spear                       все детали сразу (для сборки на верстаке), SK_Spear_PhysicsAsset
    Animations/                    A_FP_Spear_Equip / Idle / Swing / Thrust / Unequip — руки с копьём
    Animations/Montage/            A_FP_Spear_*_Montage
    Animations/Weapon/             A_Spear_Level0..3, A_Spear_UpgN_Assemble, A_Spear_UpgN_Crash1..3 — играются на меше копья
  Crossbow/                        то же; в Animations/Weapon/ ещё A_Crossbow_Fire_L0..3 и Reload_L0..3 (тетива и болт)
  Sewer/                           оружие второй локации (Канава), раскладка та же
    Spear/
      SK_Spear_Sewer_L0 … L3       меши по уровням — ставить их
      SK_Spear_Sewer               все детали сразу (для верстака), SK_Spear_Sewer_PhysicsAsset
      Animations/Weapon/           A_Spear_Sewer_Level0..3, UpgN_Assemble, UpgN_Crash1..3
    Crossbow/                      то же; в Animations/Weapon/ ещё Fire_L0..3 и Reload_L0..3
  Basement/                        оружие третьей локации (Подвал), раскладка та же: SK_<W>_Basement(_L0..L3),
                                   SK_<W>_Basement_PhysicsAsset, Animations/Weapon/A_<W>_Basement_*
    Fists/                         улучшения кулаков: SK_FP_Fists_Sewer_Upg1..3
    Materials/                     M_Palette_Sewer, T_Palette_Sewer — своя палитра второй локации
```

## Меши по уровням

`SK_Spear_L0` — голое копьё, `L1` добавляет шестерню, `L2` второй клинок, `L3` противовес. У арбалета по уровням добавляются прицел, барабан и двойные плечи со второй тетивой. Скотч на установленных деталях есть, рулончиков скотча нет.

- Скелет у всех мешей один, `Player/FP_Arms/SK_FP_Arms_Skeleton`, такой же, как у рук и полного `SK_Spear`. Поэтому все анимации рук (`A_FP_Spear_*`), выстрел и перезарядка работают на любом уровне.
- Улучшение в игре — это просто смена меша на компоненте оружия: `Set Skeletal Mesh Asset (SK_Spear_L2)`. Крепление к кости `weapon` рук не меняется.
- Арбалет: `A_Crossbow_Fire_LN` и `Reload_LN` брать того же уровня, что и меш.

## Оружие второй локации (Sewer)

Устроено так же, как на Земле. Отличаются только вид деталей и палитра, скелет у всех общий. Своих анимаций рук у него нет, и это нарочно: руки держат копьё и арбалет Канавы так же, поэтому `A_FP_Spear_*`, `A_FP_Crossbow_*` и их монтажи берутся из `Weapons/Spear/Animations` и `Weapons/Crossbow/Animations`. Отдельная копия разъехалась бы с основной при первой же правке. Если для Канавы понадобятся свои удары, их кладём в `Sewer/<оружие>/Animations/` и `Animations/Montage/`, как у Земли.

Улучшение второй локации — это смена меша: `SK_Spear_Sewer_L2` и так далее. Для арбалета берутся `A_Crossbow_Sewer_Fire_LN` и `Reload_LN` того же уровня.

## Полный меш SK_Spear и анимации Weapon/

`SK_Spear` содержит детали всех уровней сразу. Лишние детали прячет поза `A_Spear_LevelN`: кости ненужных деталей в ней сжаты в ноль. Без этой позы, в исходном виде, `SK_Spear` показывает уровень 0. Нужен он для сборки на верстаке: `A_Spear_UpgN_Assemble` и `Crash1..3` проигрываются на отдельном `SK_Spear`, поставленном на верстак (Animation Mode = Use Animation Asset). Проигрывать их на руках или на копье с Leader Pose = руки нельзя, там получатся неподвижные кулаки.

## Что поменялось 13.12

- Анимации и монтажи рук с копьём и арбалетом переехали из `Player/FP_Arms` в папки оружия. Анимации сборки и уровней переехали в `Animations/Weapon/`.
- Пересохранены с новыми путями `BP_FirstPersonCharacter`, `SK_FP_Arms_Skeleton_AnimBlueprint`, `WB_Weapon_Spear` и `WB_Weapon_Crossbow`. Логика в них не менялась, обновились только ссылки. Все четыре компилируются, недостающих ссылок нет (`ue57_reorg_check.json`).
- Удалены пять неиспользуемых `FirstPerson/Player/Animations/A_FP_Spear_*`. Это были копии на старом скелете `FirstPerson/Player/SK_FP_Arms_Skeleton`, на них никто не ссылался.
- Добавлены `SK_*_L0..L3` для копья, арбалета и их канализационных вариантов. FBX и скрипты лежат в этой папке, `Authoring/export_level_meshes.py` пересобирает их из `.blend` художника.

## Что поменялось 20.12

- У оружия второй локации, как у Земли, появилась своя физика: `Sewer/Spear/SK_Spear_Sewer_PhysicsAsset` и `Sewer/Crossbow/SK_Crossbow_Sewer_PhysicsAsset`. Это копии физики земного оружия, скелет у них общий. Они назначены на `SK_*_Sewer` и все `SK_*_Sewer_L0..L3`. Проверено в UE 5.8. Блюпринты и анимации не менялись.

## Что поменялось 21.12: крафт из лута своей локации

Лут разделён по локациям: Земля — мусор (шестерёнки, бритва, бусина, волос...), Канава — пружины и медь, Подвал — электроника. Детали улучшений на верстаке теперь собраны из лута своей локации, анимации сборки пересчитаны под новые детали (тайминги и звуки прежние).

- **Канава** (`Sewer/`): копьё — гарда-пружина в медном кольце (Spring + CopperPipe), второе остриё из медной трубки (CopperPipe), противовес-заглушка на пружине (Spring); арбалет — прицел из медной трубки (CopperPipe + GlassBead), барабан на заводной спирали (ClockSpring), вторые плечи-рессора (LeafSpring). `SK_*_Sewer`, `_L0..L3` и все 40 `A_*_Sewer_*` переимпортированы на месте, ссылки в `BP_DitchShopkeeper` и `WB_Weapon_*_Sewer` целы.
- **Подвал** (`Basement/`, новое): копьё «Обрыв» — древко из сетевого кабеля, клинок — сегмент канцелярского ножа; улучшения: гарда из платы (CircuitBoard), второй сегмент ножа с конденсатором (ElectroCap), противовес из батареек-таблеток (CoinBattery). Арбалет «Пульт» — ложе из пульта ДУ, плечи из полос корпуса ПК, тетива — медная жила, болт-гвоздик; улучшения: прицел-светодиод (LED), барабан на моторчике (DCMotor), вторые плечи из платы (CircuitBoard). Материал — общий `M_Palette_Toon`. 40 анимаций, звуки сборки скопированы с земных.
- Исходники: `Art/Weapons/Sewer/Authoring/sewer_parts.py`, `Art/Weapons/Basement/Authoring/basement_parts.py`; сборка `build_assembly.py -- --set Sewer|Basement`, уровни `Authoring/export_level_meshes.py`, импорт `ue_import_location_weapons.py`.
- Для Данилы: торговцу Подвала (его пока нет) — проигрывать `A_<W>_Basement_UpgN_Assemble/Crash1..3` на `SK_<W>_Basement`, как у таракана и торговца Канавы; в игре — `WB_Weapon_*_Basement` по образцу `_Sewer` с мешами `SK_*_Basement_L0..L3`. Руки общие с Землёй.
