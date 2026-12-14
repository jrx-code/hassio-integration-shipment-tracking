"""Public GLS Poland tracking by the parcel number entered by the operator."""
from __future__ import annotations

import html
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

CARRIER_GLS = "gls"
TRACK_URL = "https://gls-group.com/app/service/open/rest/PL/pl/rstt029"


class GlsError(Exception):
    """The GLS tracking service could not provide a usable response."""


def parse_tracking(number: str, payload: object) -> dict | None:
    if isinstance(payload, dict) and payload.get("lastError") == "E206":
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("tuStatus"), list):
        raise GlsError("GLS returned an invalid tracking response")
    matches = payload["tuStatus"]
    if not matches:
        return None
    if len(matches) != 1 or not isinstance(matches[0], dict):
        raise GlsError("GLS did not return a single parcel")
    bar = matches[0].get("progressBar")
    if not isinstance(bar, dict) or not isinstance(bar.get("statusInfo"), str) or not bar["statusInfo"].strip():
        raise GlsError("GLS returned no tracking status")
    code = bar["statusInfo"].strip().upper()
    label = bar.get("statusText")
    bucket = {
        "PREADVICE": "created",
        "INTRANSIT": "in_transport",
        "INWAREHOUSE": "in_transport",
        "INDELIVERY": "handed_out_for_delivery",
        "DELIVERED": "delivered",
    }.get(code, "unknown")
    return {
        "number": number,
        "status": html.unescape(label) if isinstance(label, str) and label else code,
        "canonical": bucket,
        "active": bucket != "delivered",
    }


def track_gls(number: str) -> dict | None:
    query = urlencode({"match": number, "type": "", "caller": "witt002"})
    request = Request(f"{TRACK_URL}?{query}", headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=15) as response:
            payload = json.load(response)
    except HTTPError as err:
        if err.code == 404:
            try:
                error = json.load(err)
            except (ValueError, OSError):
                error = {}
            if isinstance(error, dict) and error.get("lastError") == "E206":
                return None
        raise GlsError(f"GLS tracking returned HTTP {err.code}") from err
    except (URLError, OSError, ValueError) as err:
        raise GlsError("Could not read the GLS tracking response") from err
    return parse_tracking(number, payload)
