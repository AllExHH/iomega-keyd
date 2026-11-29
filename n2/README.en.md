**English** | [Deutsch](README.md)

# ODROID-N2+: power button, LED, fan, wake by remote

Optional extras, independent of the keyboard service. Tested on an ODROID-N2+
(`g12b_w400_b`) with CoreELEC 22 (nightly 20261127, kernel 5.15.196). Other boards and
kernels may use different GPIO numbers and device trees.

## Wiring (button with LED)

Connect only while the box is off and unplugged.

| Function | Pin | GPIO |
|---|---|---|
| Button | 11 | `GPIOX_3` (479) |
| Button ground | 9 | – |
| LED + | 8 | `GPIOX_12` (488) |
| LED − | 6 | – |

The LED needs a series resistor suitable for 3.3 V (built in or added).

## Power off with the button

The kernel driver `gpio-keypad` does not start here (`probe ... failed with error -22`), so
`powerbutton/powerbutton.py` watches GPIO 479: hold for about 1 s to shut down; a short tap
does nothing.

```bash
mkdir -p /storage/.config/powerbutton /storage/.config/system.d
cp powerbutton/powerbutton.py /storage/.config/powerbutton/
cp powerbutton/powerbutton.service /storage/.config/system.d/
systemctl daemon-reload && systemctl enable --now powerbutton
```

**Power on with the button does not work.** Neither `gpiopower='GPIOX_3'` nor
`gpiopower='479'` in `/flash/config.ini` woke the box. In both cases the log shows
`bl30_manager: gpiopower: 65535 (...)`. The cause is unknown.

## Power on with the remote

In `/flash/config.ini` (remount writable only for editing, back it up first):

```ini
remotewakeup='0xed12ac53'
```

This is the NEC code of the power key (`0x5312`) in U-Boot format. Reboot afterwards.

```bash
cp /flash/config.ini /storage/backup/config.ini.bak
mount -o remount,rw /flash
nano /flash/config.ini
sync; mount -o remount,ro /flash
```

## LED as heartbeat (device tree)

**Caution:** a broken `dtb.img` can stop the box from booting. Keep a copy **on another
computer** first so you can restore it on the boot medium. CoreELEC updates may replace the
file. Then repeat the change on the **new** file; never copy an old `dtb.img` over a newer
version.

Here `/flash/dtb.img` is a gzip-compressed Amlogic container with several device trees.
CoreELEC's `fdtput` changed only the entry of the running board (`g12b_w400_b`).
`dtc` cannot read the file directly.

First check the phandle of the GPIO bank (`29` here). `78` is the offset of `GPIOX_12`.

```bash
cp /flash/dtb.img /storage/backup/dtb.img.original
cp /flash/dtb.img /tmp/dtb.new
fdtget /tmp/dtb.new /pinctrl@ff634480/banks@ff6346c0 phandle      # expected: 29
fdtput -c /tmp/dtb.new /gpioleds/button_led
fdtput -t s /tmp/dtb.new /gpioleds/button_led label button_led
fdtput -t u /tmp/dtb.new /gpioleds/button_led gpios 29 78 0
fdtput -t s /tmp/dtb.new /gpioleds/button_led linux,default-trigger heartbeat
```

Check the copy before writing it to `/flash/dtb.img` (remount `/flash` writable for that).
After a reboot `/sys/class/leds/button_led` exists with trigger `heartbeat`.

## Fan control

On the test box the `pwm-fan` ran at the highest level even at 27 °C.
`fancontrol/fancontrol.py` follows the SoC temperature (checked every 5 s):

| Level | on from | back below |
|---|---|---|
| 1 | 50 °C | 45 °C |
| 2 | 60 °C | 55 °C |
| 3 | 68 °C | 63 °C |

Below that the fan is off. Level 3 is intended when the temperature cannot be read and when
the service stops. The thresholds are our own choice, not a vendor specification. First check
that `cooling_device0` is the `pwm-fan` (`cat /sys/class/thermal/cooling_device0/type`) and
that the fan starts at level 1. Behaviour under heavy load has not been tested.

```bash
mkdir -p /storage/.config/fancontrol /storage/.config/system.d
cp fancontrol/fancontrol.py /storage/.config/fancontrol/
cp fancontrol/fancontrol.service /storage/.config/system.d/
systemctl daemon-reload && systemctl enable --now fancontrol
```
