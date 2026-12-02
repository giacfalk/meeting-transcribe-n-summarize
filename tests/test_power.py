"""AC-power detection and the auto_process setting."""

from collections import namedtuple

import pytest

from meetingrec import config, osutil

_Batt = namedtuple("_Batt", "percent secsleft power_plugged")


def test_on_external_power_reads_the_battery(monkeypatch):
    psutil = pytest.importorskip("psutil")
    monkeypatch.setattr(psutil, "sensors_battery", lambda: _Batt(50, 1000, True))
    assert osutil.on_external_power() is True              # plugged in
    monkeypatch.setattr(psutil, "sensors_battery", lambda: _Batt(50, 1000, False))
    assert osutil.on_external_power() is False             # on battery
    monkeypatch.setattr(psutil, "sensors_battery", lambda: None)
    assert osutil.on_external_power() is True              # desktop, no battery
    monkeypatch.setattr(psutil, "sensors_battery", lambda: _Batt(50, 1000, None))
    assert osutil.on_external_power() is True              # charging state unknown


def test_on_external_power_defaults_true_when_psutil_unavailable(monkeypatch):
    psutil = pytest.importorskip("psutil")

    def boom():
        raise RuntimeError("no sensor")

    monkeypatch.setattr(psutil, "sensors_battery", boom)
    assert osutil.on_external_power() is True              # never block on a detection failure


def test_auto_process_setting_is_validated(tmp_path):
    path = tmp_path / "settings.json"
    config.save_settings({**config.defaults(), "auto_process": "sometimes"}, path)
    assert config.load_settings(path)[0]["auto_process"] == "plugged-in"   # invalid -> default
    config.save_settings({**config.defaults(), "auto_process": "manual"}, path)
    assert config.load_settings(path)[0]["auto_process"] == "manual"       # valid kept
