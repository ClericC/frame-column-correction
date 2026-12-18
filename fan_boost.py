#!/usr/bin/env python3
# Copyright (c) 2026 ClericC - MIT License - https://github.com/ClericC/frame-column-correction
"""Fan boost for Column Correction (runs as root, started by systemd in place of Valve's fan control).

It does NOT replace Valve's fan control: it runs Valve's own fancontrol.py with Valve's own settings, and when
FAN_BOOST=1 is set in /home/steamos/vcom-fix/vcom.conf it adds the two camera temperature sensors to the list
of heat sources, with a straight curve: 30 % at 40 °C up to 50 % at 50 °C (never above Valve's own maximum).
All of Valve's sources (CPU, GPU) and their protection stay as they are: the fan follows whichever needs more.

If FAN_BOOST is not 1, or anything at all goes wrong while setting up, Valve's fan control is started unchanged.
"""
import importlib.util
import os
import re
import sys
import tempfile

VALVE_DIR = os.environ.get("VCOM_FAN_VALVE_DIR", "/usr/share/deckard-fan-control")
ORIGINAL = os.path.join(VALVE_DIR, "fancontrol.py")
VALVE_CONF = os.path.join(VALVE_DIR, "deckard-config.yaml")
SETTINGS = os.environ.get("VCOM_CONF", "/home/steamos/vcom-fix/vcom.conf")
CAMERAS = ("camera0_thermal", "camera1_thermal")
START_T, FULL_T = 40.0, 50.0            # curve: START_PCT at START_T, rising to the maximum at FULL_T
START_PCT, MAX_PCT_DEFAULT = 30, 50


def setting(key, pattern):
    """One KEY=value from the settings file, read as data (never executed); None if missing or invalid."""
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            for line in f:
                m = re.fullmatch(key + "=(" + pattern + ")", line.strip())
                if m:
                    return m.group(1)
    except OSError:
        pass
    return None


def fallback(why):
    """Start Valve's fan control exactly as their service would."""
    if why:
        print(f"fan boost: {why}; starting the original fan control", flush=True)
    os.execv(ORIGINAL, [ORIGINAL] + sys.argv[1:])


class CameraCurve:
    """Fan output for the camera temperature: 0 below START_T (Valve's minimum applies), then a straight line."""

    def __init__(self, max_pct):
        self.max_pct = max_pct
        self.output = 0

    def update(self, temp_input, _power):
        if temp_input < START_T:
            self.output = 0
        else:
            frac = min(1.0, (temp_input - START_T) / (FULL_T - START_T))
            self.output = int(round(START_PCT + (self.max_pct - START_PCT) * frac))
        return self.output


def main():
    if sys.argv[1:] != ["--run"]:
        fallback(None)                       # --stop and anything else: Valve's code, unchanged
    if setting("FAN_BOOST", "[01]") != "1":
        fallback(None)
    try:
        mx = setting("FAN_BOOST_MAX", "[0-9]{1,3}")
        max_pct = min(55, max(START_PCT, int(mx))) if mx else MAX_PCT_DEFAULT
        sys.path.insert(0, VALVE_DIR)        # Valve's code imports its PID module from its own folder
        spec = importlib.util.spec_from_file_location("valve_fancontrol", ORIGINAL)
        valve = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(valve)       # defines the classes only (its __main__ block does not run)
        with open(VALVE_CONF, encoding="utf-8") as f:
            cfg = valve.yaml.safe_load(f)
        for cam in CAMERAS:
            valve.get_full_path(cfg["base_hwmon_path"], cam)   # raises if the sensor does not exist
        # same keys as Valve's own entries; the controller is replaced below with the capped camera curve
        template = {"max_temp": 95, "temp_hysteresis": 1, "sensor_name": "temp1", "poll_mult": 1,
                    "type": "quadratic", "A": 0, "B": 0, "C": 0, "T_threshold": START_T}
        cfg["devices"] = list(cfg["devices"]) + [dict(template, hwmon_name=cam, nice_name=f"CAM{i}")
                                                 for i, cam in enumerate(CAMERAS)]
        fd, path = tempfile.mkstemp(prefix="vcom-fan-", suffix=".yaml")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            valve.yaml.safe_dump(cfg, f)
        controller = valve.FanController(config_file=path)
        os.unlink(path)
        n = 0
        for dev in controller.devices:
            if dev.nice_name.startswith("CAM"):
                dev.controller = CameraCurve(max_pct)
                n += 1
        if n != len(CAMERAS):
            raise RuntimeError("camera sensors not set up")
    except Exception as e:                   # never leave the fan without control
        fallback(f"{type(e).__name__}: {e}")
    print(f"fan boost on: cameras {START_PCT}% at {START_T:.0f} C up to {max_pct}% at {FULL_T:.0f} C", flush=True)
    controller.loop_control()
    controller.on_exit(None, None)


if __name__ == "__main__":
    main()
