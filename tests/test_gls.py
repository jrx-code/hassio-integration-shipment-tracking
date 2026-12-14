"""Public GLS lookup uses only the status for the requested parcel."""
import importlib.util
from pathlib import Path

import pytest

_path = Path(__file__).resolve().parents[1] / "custom_components/shipment_tracking/api_gls.py"
_spec = importlib.util.spec_from_file_location("api_gls", _path)
_gls = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_gls)


def test_progress_response_keeps_original_number():
    status = {"tuNo": "short", "progressBar": {"statusInfo": "INDELIVERY", "statusText": "W dor&#281;czeniu"}}
    p = _gls.parse_tracking("original", {"tuStatus": [status]})
    assert p == {"number": "original", "canonical": "handed_out_for_delivery",
                 "status": "W doręczeniu", "active": True}
    status["progressBar"]["statusInfo"] = "DELIVERED"
    assert _gls.parse_tracking("original", {"tuStatus": [status]})["active"] is False
    status["progressBar"]["statusInfo"] = "NEW_STATUS"
    assert _gls.parse_tracking("original", {"tuStatus": [status]})["canonical"] == "unknown"


def test_invalid_response_differs_from_no_match():
    assert _gls.parse_tracking("unknown", {"tuStatus": []}) is None
    assert _gls.parse_tracking("unknown", {"lastError": "E206"}) is None
    for payload in (None, [], {}, {"tuStatus": [{}]}, {"tuStatus": [1, 2]}):
        with pytest.raises(_gls.GlsError):
            _gls.parse_tracking("unknown", payload)
