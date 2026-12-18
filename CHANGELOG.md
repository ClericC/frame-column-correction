# Changelog

All notable changes to Column Correction. Versions follow the release tags on GitHub.

## 2.3 (2026-12)

### Fan
- New **Cooling** screen (button at the bottom of the app) with the fan mode **Valve / Boosted**. *Boosted* runs Valve's own fan control with Valve's own settings and adds the camera temperature as one more heat source: 30 % at 40 °C up to the maximum at 50 °C. The maximum is adjustable, 30–55 % (50 % by default). Valve's CPU/GPU protection and maximum speed stay as they are. *Valve* (unchanged) is the default.
- How: a small systemd drop-in starts Valve's fan control through `/etc/vcom-fix/fan_boost.py`. If that file is missing (for example after a SteamOS update) or anything goes wrong while setting up, Valve's fan control is started unchanged. Removing the service (see README) removes the drop-in as well.

### Temperature tracking
- **Slower cool-down:** the display estimate now falls more slowly than it rises (`COOL_MIN`, 60 minutes by default, adjustable in the app). The displays sit in front of the warm cooling plate and cool down much more slowly than the cameras.
- **Headset taken off:** the service reads the display backlight (switched off by the presence sensor). While the headset is off, the estimate does not fall for 25 minutes (`HOLD_MIN`), then slowly. After putting it back on, it stays until the cameras have warmed up to it again (at most 15 minutes). Before, a 10-minute break could lower the correction by several steps and stripes showed until it recovered.
- **After sleep** the estimate cools down with the warm-up delay (`LAG_MIN`), not the slower cool-down delay: while the headset sleeps, the processor and fan are off and nothing keeps the displays warm.
- The app shows "held" next to the display temperature while this happens.
- The state file reports `worn`, `holding`, `fan_boost`, `fan_boost_max`, `fan_pwm` and `fan_rpm`.

### App
- Three tabs at the bottom: *Calibration tools*, *Cooling*, and Close/Back.
- *Calibration tools*: a cool-down delay next to the warm-up delay.

## 2.2 (2026-11, not released separately)

### Service
- **Cooling after sleep fixed.** After a gap longer than `LAG_MIN` (for example when the headset slept), the display temperature estimate jumped straight to the camera temperature, as if the displays had cooled down completely. It now cools down gradually over the gap.
- **Optional higher limit:** `MAX_OFFSET` in the settings file raises the upper offset limit from +45 up to at most +55. Without it, nothing changes. The state file reports `max_offset`.

### App
- "+" and "−" no longer change the trim once the service's limit is reached (the change would have had no effect); the app shows "Limit reached" instead.

## 2.1 (2026-11)

### App
- New **Calibration tools** screen (button at the bottom of the app):
  - test patterns **Grey**, **Green** and **Blue**: a large flat background fixed in the room about 2 m in front of you;
  - **Ghosting** test: a high-contrast checkerboard that moves with the head for 5 minutes, then a grey background with a check question;
  - **Display warm-up delay** (`LAG_MIN`) with −/+ buttons (5–60 minutes), no need to edit the settings file anymore.
- **Undo** after saving a cold or hot point (available for 20 seconds): restores the previous point and trims.
- The confirm button now shows the temperature that will be saved ("Press again to save at 44 °C").
- **German** user interface. The app keeps its English name "Column Correction" in German.
- Language buttons are now in the order EN, DE, RU.
- The app shows when the service has paused because of an unknown display driver.

### Service
- **Driver compatibility check** before the first write: the factory VCOM values reported by the driver (`panel_info`) must match the displays' own memory (`panel_mfg_info`), and all expected debugfs files must exist. If not, the service writes nothing and reports `error=unknown_driver`.
- The state file `/run/vcom-fix.state` now also reports `compat`, `kernel` and `version`.

### Documentation
- FAQ in English, Russian and German.
- This changelog.

### Upgrading from 2.0
Install as usual (see *Update* in the README). Settings are kept; nothing needs to be recalibrated.

## 2.0 (2026-11)

First public release.

- `vcom-fix` service: shifts each display's VCOM relative to its own factory value, following a lagged display temperature estimate derived from the camera sensors (cold point, hot point, linear in between).
- Factory values are read automatically for each headset, for the current refresh rate; the correction is re-applied after a refresh-rate change or wake-up.
- Safety limits: −10 … +45 steps from the factory value; nothing is written if the factory values cannot be read.
- SteamVR dashboard app "Column Correction" ("Коррекция столбцов"): on/off, per-display trims, saving the cold and hot calibration points, English and Russian.
- Installer and uninstaller; settings are kept on update.
