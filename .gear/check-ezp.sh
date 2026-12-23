#!/bin/sh -u
# Проверка ezp на имитации программатора (fake-ezp2010.c), без железа.
# Запуск: check-ezp.sh ПУТЬ_К_ezp ПУТЬ_К_fake-ezp2010.so
EZP="$1"; SO="$2"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
export FAKE_STATE="$T/state"
W=W25X80L; SIZE=1048576; FAILED=0
run() { env LD_PRELOAD="$SO" "$@" "$EZP" $ARGS >"$T/out" 2>"$T/err"; }
# t ОПИСАНИЕ ОЖИДАЕМЫЙ_КОД [ПЕРЕМЕННАЯ=ЗНАЧЕНИЕ ...]; аргументы ezp в ARGS
t() { n="$1"; want="$2"; shift 2; run "$@"; rc=$?
	if [ $rc = "$want" ]; then echo "ok: $n"; else
		echo "FAIL: $n (rc=$rc, expected $want): $(cat "$T/out" "$T/err")"; FAILED=1; fi; }
ok() { n="$1"; shift; if "$@"; then echo "ok: $n"; else echo "FAIL: $n"; FAILED=1; fi; }

ARGS=info
for i in 1 2 3 4; do t "info, run $i" 0; done
ok "full version string" grep -q 'FAKE-VERSION-12$' "$T/out"
head -c $SIZE /dev/urandom > "$T/new"
ARGS="write -t $W $T/new"; t "write" 0
ARGS="read -t $W $T/r1"; t "read" 0
ok "data matches" cmp "$T/new" "$T/r1"
ARGS="read -t $W $T/r2"; t "read again, final empty packet" 0 FAKE_ZLP=1
ok "data matches" cmp "$T/new" "$T/r2"
ARGS=info; t "info after read" 0
ARGS="read -t $W $T/bad"; t "interrupted read" 1 FAKE_SHORT=1
ok "no file left" test ! -e "$T/bad"
ARGS="read -t $W $T/bad"; t "dead programmer" 1 FAKE_DEAD=1
ok "no file left" test ! -e "$T/bad"
ARGS="read -t $W $T/r1"; t "failed read over an old file" 1 FAKE_SHORT=1
ok "old file kept" cmp "$T/new" "$T/r1"
ARGS=info; t "info after failures" 0
ARGS="read -t NOSUCH $T/bad"; t "unknown chip" 1
echo short > "$T/short"
ARGS="write -t $W $T/short"; t "write of a short file is refused" 1
ARGS="read -t $W $T/r3"; t "read after refused write" 0
ok "chip unchanged" cmp "$T/new" "$T/r3"
exit $FAILED
