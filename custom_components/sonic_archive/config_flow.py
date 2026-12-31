from hashlib import sha256
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector as sel
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .client import Client, Auth, Denied, Version, Failure, normalize
from .const import DOMAIN, DEFAULTS, CHOICES


class Flow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return Options()

    async def async_step_zeroconf(self, discovery_info):
        import ipaddress
        try:
            ip=ipaddress.IPv4Address(str(discovery_info.host))
            if not any(ip in ipaddress.ip_network(n) for n in ('10.0.0.0/8','192.168.0.0/16','172.16.0.0/12')):
                raise ValueError
            url=normalize(f'http://{ip}:{discovery_info.port}',True)
        except (ValueError,TypeError):
            return self.async_abort(reason='invalid_discovery')
        await self.async_set_unique_id(sha256(url.encode()).hexdigest())
        self._abort_if_unique_id_configured()
        self.discovered={'name':'Sonic Archive','url':url}
        self.context['title_placeholders']={'name':url}
        return await self.async_step_user()

    async def async_step_user(self, user_input=None):
        return await self.form("user", user_input)

    async def async_step_reconfigure(self, user_input=None):
        return await self.form("reconfigure", user_input, self._get_reconfigure_entry())

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self.form("reauth_confirm", user_input, self._get_reauth_entry())

    async def form(self, step, values, entry=None):
        old = entry.data if entry else getattr(self,"discovered",{})
        errors = {}
        fields = {}
        if step != "reauth_confirm":
            for name in ("name", "url"):
                fields[vol.Required(name, default=old.get(name, ""))] = str
            fields[vol.Optional("lan", default=old.get("lan", False))] = bool
        fields[vol.Required("token")] = sel.TextSelector(
            sel.TextSelectorConfig(type=sel.TextSelectorType.PASSWORD)
        )
        fields[vol.Required("regular", default=False)] = bool
        if values is not None:
            data = {**old, **values}
            data.pop("regular", None)
            try:
                if not values.get("regular"):
                    raise PermissionError
                if not data["name"].strip():
                    raise ValueError
                try:
                    data["url"] = normalize(data["url"],data.get("lan",False))
                except ValueError:
                    normalize(data["url"],True)
                    return self.async_show_form(step_id=step,data_schema=vol.Schema(fields),errors={"base":"lan"})
                data["token"] = data["token"].strip()
                caps, status = await Client(
                    async_get_clientsession(self.hass), data["url"], data["token"], lan=data.get("lan",False)
                ).probe()
                uid = sha256(data["url"].encode()).hexdigest()
                for other in self._async_current_entries():
                    if other != entry and (
                        other.unique_id == uid
                        or other.data.get("instance") == status["instance"]
                        or getattr(
                            getattr(other, "runtime_data", None), "instance", None
                        )
                        == status["instance"]
                    ):
                        return self.async_abort(reason="already_configured")
                data.update(
                    instance=status["instance"],
                    version=caps["version"],
                    scopes=caps["scopes"],
                )
                if entry:
                    opts = dict(entry.options)
                    if data["url"] != old["url"] or data["token"] != old["token"]:
                        opts.update(shared=False, publish=False, playlists=False)
                    return self.async_update_reload_and_abort(
                        entry,
                        data=data,
                        title=data["name"],
                        unique_id=uid,
                        options=opts,
                        reason="reauth_successful"
                        if step == "reauth_confirm"
                        else "reconfigure_successful",
                    )
                await self.async_set_unique_id(uid)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=data["name"], data=data)
            except PermissionError:
                errors["base"] = "regular"
            except Auth:
                errors["base"] = "invalid_auth"
            except Denied:
                errors["base"] = "scope"
            except Version:
                errors["base"] = "version"
            except Failure:
                errors["base"] = "cannot_connect"
            except ValueError:
                errors["base"] = "invalid_url"
        return self.async_show_form(
            step_id=step, data_schema=vol.Schema(fields), errors=errors
        )


class Options(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        o = {**DEFAULTS, **self.config_entry.options}
        if o.get("language") not in CHOICES["language"]:
            o["language"] = "auto"
        errors = {}
        if user_input is not None:
            if user_input.get("menu_mode") == "custom" and not (
                user_input.get("menu_library") or user_input.get("menu_music")
            ):
                errors["base"] = "empty_menu"
            elif user_input["publish"] and not user_input["shared"]:
                errors["base"] = "private"
            elif user_input.get("player") and user_input[
                "player"
            ] not in user_input.get("players", []):
                errors["base"] = "player"
            else:
                for k in ("menu_library", "menu_music"):
                    user_input.setdefault(k, [])
                return self.async_create_entry(data=user_input)
        schema = {}
        limits = dict(
            page=(1, 200),
            poll=(10, 3600),
            playlist_poll=(30, 3600),
            connect=(1, 60),
            timeout=(2, 120),
            volume=(-1, 100),
        )
        for k, v in o.items():
            if k in ("player", "players"):
                schema[vol.Optional(k, default=v if v else vol.UNDEFINED)] = (
                    sel.EntitySelector(
                        sel.EntitySelectorConfig(
                            domain="media_player", multiple=k == "players"
                        )
                    )
                )
                continue
            if k in CHOICES:
                multi = k in ("menu_library", "menu_music")
                field = vol.Optional if multi else vol.Required
                schema[field(k, default=v)] = sel.SelectSelector(
                    sel.SelectSelectorConfig(
                        options=CHOICES[k],
                        multiple=multi,
                        translation_key=k,
                        mode=sel.SelectSelectorMode.LIST
                        if multi
                        else sel.SelectSelectorMode.DROPDOWN,
                    )
                )
                continue
            if k in limits:
                lo, hi = limits[k]
                rule = vol.All(vol.Coerce(int), vol.Range(min=lo, max=hi))
            elif k == "sort":
                rule = sel.SelectSelector(
                    sel.SelectSelectorConfig(
                        options=["title", "artist", "album"], translation_key="sort"
                    )
                )
            elif k == "queue":
                rule = sel.SelectSelector(
                    sel.SelectSelectorConfig(
                        options=["single", "native"], translation_key="queue"
                    )
                )
            else:
                rule = bool
            schema[vol.Required(k, default=v)] = rule
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(schema), errors=errors
        )
