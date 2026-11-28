"""No account identifier (phone number, e-mail) reaches InPost/Pocztex entity state.

Loads entity.py with the few Home Assistant names it imports stubbed out, so the
attribute builders run without the HA runtime. Covers the hacs/default review of
2026-11-22: udostepniona_do in do_odbioru[], od in udostepnione[] via
configured_aliases(), and the Pocztex device name and entry title.
"""
import importlib.util
import sys
import types
from pathlib import Path

_COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "shipment_tracking"
_PKG = "shipment_tracking_entity_stub"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"{_PKG}.{name}", _COMPONENT / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _stub(name, **attrs):
    mod = sys.modules.get(name) or types.ModuleType(name)
    for k, v in attrs.items():
        setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


class _CoordinatorEntity:
    def __class_getitem__(cls, item):
        return cls


_saved = {k: sys.modules.get(k) for k in (
    "homeassistant", "homeassistant.helpers", "homeassistant.helpers.device_registry",
    "homeassistant.helpers.update_coordinator")}
_stub("homeassistant")
_stub("homeassistant.helpers")
_stub("homeassistant.helpers.device_registry", DeviceInfo=dict)
_stub("homeassistant.helpers.update_coordinator", CoordinatorEntity=_CoordinatorEntity)
_pkg = types.ModuleType(_PKG)
_pkg.__path__ = [str(_COMPONENT)]
sys.modules[_PKG] = _pkg
_load("const")
_stub(f"{_PKG}.coordinator", InPostCoordinator=object)
share = _load("share")
entity = _load("entity")
# Leave sys.modules as found, so other test modules that stub HA see their own.
for _k, _v in _saved.items():
    if _v is None:
        sys.modules.pop(_k, None)
    else:
        sys.modules[_k] = _v


def _group(shared_to):
    rep = {"shipment": "111", "status": "READY_TO_PICKUP", "shared_to": shared_to}
    return {"rep": rep, "members": [rep], "count": 1}


def test_ready_attrs_masks_a_number_in_udostepniona_do():
    rows = entity.ready_attrs([_group([{"name": "555000002"}, {"name": "Peer B"}])])
    assert rows[0]["udostepniona_do"] == ["…002", "Peer B"]


class _Entry:
    def __init__(self, entry_id, data):
        self.entry_id = entry_id
        self.data = data
        self.disabled_by = None
        self.source = "user"


class _Hass:
    def __init__(self, entries):
        self.config_entries = types.SimpleNamespace(async_entries=lambda domain: list(entries))


def test_configured_aliases_mask_an_alias_that_is_the_number():
    hass = _Hass([
        _Entry("a", {"carrier": "inpost", "phone": "555000011", "alias": "555000011"}),
        _Entry("b", {"carrier": "inpost", "phone": "555000012", "alias": "+48 555 000 012"}),
        _Entry("c", {"carrier": "inpost", "phone": "555000013", "alias": "Peer C"}),
    ])
    aliases = share.configured_aliases(hass)
    assert aliases == {"555000011": "…011", "555000012": "…012", "555000013": "Peer C"}
    parcel = {"owner_phone": "555000011", "ownership": "FRIEND"}
    assert share.owner_label(parcel, [], aliases) == "…011"


def test_pocztex_title_never_shows_the_email():
    assert share.pocztex_title({"email": "jan@example.com", "alias": "jan@example.com"}) == "Pocztex"
    assert share.pocztex_title({"email": "jan@example.com", "alias": ""}) == "Pocztex"
    assert share.pocztex_title({"email": "jan@example.com"}) == "Pocztex"
    assert share.pocztex_title({"email": "jan@example.com", "alias": "Dom"}) == "Pocztex — Dom"


def test_display_alias_rejects_an_email():
    assert share.display_alias({"alias": "jan@example.com", "phone": "555000011"}, "DPD") == "…011"
    assert share.display_alias({"alias": "jan@example.com"}, "DHL") == "DHL"


def test_pocztex_sources_never_fall_back_to_the_email():
    flow = (_COMPONENT / "config_flow.py").read_text()
    sensor = (_COMPONENT / "sensor_pocztex.py").read_text()
    assert "self._alias or self._email" not in flow
    assert "or email" not in sensor
