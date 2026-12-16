# Тестовая комната мобов и боссов

Комната, где можно вызвать любого моба или босса и посмотреть его анимации и атаки в игре.

Что в ней есть:

- Плоский пол между двумя стенами, на фоне выбранной зоны.
- Настоящий рыцарь с вашим управлением. Он бессмертный: удары по нему проходят, вздрагивает он как обычно, но здоровье сразу восстанавливается.
- Каждый удар рыцаря, включая навыки и ульту, наносит ровно 1 урона.
- У вызванного моба 20 HP, то есть он умирает с 20 ударов. Число можно поменять.
- Убийства не дают опыта, золота и лута, поэтому сейв не меняется.

Код: `Assets/Scripts/Dev/MobTestRoom.cs`, сцена `Assets/Scenes/MobTest.unity`.

## Запуск

В Unity: меню **Uncrowned → Test Room (mobs and bosses)**. Unity предложит сохранить открытую сцену, откроет комнату и сама нажмёт Play. Повторный выбор этого пункта выключает Play.

Можно и вручную: открыть `Assets/Scenes/MobTest.unity` и нажать Play.

## Панель (слева сверху, F1 прячет и показывает)

- **Мобы / Боссы**: вкладки со списком. Клик по имени вызывает его в шести шагах перед рыцарем. Летуны появляются в воздухе.
- **HP нового**: здоровье следующих вызванных (по умолчанию 20).
- **Новые стоят на месте (idle)**: вызванный не замечает рыцаря и стоит, так удобно смотреть idle. Первый удар по нему будит его.
- **Удар 1**: бьёт всех мобов на 1. Показывает анимацию получения удара, не подходя к ним.
- **Убить**: убивает всех. Показывает смерть.
- **Убрать**: удаляет всех без смерти.
- **Скорость игры**: 1, 0.5, 0.25, 0.1. На 0.25 и 0.1 видно каждый кадр анимации.
- **Фон зоны**: 1-1 … 3-3, чтобы проверить, как моб смотрится на фоне своего биома.

Клик по панели может заодно махнуть мечом. Это не мешает.

## Одной командой (Unity CLI, пока идёт Play)

```
unity command script eval --code "Uncrowned.Dev.MobTestRoom.Spawn(\"hollow_crawler\"); return 1;"
unity command script eval --code "Uncrowned.Dev.MobTestRoom.Spawn(\"the_jailer\", 200); return 1;"
unity command script eval --code "Uncrowned.Dev.MobTestRoom.HitAll(1); return 1;"
unity command script eval --code "Uncrowned.Dev.MobTestRoom.KillAll(); return 1;"
unity command script eval --code "Uncrowned.Dev.MobTestRoom.Clear(); return 1;"
```

`Spawn(имя, hp)`: второй аргумент необязателен, без него берётся HP из панели.

## Имена

Мобы: hollow_crawler, gloomling, chainbound_ghoul, despair_wisp, weeping_sentinel, shrieker, echo_bat, turnkey,
eye_courtier, lidless_eye, cinder_wolf, ash_wraith, scorched_deserter, hollow_legionnaire, trench_rat, carrion_crow,
royal_halberdier, gilded_hound, watcher_sigil, eye_zealot. Тяжёлые: abyssal_hulk, rampart_brute, ember_treant,
bastion_knight.

Боссы: grave_gnawer, mother_of_murmurs, echo_wyrm, the_jailer, eyeless_sovereign, ashen_stag, iron_marshal,
ser_halvard, high_seer, king_aurelian.

## Что смотреть

- idle: включите «стоят на месте», вызовите моба, поставьте скорость 0.25.
- walk: выключите галочку и отойдите, моб пойдёт за рыцарем.
- атаки: подпустите моба вплотную. Замах держится, пока идёт телеграф, потом удар. У боссов сами по очереди идут и особые атаки.
- удар: кнопка «Удар 1» или меч.
- смерть: «Убить».

Новые кадры мобов из `Tools/ArtGen/mob_art.py` подхватываются сами: перед Play Unity должен их импортировать. Если в Play видны старые кадры, выйдите из Play, переключитесь в окно Unity и дождитесь импорта.
