import voluptuous as vol
from homeassistant.components.media_player import MediaPlayerEntityFeature as F
from homeassistant.components import websocket_api as ws
from homeassistant.exceptions import HomeAssistantError
from .library import members, browse, sections, personal, menu
from .proxy import stream
from .client import Failure, Auth
from .const import DOMAIN

FIELDS = {
    vol.Required("server"): str,
    vol.Required("player"): str,
    vol.Required("key"): str,
    vol.Optional("kind", default="tracks"): vol.In(["albums", "playlists", "tracks"]),
    vol.Optional("append", default=False): bool,
}


def devices(s):
    return [
        p
        for p in s.opts["players"]
        if p.startswith("media_player.")
        and (state := s.hass.states.get(p))
        and state.state not in ("unknown", "unavailable")
        and state.attributes.get("supported_features", 0) & F.PLAY_MEDIA
    ]


async def play(s, data, context):
    p = data["player"]
    kind = data["kind"]
    key = data["key"]
    if p not in devices(s) or not s.last_update_success:
        raise Failure
    features = s.hass.states.get(p).attributes.get("supported_features", 0)
    queue = s.opts["queue"] == "native" and features & F.MEDIA_ENQUEUE
    if (data["append"] or kind != "tracks") and not queue:
        raise Failure
    if s.play_lock.locked():
        raise Failure
    async with s.play_lock:
        rows = (
            [s.cache.get("chapters", {})[key]] if kind=="tracks" and key.startswith("b-") and key in s.cache.get("chapters", {}) and "audiobooks" in sections(s) else
            [await s.api.get("tracks/" + key)]
            if kind == "tracks"
            else await members(s, kind, key)
        )
        if (
            not rows
            or len(rows) > 100
            or sum(t.get("duration", 0) for t in rows) > 41000
        ):
            raise Failure

        async def call(service, **kwargs):
            await s.hass.services.async_call(
                "media_player",
                service,
                {"entity_id": p, **kwargs},
                blocking=True,
                context=context,
            )

        delay = 0
        for i, t in enumerate(rows):
            url, mime = await stream(s, t, delay)
            delay += t.get("duration", 0)
            if (
                i == 0
                and not data["append"]
                and s.opts["volume"] >= 0
                and features & F.VOLUME_SET
            ):
                await call("volume_set", volume_level=s.opts["volume"] / 100)
            extra = (
                {"enqueue": "add" if i or data["append"] else "replace"}
                if queue
                else {}
            )
            await call(
                "play_media", media_content_id=url, media_content_type=mime, **extra
            )


@ws.websocket_command(
    {
        vol.Required("type"): DOMAIN + "/browse",
        vol.Optional("op"): vol.In(
            ["list", "create", "favorite", "toggle", "delete", "read", "rename"]
        ),
        vol.Optional("track", default=""): str,
        vol.Optional("name", default=""): str,
        vol.Optional("server"): str,
        vol.Optional("kind", default="tracks"): str,
        vol.Optional("key", default=""): str,
        vol.Optional("q", default=""): str,
        vol.Optional("offset", default=0): vol.All(
            int, vol.Range(min=0, max=999999999)
        ),
    }
)
@ws.async_response
async def command(hass, connection, msg):
    servers = {
        k: s
        for k, s in hass.data.get(DOMAIN, {}).items()
        if connection.user.is_admin or s.opts["shared"] and s.opts["publish"]
    }
    if "server" not in msg:
        connection.send_result(
            msg["id"],
            [
                dict(
                    id=k,
                    title=s.entry.title,
                    players=devices(s),
                    player=s.opts["player"],
                    menu=menu(s),
                    language=s.opts["language"],
                    sections=sections(s, False),
                    queue=s.opts["queue"],
                    page=s.opts["page"],
                    online=s.last_update_success,
                )
                for k, s in servers.items()
            ],
        )
        return
    try:
        s = servers[msg["server"]]
        if "op" in msg:
            result = await personal(
                s,
                connection.user.id,
                msg["op"],
                msg["key"],
                msg["track"],
                msg["name"],
                msg["offset"],
            )
            connection.send_result(msg["id"], result)
            return
        result = await browse(
            s,
            msg["kind"],
            msg["key"],
            msg["offset"],
            msg["q"],
            False,
        )
        connection.send_result(msg["id"], result)
    except (KeyError, Failure, ValueError) as err:
        if isinstance(err, Auth):
            s.entry.async_start_reauth(hass)
        connection.send_error(msg["id"], "unavailable", "Unavailable")


def register(hass):
    ws.async_register_command(hass, command)

    async def action(call):
        try:
            s = hass.data[DOMAIN][call.data["server"]]
            if call.context.user_id and not (s.opts["shared"] and s.opts["publish"]):
                user = await hass.auth.async_get_user(call.context.user_id)
                if not user or not user.is_admin:
                    raise Failure
            if call.context.user_id:
                from homeassistant.auth.permissions.const import POLICY_CONTROL

                user = await hass.auth.async_get_user(call.context.user_id)
                if not user or not user.permissions.check_entity(
                    call.data["player"], POLICY_CONTROL
                ):
                    raise Failure
            await play(s, call.data, call.context)
        except (Failure, KeyError, ValueError, HomeAssistantError) as err:
            if isinstance(err, Auth):
                s.entry.async_start_reauth(hass)
            raise HomeAssistantError(
                "Sonic Archive: unavailable or unsupported"
            ) from None

    hass.services.async_register(DOMAIN, "play", action, schema=vol.Schema(FIELDS))
