"""Config-flow mixins for Orlen Paczka and Allegro One."""
from __future__ import annotations

import uuid
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlowResult

from .api_gls import CARRIER_GLS
from .carriers_orlen_allegro import CARRIER_ALLEGRO_ONE, CARRIER_ORLEN
from .const import CONF_ALIAS, CONF_CARRIER


class OrlenAllegroOneFlowMixin:
    """Mixin providing Orlen Paczka + Allegro One config steps.

    Mixed into ShipmentConfigFlow. Expects ``self._alias`` and HA ConfigFlow APIs.
    """

    async def async_step_orlen(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Alias only — public track-by-number, no credentials."""
        if user_input is not None:
            self._alias = (user_input.get(CONF_ALIAS) or "").strip() or "Orlen Paczka"
            uid = f"orlen_{uuid.uuid4().hex[:12]}"
            await self.async_set_unique_id(uid)
            return self.async_create_entry(
                title=f"Orlen Paczka — {self._alias}",
                data={
                    CONF_CARRIER: CARRIER_ORLEN,
                    CONF_ALIAS: self._alias,
                },
            )

        return self.async_show_form(
            step_id="orlen",
            data_schema=vol.Schema(
                {vol.Optional(CONF_ALIAS, default=self._alias or "Orlen Paczka"): str}
            ),
        )

    async def async_step_allegro_one(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return await self._public_tracking_entry(CARRIER_ALLEGRO_ONE, "Allegro One", user_input)

    async def async_step_gls(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return await self._public_tracking_entry(CARRIER_GLS, "GLS Poland", user_input)

    async def _public_tracking_entry(self, carrier, label, user_input):
        if user_input is not None:
            self._alias = (user_input.get(CONF_ALIAS) or "").strip() or label
            await self.async_set_unique_id(f"{carrier}_{uuid.uuid4().hex[:12]}")
            return self.async_create_entry(
                title=f"{label} — {self._alias}",
                data={CONF_CARRIER: carrier, CONF_ALIAS: self._alias},
            )
        return self.async_show_form(
            step_id=carrier,
            data_schema=vol.Schema({vol.Optional(CONF_ALIAS, default=self._alias or label): str}),
        )
