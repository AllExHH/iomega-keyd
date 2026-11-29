#!/usr/bin/env python3
"""Temperaturabhaengige Regelung fuer den pwm-fan des ODROID-N2+."""
import signal, sys, time

TEMP = "/sys/class/thermal/thermal_zone0/temp"
FAN = "/sys/class/thermal/cooling_device0/cur_state"
UP = {1: 50, 2: 60, 3: 68}      # ab dieser Temperatur (Grad C) auf die Stufe
DOWN = {1: 45, 2: 55, 3: 63}    # erst darunter wieder eine Stufe zurueck
MIN_LEVEL = 0
MAX_LEVEL = 3

def next_level(level, temp):
    while level < MAX_LEVEL and temp >= UP[level + 1]:
        level += 1
    while level > MIN_LEVEL and temp < DOWN[level]:
        level -= 1
    return level

def set_fan(level):
    with open(FAN, "w") as f:
        f.write(str(level))

def main():
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    level, shown = MIN_LEVEL, None
    try:
        while True:
            try:
                with open(TEMP) as f:
                    temp = int(f.read()) / 1000
                level = next_level(level, temp)
            except (OSError, ValueError) as e:
                temp, level = None, MAX_LEVEL
                print("Temperatur nicht lesbar: %s" % e, flush=True)
            set_fan(level)
            if level != shown:
                print("Stufe %d bei %s Grad" % (level, temp), flush=True)
                shown = level
            time.sleep(5)
    finally:
        set_fan(MAX_LEVEL)

if __name__ == "__main__":
    main()
