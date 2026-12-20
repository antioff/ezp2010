#!/bin/sh -eu
# Обновить ezp2010 до новейшего тега upstream и заново собрать vendor/.
#
# Что делает:
#  1) ../update-upstream-git.sh без коммита не умеет, поэтому здесь своё:
#     git fetch тегов upstream, новейший тег v<версия>; если он не новее
#     Version в spec, ничего не меняет (кроме -v: пересобрать vendor);
#  2) git merge тега в afalina;
#  3) Cargo.lock заново (cargo generate-lockfile), vendor/ заново
#     (cargo vendor --locked), из крейта libusb1-sys удаляется встроенный
#     исходник libusb (собираем с системной);
#  4) Version, Release alt1, changelog, .gear/tags, коммит, тег;
#  5) с -c сборка и выкладка.
# Нужен cargo (пакет rust-cargo; или путь в переменной CARGO).
# Запуск: ./update-sources.sh [-v] [-c]
VEND=0; COMMIT=0
for a; do case "$a" in -v) VEND=1 ;; -c) COMMIT=1 ;; *) echo "usage: $0 [-v] [-c]" >&2; exit 2 ;; esac; done
G="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
SPEC="$G/.gear/ezp2010.spec"
CARGO="${CARGO:-cargo}"
cd "$G"
[ "$(git rev-parse --abbrev-ref HEAD)" = afalina ] || { echo "switch to branch afalina first" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { echo "uncommitted changes, commit them first" >&2; exit 1; }

git fetch -q --tags upstream
TAG="$(git tag -l 'v[0-9]*' | grep -E '^v[0-9]+(\.[0-9]+)*$' | sort -V | tail -1)"
NEW="${TAG#v}"
OLD="$(sed -n 's/^Version:[[:space:]]*//p' "$SPEC" | head -1)"
echo "ezp2010: spec $OLD, upstream $NEW"
if [ "$(rpmvercmp "$NEW" "$OLD")" -le 0 ]; then
	[ "$VEND" = 1 ] || { echo "already up to date"; exit 0; }
	NEW="$OLD"
else
	git merge --no-ff --no-commit "$TAG" >/dev/null || { echo "merge conflict, resolve by hand" >&2; exit 1; }
fi

rm -rf vendor Cargo.lock
"$CARGO" generate-lockfile
"$CARGO" vendor --locked vendor >/dev/null
rm -rf vendor/libusb1-sys/libusb
# убрать удалённые файлы и из .cargo-checksum.json, иначе
# cargo-vendor-checksum в %prep ищет их и падает
python3 -c 'import json,sys;p=sys.argv[1];d=json.load(open(p));d["files"]={k:v for k,v in d["files"].items() if not k.startswith("libusb/")};json.dump(d,open(p,"w"),separators=(",",":"))' vendor/libusb1-sys/.cargo-checksum.json

if [ "$NEW" != "$OLD" ]; then
	sed -i "0,/^Version:.*/s//Version: $NEW/; 0,/^Release:.*/s//Release: alt1/" "$SPEC"
	add_changelog -e "- New version $NEW (upstream tag $TAG)." "$SPEC"
else
	R="$(sed -n 's/^Release:[[:space:]]*alt//p' "$SPEC" | head -1)"
	sed -i "0,/^Release:.*/s//Release: alt$((R + 1))/" "$SPEC"
	add_changelog -e "- Updated vendored crates." "$SPEC"
fi
gear-store-tags -a
git add -f -A vendor Cargo.lock .gear
VR="$(sed -n 's/^Version:[[:space:]]*//p' "$SPEC" | head -1)-$(sed -n 's/^Release:[[:space:]]*//p' "$SPEC" | head -1)"
git commit -q -m "$VR" -m "upstream $TAG, vendored crates refreshed"
gear-create-tag
echo "updated: tag $VR"
if [ "$COMMIT" = 1 ]; then
	"$G/../build-gear.sh" ezp2010
else
	echo "next: ~/aflinux/git/RPM/build-gear.sh ezp2010"
fi
