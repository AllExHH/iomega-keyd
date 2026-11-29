[English](README.en.md) | **Deutsch**

# iomega-keyd – Iomega ScreenPlay Fernbedienung unter CoreELEC/Kodi

Macht die Fernbedienung des **Iomega ScreenPlay TV Link DX** (Modell 35045, NEC-Protokoll,
Adresse `0x53`) unter **CoreELEC/Kodi** voll nutzbar – inklusive der QWERTY-Tastatur auf
der Rückseite und der Steuerscheibe als Mauszeiger.

Die Keymap entstand unter CoreELEC 21, der aktuelle Stand läuft unter CoreELEC 22 (Nightly 20261127)
auf einem Odroid N2+ (Hardware-IR-Empfänger).

## Inhalt

| Datei | Zweck |
|---|---|
| `keymaps/iomega_screenplay.toml` | Keymap für `ir-keytable`: Navigation, Wiedergabe, Lautstärke, Suche, Auswerfen |
| `kodi/Lircmap.xml`, `kodi/keymaps/remote.xml` | Kodi-Belegung für Setup, Suche und Auswerfen |
| `iomega_keyd.py` | Dienst für die QWERTY-Tastatur (Fn/Alt/Symbol/Shift/Caps) und den Mausmodus |
| `iomega_keyd.json` | Konfiguration: angelernte Scancodes, Tastaturlayout, Maus |
| `autostart.sh` | Zeile für `/storage/.config/autostart.sh` |
| `keymaps/iomega_screenplay_dx.lircd.conf` | Gleiche Codes für LIRC |
| `keymaps/iomega_screenplay_dx.ir` | Gleiche Codes für den Flipper Zero (zum Testen/Nachsenden) |
| `tests/test_keyd.py` | Tests der Tastatur-Logik (ohne Hardware) |
| `tools/find_nec_codes.py` | Sucht NEC-Codetabellen in Firmware-Dateien |

## 1. Grundtasten (Keymap)

```bash
# auf der CoreELEC-Box (SSH)
mkdir -p /storage/.config/rc_keymaps
cp keymaps/iomega_screenplay.toml /storage/.config/rc_keymaps/
ir-keytable -c -w /storage/.config/rc_keymaps/iomega_screenplay.toml
ir-keytable -t        # Tasten drücken, Codes werden angezeigt (Strg+C beendet)
```

Dauerhaft laden: in `/storage/.config/rc_maps.cfg` die Zeile

```
* * iomega_screenplay.toml
```

eintragen und neu starten.

### Setup-, Such- und Auswerfen-Taste in Kodi

| Taste | Aktion | Weg |
|---|---|---|
| Setup | Einstellungen | `KEY_SETUP` → `blue` |
| Suche | Add-on *Global Search* | `KEY_SEARCH` → `green` |
| Auswerfen | zurück zum Vollbild-Video | `KEY_EJECTCD` → `eject` (ersetzt `EjectTray()`) |

Kodi akzeptiert in `remote.xml` nur bekannte Tastennamen. Deshalb werden die Farbtasten
`blue` und `green` genutzt, die diese Fernbedienung nicht hat.

1. *Global Search* (`script.globalsearch`) in Kodi aus dem Repository installieren.
2. `kodi/Lircmap.xml` nach `/storage/.kodi/userdata/` und `kodi/keymaps/remote.xml` nach
   `/storage/.kodi/userdata/keymaps/` kopieren. Vorhandene Dateien nicht überschreiben,
   sondern die Einträge ergänzen.
3. Kodi neu starten: `systemctl restart kodi`

## 2. QWERTY-Tastatur (iomega-keyd)

Der Dienst bildet die Tastatur-Logik der Original-Firmware nach:

| Taste (Farbe) | Wirkung |
|---|---|
| **Fn** (orange) | nächste Taste = Akzentbuchstabe (à ą ã é …) |
| **Alt** (rot) | nächste Taste = Ziffer / rotes Zeichen |
| **Symbol** (blau) | nächste Taste = blaues Sonderzeichen |
| **Shift** | nächster Buchstabe groß |
| **Caps Lock** | Großschreibung an/aus |

Fn, Alt, Symbol und Shift drückt man **nacheinander**: erst die Sondertaste, dann die
Zeichentaste. Sie gelten nur für ein Zeichen. Sonderfälle: Fn+Space = æ, Fn+Symbol = ø,
Fn+Punkt = ö, Symbol+Punkt = Komma.

