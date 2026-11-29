#!/usr/bin/env python3
"""Taster an Pin 11 (GPIO 479, gegen Masse): gedrueckt halten faehrt die Box herunter."""
import os, subprocess, time

GPIO = 479
HOLD = 1.0       # Sekunden
POLL = 0.05
PATH = "/sys/class/gpio/gpio%d" % GPIO

class Button:
    """Loest einmal aus, wenn nach einem Ruhezustand lange genug gedrueckt wird."""
    def __init__(self, hold=HOLD):
        self.hold, self.armed, self.since = hold, False, None
    def update(self, level, now):
        if level == 1:                       # losgelassen -> scharf schalten
            self.armed, self.since = True, None
        elif self.armed:
            if self.since is None:
                self.since = now
            elif now - self.since >= self.hold:
                self.armed = False
                return True
        return False

def shutdown():
    print("Taster gehalten -> Herunterfahren", flush=True)
    try:
        subprocess.run(["kodi-send", "--action=Powerdown"], check=True, timeout=10)
        time.sleep(30)                       # laeuft das System dann noch, hart nachfassen
    except (OSError, subprocess.SubprocessError) as e:
        print("kodi-send fehlgeschlagen: %s" % e, flush=True)
    subprocess.run(["systemctl", "poweroff"])

def main():
    if not os.path.exists(PATH):
        with open("/sys/class/gpio/export", "w") as f:
            f.write(str(GPIO))
        time.sleep(0.2)
    with open(PATH + "/direction", "w") as f:
        f.write("in")
    button = Button()
    print("ueberwache GPIO %d" % GPIO, flush=True)
    while True:
        with open(PATH + "/value") as f:
            level = int(f.read())
        if button.update(level, time.monotonic()):
            shutdown()
        time.sleep(POLL)

if __name__ == "__main__":
    main()
