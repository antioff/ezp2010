# ezp2010: gear-репозиторий для AltLinux (p11)

Пакет `ezp2010`: программа `ezp` для программатора EZP2010 (SPI Flash, EEPROM 24/25/93): `ezp info`, `ezp detect`, `ezp read --type=W25Q64 bios.bin`, `ezp write --type=W25Q64 bios.bin`, `ezp erase`, список микросхем `ezp list`. Программа производителя есть только под Windows. Правило udev даёт доступ к программатору (USB 10c4:f5a0) группе `uucp` и пользователю за экраном.

Upstream: https://github.com/hsorbo/ezp2010, лицензия GPL-2.0. Зеркало на GitHub: `antioff/ezp2010` (публичный).

## Как устроен репозиторий

Это клон git upstream (remote `upstream`). Ветка `afalina` начинается с
тега upstream и добавляет только наши файлы:

| Путь | Что это |
|---|---|
| `.gear/rules` | правило `tar: v@version@:.`: архив дерева upstream по тегу |
| `.gear/ezp2010.spec` | spec, подробности в комментариях |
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

Правка только упаковки (spec) при той же версии: `Release` +1
(alt2, alt3 ...), `add_changelog`, коммит, `gear-create-tag`, сборка.

## Что встроено и почему

- Крейты Rust лежат в `vendor/` (`cargo vendor`), `Cargo.lock` сделан `cargo generate-lockfile` (у upstream его нет). Обновляет оба `./update-sources.sh` (нужен cargo: пакет `rust-cargo` или переменная `CARGO`), `-v` пересобирает vendor без новой версии.
- Встроенный в крейт `libusb1-sys` исходник libusb удалён: программа собирается с системной libusb-1.0 (`libusb-devel`), контрольные суммы vendor пересчитывает `cargo-vendor-checksum --all` в %prep.

Правило: всегда системные библиотеки p11 вместо встроенных копий, где
можно; проверять при каждом обновлении пакета или ветки ALT.
