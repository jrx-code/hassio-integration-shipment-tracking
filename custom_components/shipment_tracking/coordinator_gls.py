"""Poll the configured GLS Poland tracking numbers."""
import logging
from datetime import timedelta

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api_gls import GlsError, track_gls
from .const import CONF_SCAN_INTERVAL, CONF_TRACKING_NUMBERS, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class GlsCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass, entry):
        interval = entry.options.get(CONF_SCAN_INTERVAL)
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_gls_{entry.entry_id}",
                         update_interval=timedelta(minutes=int(interval)) if interval else DEFAULT_SCAN_INTERVAL)
        self.entry = entry

    def _fetch(self, previous: dict) -> dict:
        active, delivered = [], []
        cached = {p["number"]: p for key in ("active", "delivered") for p in previous.get(key, [])}
        errors, successful = 0, 0
        for number in dict.fromkeys(self.entry.options.get(CONF_TRACKING_NUMBERS, [])):
            try:
                parcel = track_gls(number)
                successful += 1
            except GlsError as err:
                errors += 1
                last_error = err
                parcel = cached.get(number)
            if parcel:
                (active if parcel["active"] else delivered).append(parcel)
        if errors and not successful:
            raise last_error
        return {"active": active, "delivered": delivered, "failed_lookups": errors,
                "counts": {"active": len(active), "delivered": len(delivered)}}

    async def _async_update_data(self) -> dict:
        try:
            return await self.hass.async_add_executor_job(self._fetch, self.data or {})
        except GlsError as err:
            raise UpdateFailed(str(err)) from err
