#!/usr/bin/python3
# Проверка окна ezp-gui на имитации программатора, без экрана и железа.
# Запуск: check-gui.py EZP_GUI EZP FAKE_SO [КАТАЛОГ_ДЛЯ_СНИМКОВ]
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time

from PyQt6.QtCore import QProcessEnvironment

gui, ezp, so = map(os.path.abspath, sys.argv[1:4])
shots = sys.argv[4] if len(sys.argv) > 4 else None
T = tempfile.mkdtemp()
os.environ.update(QT_QPA_PLATFORM="offscreen", XDG_CONFIG_HOME=T,
                  FAKE_STATE=T + "/state", EZP_BIN=T + "/ezp")
with open(T + "/ezp", "w") as h:    # libusb подменяется только у ezp
    h.write(f'#!/bin/sh\nLD_PRELOAD="{so}" exec "{ezp}" "$@"\n')
os.chmod(T + "/ezp", 0o755)
sys.dont_write_bytecode = True
ld = importlib.machinery.SourceFileLoader("ezpgui", gui)
G = importlib.util.module_from_spec(importlib.util.spec_from_loader("ezpgui", ld))
ld.exec_module(G)
app = G.QApplication([gui])
w = G.Window()
w.show()
asked = []
w.ask = lambda title, text: asked.append(text) or w.answer
w.answer = True
failed = 0


def ok(name, cond):
    global failed
    print(("ok: " if cond else "FAIL: ") + name)
    if not cond:
        failed = 1
        print(w.log.toPlainText()[-600:])


def do(btn):
    """Нажать кнопку, дождаться конца операции, вернуть новое в журнале."""
    n = len(w.log.toPlainText())
    assert btn.isEnabled(), btn.text()
    btn.click()
    end = time.time() + 30
    while w.busy() and time.time() < end:
        app.processEvents()
        time.sleep(0.005)
    app.processEvents()
    return w.log.toPlainText()[n:]


def shot(name):
    if shots:
        app.processEvents()
        w.grab().save(f"{shots}/{name}.png")


def env(**kw):
    e = QProcessEnvironment.systemEnvironment()
    for k, v in kw.items():
        e.insert(k, str(v))
    w.proc.setProcessEnvironment(e)


ok("full chip list", w.filter.rowCount() == 750)
ok("nothing to do without a chip", not w.read_btn.isEnabled() and not w.write_btn.isEnabled())
w.search.setText("winbond x80")
ok("search by vendor and name", w.filter.rowCount() == 4)
w.search.setText("")
w.kind.setCurrentIndex(4)
ok("filter by type", w.filter.rowCount() == 218)
ok("info", "Hardware test ok" in do(w.info_btn))
env(FAKE_BADTEST=1)
ok("failed self-test explained", "Самотест с ошибкой" in do(w.info_btn))
env()
do(w.info_btn)
ok("detect selects the chip", "Определена W25P80" in do(w.detect_btn) and w.chip()["name"] == "W25P80")
data = os.urandom(1 << 20)
with open(T + "/new.bin", "wb") as h:
    h.write(data)
with open(T + "/short.bin", "wb") as h:
    h.write(data[:1000])
w.load_file(T + "/short.bin")
ok("file of a wrong size cannot be written", not w.write_btn.isEnabled())
w.load_file(T + "/new.bin")
w.answer = False
ok("refused confirmation does nothing", do(w.write_btn) == "")
ok("no-backup warning", "не читали" in asked[-1])
w.answer = True
ok("erase, write, verify", "совпадает с буфером" in do(w.write_btn))
w.set_buffer(b"", "")
ok("read twice", "Два чтения совпали" in do(w.read_btn) and w.buffer == data)
shot("main")
w.save_file(T + "/out.bin")
with open(T + "/out.bin", "rb") as h:
    ok("save", h.read() == data)
env(FAKE_FLAKY=1)
w.set_buffer(data[::-1], "x")
ok("bad contact is noticed", "различаются" in do(w.read_btn) and w.buffer == data[::-1])
env(FAKE_SHORT=1)
ok("interrupted read is an error", "оборвалось" in do(w.read_btn))
env(FAKE_DEAD=1)
ok("dead programmer is an error", "не отвечает" in do(w.read_btn))
env()
ok("difference is reported", "не совпадает" in do(w.verify_btn))
ok("erase", "Стёрто" in do(w.erase_btn))
ok("blank chip is noticed", "равны FF" in do(w.read_btn))
w.select_chip("ATC93LC46(16bit)")
ok("no erase button for EEPROM 93", not w.erase_btn.isEnabled())
shot("eeprom")
ok("window closes", w.close())
sys.exit(failed)