Der Dienst liest die Scancodes über `/dev/lirc0` und belegt das Eingabegerät nicht.
(Exklusiv belegen geht unter CoreELEC nicht, weil `eventlircd` das Gerät hält.) Alle übrigen
Tasten (Pfeile, Play, Lautstärke …) laufen wie bisher über die Keymap aus Schritt 1 und
`eventlircd`. Codes, die der Dienst verarbeitet, dürfen deshalb nicht in der toml stehen.
Er braucht nur Python 3 und keine Zusatzpakete.

In `iomega_keyd.json` sind alle Tasten bereits angelernt. Die früher als `KEY_1` … `KEY_0`
belegten Codes sind in Wahrheit die Tasten Q bis P. Ziffern gibt es mit **Alt** + Q bis P.

### Installation

1. Den Repo-Ordner per SMB/SSH nach `/storage/.config/iomega-keyd/` kopieren.
2. **Optional: Tasten neu anlernen** (Dienst vorher beenden):
   ```bash
   python3 /storage/.config/iomega-keyd/iomega_keyd.py --learn
   ```
   Jede angezeigte Taste einmal kurz drücken. 10 s ohne Druck überspringt die Taste.
   Das Ergebnis wird in `iomega_keyd.json` gespeichert.
3. `"layout"` in `iomega_keyd.json` muss zu dem Layout passen, mit dem Kodi physische
   Tastaturen liest. Auf der Testbox ist das `"us"`. Sind y/z vertauscht oder kommt bei
   Symbol + W nur `q` statt `@`, passt das Layout nicht. Mit `"us"` werden Akzentbuchstaben
   ohne Akzent getippt (à → a).
4. Testen:
   ```bash
   python3 /storage/.config/iomega-keyd/iomega_keyd.py
   ```
5. **Autostart:** Die Zeile aus `autostart.sh` in `/storage/.config/autostart.sh`
   übernehmen und neu starten. Log: `/storage/.kodi/temp/iomega_keyd.log`.

Nur Scancodes ansehen: `iomega_keyd.py --monitor`

### Mausmodus

Die linke Steuerscheibe sendet 16 Richtungen. Im Mausmodus wird sie zum Mauszeiger
(länger halten = schneller), OK ist der Klick. Zum Einschalten in `iomega_keyd.json` unter
`"mouse" → "toggle"` den Scancode einer Taste eintragen, die zwischen Maus und normaler
Bedienung umschalten soll. `"start_enabled": true` startet direkt im Mausmodus.

**Einschränkung:** Der Mausmodus ist ab Werk aus und mit dem LIRC-Eingang nicht an der
Hardware getestet. Der Dienst kann Tasten nicht abfangen, daher wirken belegte Tasten der
Steuerscheibe (Play, Stop, Spulen, OK) zusätzlich über die Keymap.

### Konfiguration (`iomega_keyd.json`)

| Schlüssel | Bedeutung |
|---|---|
| `layout` | `de` (QWERTZ) oder `us` – muss zu Kodi passen |
| `lirc_device` | LIRC-Gerät; `null` = `/dev/lirc0` |
| `repeat_window_ms` | Wiederholungen innerhalb dieser Zeit gelten als „gehalten“ |
| `fallback_strip_accents` | Zeichen, die das Layout nicht kennt, ohne Akzent tippen (à → a) |
| `letters` / `keys` / `modifiers` | Scancodes (werden von `--learn` gefüllt) |
| `mouse` | Mausmodus: `toggle`, `click`, `step`, `max_step`, `directions` |

## Hinweise

- Findet das Anlernen Codes, die schon in der toml stehen, diese Zeilen aus der toml
  entfernen. Sonst werden sie doppelt ausgelöst.
- Im Layout `de` fehlen ` und ^ (Tottasten).
- Wird jedes Zeichen doppelt getippt, läuft der Dienst zweimal
  (`pgrep -af iomega_keyd` bzw. Autostart prüfen).

## ODROID-N2+: Taster, LED, Lüfter## Tests

```bash
python3 tests/test_keyd.py
```

## Quellen

Die Codes und die Tastatur-Logik stammen aus der Original-Firmware des ScreenPlay DX
(`libosdengine.a`, `input_dfb_events.o`, `irkernel.c.patch`) aus
[coolshou/screenplay-dx](https://github.com/coolshou/screenplay-dx). Dieses Repo enthält
keine Firmware-Dateien.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
