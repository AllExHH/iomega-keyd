[English](README.en.md) | **Deutsch**

# ODROID-N2+: Power-Taster, LED, Lüfter, Aufwecken per Fernbedienung

Optionale Ergänzungen, unabhängig vom Tastaturdienst. Getestet auf einem ODROID-N2+
(`g12b_w400_b`) mit CoreELEC 22 (Nightly 20261127, Kernel 5.15.196). Andere Boards und
Kernel können andere GPIO-Nummern und Device Trees haben.

## Verdrahtung (Taster mit LED)

Nur bei ausgeschalteter, stromloser Box anschließen.

| Funktion | Pin | GPIO |
|---|---|---|
| Taster | 11 | `GPIOX_3` (479) |
| Taster Masse | 9 | – |
| LED + | 8 | `GPIOX_12` (488) |
| LED − | 6 | – |

Die LED braucht einen für 3,3 V passenden Vorwiderstand (eingebaut oder in Reihe).

## Ausschalten per Taster

Der Kernel-Treiber `gpio-keypad` startet hier nicht (`probe ... failed with error -22`).
`powerbutton/powerbutton.py` überwacht deshalb GPIO 479: etwa 1 s halten fährt die Box
herunter, kurzes Antippen bewirkt nichts.

```bash
mkdir -p /storage/.config/powerbutton /storage/.config/system.d
cp powerbutton/powerbutton.py /storage/.config/powerbutton/
cp powerbutton/powerbutton.service /storage/.config/system.d/
systemctl daemon-reload && systemctl enable --now powerbutton
```

**Einschalten per Taster funktioniert nicht.** Weder `gpiopower='GPIOX_3'` noch
`gpiopower='479'` in `/flash/config.ini` haben die Box geweckt. Im Log steht in beiden Fällen
`bl30_manager: gpiopower: 65535 (...)`. Die Ursache ist nicht geklärt.

## Einschalten per Fernbedienung

In `/flash/config.ini` (nur zum Bearbeiten beschreibbar mounten, vorher sichern):

```ini
remotewakeup='0xed12ac53'
```

Das ist der NEC-Code der Power-Taste (`0x5312`) im U-Boot-Format. Danach neu starten.

```bash
cp /flash/config.ini /storage/backup/config.ini.bak
mount -o remount,rw /flash
nano /flash/config.ini
sync; mount -o remount,ro /flash
```

## LED als Heartbeat (Device Tree)

**Vorsicht:** Eine fehlerhafte `dtb.img` kann den Start verhindern. Vorher eine Kopie
**auf einem anderen Rechner** sichern, damit man sie am Startmedium zurückspielen kann.
CoreELEC-Updates können die Datei ersetzen. Dann die Änderung an der **neuen** Datei
wiederholen, nie eine alte `dtb.img` über eine neue Version kopieren.

`/flash/dtb.img` ist hier ein gzip-komprimierter Amlogic-Container mit mehreren Device Trees.
`fdtput` von CoreELEC hat nur den Eintrag des laufenden Boards (`g12b_w400_b`) geändert.
`dtc` kann die Datei nicht direkt lesen.

Zuerst den Phandle der GPIO-Bank prüfen (hier `29`). Die `78` ist der Offset von `GPIOX_12`.

```bash
cp /flash/dtb.img /storage/backup/dtb.img.original
cp /flash/dtb.img /tmp/dtb.new
fdtget /tmp/dtb.new /pinctrl@ff634480/banks@ff6346c0 phandle      # erwartet: 29
fdtput -c /tmp/dtb.new /gpioleds/button_led
fdtput -t s /tmp/dtb.new /gpioleds/button_led label button_led
fdtput -t u /tmp/dtb.new /gpioleds/button_led gpios 29 78 0
fdtput -t s /tmp/dtb.new /gpioleds/button_led linux,default-trigger heartbeat
```

Die Kopie prüfen und erst dann nach `/flash/dtb.img` schreiben (`/flash` dafür beschreibbar
mounten). Nach dem Neustart gibt es `/sys/class/leds/button_led` mit Trigger `heartbeat`.

## Lüfterregelung

Auf der Testbox stand der `pwm-fan` auch bei 27 °C auf der höchsten Stufe.
`fancontrol/fancontrol.py` regelt nach der SoC-Temperatur (Prüfung alle 5 s):

| Stufe | ein ab | zurück unter |
|---|---|---|
| 1 | 50 °C | 45 °C |
| 2 | 60 °C | 55 °C |
| 3 | 68 °C | 63 °C |

Darunter ist der Lüfter aus. Bei nicht lesbarer Temperatur und beim Beenden des Dienstes ist
Stufe 3 vorgesehen. Die Schwellen sind eigene Werte, keine Herstellervorgabe. Vorher prüfen,
dass `cooling_device0` der `pwm-fan` ist (`cat /sys/class/thermal/cooling_device0/type`) und
dass der Lüfter auf Stufe 1 anläuft. Das Verhalten unter hoher Last ist nicht getestet.

```bash
mkdir -p /storage/.config/fancontrol /storage/.config/system.d
cp fancontrol/fancontrol.py /storage/.config/fancontrol/
cp fancontrol/fancontrol.service /storage/.config/system.d/
systemctl daemon-reload && systemctl enable --now fancontrol
```
