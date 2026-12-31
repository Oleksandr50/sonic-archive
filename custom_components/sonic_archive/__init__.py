from datetime import timedelta
import logging, asyncio
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.exceptions import ConfigEntryAuthFailed
from .client import Client, Auth, Failure
from .const import DOMAIN, DEFAULTS
from homeassistant.helpers import config_validation as cv

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


class Server(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        self.opts = o = {**DEFAULTS, **entry.options}
        from homeassistant.helpers.storage import Store

        self.store = Store(hass, 1, f"{DOMAIN}.personal.{entry.entry_id}", private=True)
        self.personal_lock = asyncio.Lock()
        self.entry = entry
        super().__init__(
            hass,
            logging.getLogger(__name__),
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(seconds=o["poll"]),
        )
        self.api = Client(
            async_get_clientsession(hass),
            entry.data["url"],
            entry.data["token"],
            o["connect"],
            o["timeout"],
            lan=entry.data.get("lan", False),
        )
        self.play_lock = asyncio.Lock()
        self.tickets = {}
        self.sessions = {}
        self.cache = {}
        self.lock = asyncio.Lock()
        self.active = set()
        self.instance = None
        self.caps = {}

    async def _async_update_data(self):
        try:
            caps, status = await self.api.probe()
        except Auth:
            self.tickets.clear()
            self.cache.clear()
            raise ConfigEntryAuthFailed from None
        except Failure:
            self.cache.clear()
            raise UpdateFailed("Sonic unavailable") from None
        if (
            self.data is None
            or self.instance != status["instance"]
            or self.data["revision"] != status["revision"]
            or caps != self.caps
        ):
            self.cache.clear()
        self.caps = caps
        self.instance = status["instance"]
        if self.opts["diagnostic"]:
            logging.getLogger(__name__).debug("Indexed tracks: %d", status["count"])
        return status


async def async_setup(hass, config):
    from .players import register
    from .proxy import Relay
    from homeassistant.components.http import StaticPathConfig
    from pathlib import Path

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/sonic-archive-static", str(Path(__file__).parent / "www"), False
            )
        ]
    )
    register(hass)
    hass.http.register_view(Relay())
    return True


JS = "/sonic-archive-static/sonic.js?v=0.2.7"


async def panels(hass):
    from homeassistant.components import frontend, panel_custom

    entries = hass.data.get(DOMAIN, {})
    if entries:
        frontend.add_extra_js_url(hass, JS)
    else:
        frontend.remove_extra_js_url(hass, JS)
    show = any(s.opts["panel"] for s in entries.values())
    flag = DOMAIN + "_panel"
    if show and not hass.data.get(flag):
        await panel_custom.async_register_panel(
            hass,
            "sonic-archive",
            "sonic-library",
            "Sonic Archive",
            "mdi:album",
            module_url=JS,
            embed_iframe=False,
            trust_external=True,
        )
        hass.data[flag] = True
    elif not show and hass.data.pop(flag, False):
        frontend.async_remove_panel(hass, "sonic-archive")


async def reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass, entry):
    server = Server(hass, entry)
    await server.async_config_entry_first_refresh()
    entry.runtime_data = server
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = server
    entry.async_on_unload(entry.add_update_listener(reload_entry))
    await hass.config_entries.async_forward_entry_setups(
        entry, ["sensor", "binary_sensor"]
    )
    await panels(hass)
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(
        entry, ["sensor", "binary_sensor"]
    ):
        return False
    server = hass.data[DOMAIN].pop(entry.entry_id)
    for session in list(server.sessions.values()):
        session.close()
    server.tickets.clear()
    for task in list(server.active):
        task.cancel()
    await panels(hass)
    return True
