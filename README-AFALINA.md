# ezp2010: gear-репозиторий для AltLinux (p11)

Пакет `ezp2010`: программа `ezp` для программатора EZP2010 (SPI Flash, EEPROM 24/25/93): `ezp info`, `ezp detect`, `ezp read --type=W25Q64 bios.bin`, `ezp write --type=W25Q64 bios.bin`, `ezp erase`, список микросхем `ezp list`. Программа производителя есть только под Windows. Правило udev даёт доступ к программатору (USB 10c4:f5a0) группе `uucp` и пользователю за экраном.

Upstream: https://github.com/hsorbo/ezp2010, лицензия GPL-2.0. Зеркало на GitHub: `antioff/ezp2010` (публичный).

## Описание программы

### Что это и для чего

`ezp` управляет USB-программатором EZP2010 из Linux. Он читает и пишет
микросхемы памяти: SPI Flash серии 25 (BIOS материнских плат, прошивки
роутеров), EEPROM 24 (I2C) и 93 (Microwire).

### Установка

От root:

```bash
apt-get update && apt-get install ezp2010
```

После установки программатор переподключите. Правило udev даёт доступ
пользователю за экраном и группе `uucp`. Для работы по SSH:
`usermod -aG uucp ПОЛЬЗОВАТЕЛЬ`.

### Настройка

Файла настроек нет. Тип микросхемы указывают ключом `-t` (`--type`), имя
берут из `ezp list`.

| Команда | Что делает |
|---|---|
| `ezp info` | сведения о программаторе |
| `ezp detect` | определить микросхему |
| `ezp list` | поддерживаемые микросхемы |
| `ezp read -t ТИП ФАЙЛ` | прочитать в файл |
| `ezp write -t ТИП ФАЙЛ` | записать из файла |
| `ezp erase` | стереть |

### Как пользоваться

1. Выключить плату и снять с неё питание. Микросхему вставить в панель
   программатора или подключить прищепкой, соблюдая первый вывод.
2. `ezp info`, затем `ezp detect`.
3. Прочитать дважды и сравнить файлы: одинаковые, значит контакт хороший.
4. Сохранить копию старого содержимого.
5. Стереть, записать, прочитать снова и сравнить.

Напряжение питания микросхемы проверяйте по её документации: микросхемы на
1,8 В без переходника подключать нельзя.

### Примеры

Копия BIOS с проверкой:

```bash
ezp read -t W25Q64 bios1.bin
ezp read -t W25Q64 bios2.bin
cmp bios1.bin bios2.bin && echo одинаковые
```

Запись и проверка:

```bash
ezp erase
ezp write -t W25Q64 new.bin
ezp read -t W25Q64 check.bin
cmp new.bin check.bin && echo записано верно
```

### Быстрые команды

| Задача | Команда |
|---|---|
| виден ли программатор | `lsusb -d 10c4:f5a0` |
| сведения | `ezp info` |
| какая микросхема | `ezp detect` |
| найти тип в списке | `ezp list \| grep -i w25q` |
| справка по команде | `ezp read --help` |

`ezp list | head` завершается сообщением «Broken pipe»: это безвредно,
пользуйтесь `grep` или `less`.

### Что проверено

Команды и ключи сверены со справкой программы, правило udev с пакетом.
При сборке `ezp` прогоняется на имитации программатора: повторные запуски
`info`, запись, чтение, обрыв чтения, молчащий программатор. На
программаторе EZP2010 V2.1 проверен `ezp info`: повторные запуски alt2
проходят, alt1 на нём же даёт «Operation timed out». Чтение, запись,
стирание и сброс молчащего программатора сборкой alt2 на железе не
проверялись.

### Коды возврата и ошибки

При ошибке `ezp` пишет сообщение в stderr и завершается с кодом 1.
`ezp read` создаёт или заменяет файл только после полного чтения. `ezp write`
отказывается писать файл, размер которого не равен размеру микросхемы.
Если программатор не отвечает, `ezp` один раз сбрасывает его по USB; если
не помогло, переподключите его.

## Как устроен репозиторий

Это клон git upstream (remote `upstream`). Ветка `afalina` начинается с
тега upstream и добавляет только наши файлы:

| Путь | Что это |
|---|---|
| `.gear/rules` | правило `tar: v@version@:.`: архив дерева upstream по тегу |
| `.gear/ezp2010.spec` | spec, подробности в комментариях |
| `.gear/ezp2010-0.1-alt-fixes.patch` | наши правки `src/` (в архив по тегу они сами не попадают) |
| `.gear/fake-ezp2010.c`, `.gear/check-ezp.sh` | имитация программатора и проверка в `%check` |
| `.gear/tags/` | список тегов upstream для gear (`gear-store-tags -a`) |
| `update-sources.sh` | обновление до нового тега upstream |
| `README-AFALINA.md` | этот файл |

## Сборка и выкладка

```bash
~/aflinux/git/RPM/build-gear.sh ezp2010
```

Собирает закоммиченное состояние в hasher `~/hasher_p11`, кладёт rpm в
`~/aflinux/repo/x86_64/RPMS.aflinux`, src.rpm в `~/aflinux/repo/srpm`,
пересобирает индексы и пушит ветки и теги на GitHub. Проба без коммита:
`COMMIT=1 ~/aflinux/git/RPM/build-gear.sh ezp2010`.

## Обновление

Автоматически:

```bash
cd ~/aflinux/git/RPM/ezp2010
./update-sources.sh        # только слить новый тег, поправить spec, тег gear
./update-sources.sh -c     # то же и сразу сборка с выкладкой
```

Скрипт (общий `../update-upstream-git.sh`) берёт теги из remote
`upstream`, находит новейший тег `v<версия>`, сливает его в
`afalina`, ставит `Version`, `Release: alt1`, запись changelog,
обновляет `.gear/tags`, делает коммит и тег `<Version>-<Release>`.

Вручную:

```bash
git fetch --tags upstream
git merge --no-ff vНОВАЯ_ВЕРСИЯ
# в .gear/ezp2010.spec: Version, Release: alt1
add_changelog -e "- New version НОВАЯ_ВЕРСИЯ." .gear/ezp2010.spec
gear-store-tags -a
git add -A && gear-commit --no-edit && gear-create-tag
~/aflinux/git/RPM/build-gear.sh ezp2010
```

Если с новой версией патч не накладывается, правки нужно перенести заново
или убрать те, что уже есть в upstream.

Правка только упаковки (spec) при той же версии: `Release` +1
(alt2, alt3 ...), `add_changelog`, коммит, `gear-create-tag`, сборка.

## Что встроено и почему

- Крейты Rust лежат в `vendor/` (`cargo vendor`), `Cargo.lock` сделан `cargo generate-lockfile` (у upstream его нет). Обновляет оба `./update-sources.sh` (нужен cargo: пакет `rust-cargo` или переменная `CARGO`), `-v` пересобирает vendor без новой версии.
- Встроенный в крейт `libusb1-sys` исходник libusb удалён: программа собирается с системной libusb-1.0 (`libusb-devel`), контрольные суммы vendor пересчитывает `cargo-vendor-checksum --all` в %prep.

Правило: всегда системные библиотеки p11 вместо встроенных копий, где
можно; проверять при каждом обновлении пакета или ветки ALT.
