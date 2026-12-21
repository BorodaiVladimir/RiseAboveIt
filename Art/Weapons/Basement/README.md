# Оружие Подвала (третья локация)

Те же копьё и арбалет (хваты, кость `weapon`, тетива и болт — как у Земли, анимации рук общие), вид и улучшения — из электроники, лута Подвала.

- Копьё «Обрыв»: древко — обрезок сетевого кабеля с распушённой медной жилой, клинок — сегмент лезвия канцелярского ножа, хват — синяя изолента. Улучшения: 1 гарда из печатной платы (лут CircuitBoard), 2 второй сегмент ножа с электролитическим конденсатором (ElectroCap), 3 противовес из батареек-таблеток в медной клетке (CoinBattery).
- Арбалет «Пульт»: ложе — корпус пульта ДУ с кнопками, плечи — полосы корпуса ПК, тетива — медная жила, болт — гвоздик. Улучшения: 1 прицел-светодиод (LED), 2 барабан на моторчике (DCMotor), 3 вторые плечи из платы (CircuitBoard).

## Где лежит

- UE: `Content/RiseAboveIt/Weapons/Basement/<W>/` — `SK_<W>_Basement` (все детали, для верстака), `SK_<W>_Basement_L0..L3` (уровни — ставить в руки), `SK_<W>_Basement_PhysicsAsset`, `Animations/Weapon/A_<W>_Basement_Level0..3`, `UpgN_Assemble`, `UpgN_Crash1..3`, у арбалета ещё `Fire_L0..3`, `Reload_L0..3`. Материал — общий `M_Palette_Toon` + `M_Outline`.
- Здесь: `FBX/` (меш + 40 анимаций), уровни — `../LevelMeshes/FBX/Basement`, `Blender/` (.blend с действиями), `Preview/sheet_*` (уровни, сборка, срыв), `Authoring/` (детали `basement_parts.py`, сборка `build_assembly.py -- --set Basement`, импорт `ue_import_location_weapons.py`).

## Подключение (Данила)

Как у Канавы: `WB_Weapon_Spear_Basement` / `WB_Weapon_Crossbow_Basement` — копии `_Sewer` с мешами `SK_*_Basement_L0..L3` и `A_Crossbow_Basement_Fire/Reload_LN`. Крафт у торговца: `SK_<W>_Basement` на верстаке, Animation Mode = Use Animation Asset, игра заранее решает исход и играет `Assemble` или `CrashN`. Звуковые метки уже стоят.
