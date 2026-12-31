import voluptuous as vol
from homeassistant.components.media_player import MediaPlayerEntityFeature as F
from homeassistant.components import websocket_api as ws
from homeassistant.exceptions import HomeAssistantError
from .library import members, browse, sections, personal, menu
from .proxy import stream, video_link
from .library import folder_tracks
import asyncio, time, random, secrets
from homeassistant.helpers.event import async_track_state_change_event
from .client import Failure, Auth
from .const import DOMAIN

FIELDS = {
    vol.Required("server"): str,
    vol.Required("player"): str,
    vol.Required("key"): str,
    vol.Optional("kind", default="tracks"): vol.In(
        [
            "albums",
            "playlists",
            "tracks",
            "folders",
            "artists",
            "genres",
            "favorites",
            "sonic_likes",
            "history",
            "audiobooks",
            "queue",
        ]
    ),
    vol.Optional("start"): str,
    vol.Optional("search", default=""): vol.Length(max=128),
    vol.Optional("append", default=False): bool,
    vol.Optional("recursive", default=False): bool,
    vol.Optional("tv", default=""): str,
    vol.Optional("effect", default=""): str,
    vol.Optional("rotate", default=False): bool,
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


async def collection_rows(s, data, user):
    kind, key = data["kind"], data["key"]
    if kind == "folders":
        return await folder_tracks(s, key, data.get("recursive", False))
    local = kind == "favorites" or (kind == "playlists" and key.startswith("ha:"))
    if (
        not local
        and kind not in ("history", "sonic_likes", "audiobooks")
        and not (kind == "tracks" and data.get("search"))
    ):
        return await members(s, kind, key)
    rows = []
    while True:
        if local:
            page = await personal(
                s,
                user,
                "read",
                key="favorites" if kind == "favorites" else key[3:],
                offset=len(rows),
                queue=True,
            )
        else:
            page = await browse(
                s, kind, key, len(rows), data.get("search", ""), queue=True
            )
        if page["folders"] or page["total"] > 20000:
            raise Failure
        rows.extend(page["items"])
        if len(rows) >= page["total"]:
            return rows
        if not page["items"]:
            raise Failure


async def play(s, data, context):
    p = data["player"]
    kind = data["kind"]
    key = data["key"]
    if p not in devices(s) or not s.last_update_success:
        raise Failure
    if kind == "queue":
        x = s.sessions.get(p)
        if not x or x.context.user_id != context.user_id or data.get("append"):
            raise Failure
        return await x.jump(key)
    features = s.hass.states.get(p).attributes.get("supported_features", 0)
    queue = s.opts["queue"] == "native" and features & F.MEDIA_ENQUEUE
    tv = data.get("tv", "")
    if tv and (
        tv not in devices(s)
        or data.get("effect") not in s.caps.get("visualizations", [])
    ):
        raise Failure
    if (
        "start" in data
        or kind == "folders"
        or tv
        or (s.opts["queue"] != "native" and kind != "tracks")
    ):
        if data["append"] or s.play_lock.locked():
            raise Failure
        async with s.play_lock:
            if "start" in data or kind != "tracks":
                rows = await collection_rows(s, data, context.user_id)
            else:
                rows = [await s.api.get("tracks/" + key)]
            if not rows:
                raise Failure
            await start_session(s, data, context, rows)
        return
    if (data["append"] or kind != "tracks") and not queue:
        raise Failure
    if s.play_lock.locked():
        raise Failure
    async with s.play_lock:
        rows = (
            [s.cache.get("chapters", {})[key]]
            if kind == "tracks"
            and key.startswith("b-")
            and key in s.cache.get("chapters", {})
            and "audiobooks" in sections(s)
            else [await s.api.get("tracks/" + key)]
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

        if p in getattr(s, "sessions", {}):
            if s.sessions[p].context.user_id != context.user_id:
                raise Failure
            previous = s.sessions[p]
            if data["append"]:
                async with previous.lock:
                    if not previous.live() or len(previous.rows) + len(rows) > 20000:
                        raise Failure
                    previous.rows.extend(rows)
                    previous.original.extend(rows)
                return
            if previous.tv:
                await previous.stop_video()
            previous.close()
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


def queue_page(s, player, user, offset):
    x = s.sessions.get(player)
    if not x or not user or x.context.user_id != user:
        return dict(items=[], total=0, index=-1, offset=0, revision="")
    items = [
        {k: t.get(k) for k in ("id", "title", "artist", "album", "duration")}
        for t in x.rows[offset : offset + s.opts["page"]]
    ]
    return dict(
        items=items,
        total=len(x.rows),
        index=x.index,
        offset=offset,
        revision=x.revision,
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
    if msg.get("kind") == "sessions" and "server" in msg:
        s = servers.get(msg["server"])
        if not s:
            connection.send_error(msg["id"], "unavailable", "Unavailable")
            return
        connection.send_result(
            msg["id"],
            {
                p: dict(
                    index=x.index + 1,
                    track=x.rows[x.index]["id"],
                    revision=x.revision,
                    shuffle=x.shuffle,
                    repeat=x.repeat,
                    position=x.position(),
                    duration=x.duration,
                    running=x.running,
                    total=len(x.rows),
                    title=x.rows[x.index].get("title", ""),
                    tv=x.tv,
                    effect=x.effects[x.index % len(x.effects)] if x.tv else "",
                )
                for p, x in s.sessions.items()
                if x.context.user_id == connection.user.id
            },
        )
        return
    if "server" not in msg:
        connection.send_result(
            msg["id"],
            [
                dict(
                    id=k,
                    title=s.entry.title,
                    players=devices(s),
                    effects=s.caps.get("visualizations", []),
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
        if msg.get("kind") == "queue":
            connection.send_result(
                msg["id"], queue_page(s, msg["key"], connection.user.id, msg["offset"])
            )
            return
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
                if call.data.get("tv") and not user.permissions.check_entity(
                    call.data["tv"], POLICY_CONTROL
                ):
                    raise Failure
            if call.service == "sequence":
                session = s.sessions.get(call.data["player"])
                if not session or session.context.user_id != call.context.user_id:
                    raise Failure
                await session.control(call.data["command"])
            else:
                await play(s, call.data, call.context)
        except (Failure, KeyError, ValueError, HomeAssistantError) as err:
            if isinstance(err, Auth):
                s.entry.async_start_reauth(hass)
            raise HomeAssistantError(
                "Sonic Archive: unavailable or unsupported"
            ) from None

    hass.services.async_register(DOMAIN, "play", action, schema=vol.Schema(FIELDS))
    hass.services.async_register(
        DOMAIN,
        "sequence",
        action,
        schema=vol.Schema(
            {
                vol.Required("server"): str,
                vol.Required("player"): str,
                vol.Required("command"): vol.In(
                    ["next", "prev", "stop", "video_off", "shuffle", "repeat"]
                ),
            }
        ),
    )


class Session:
    def __init__(self, s, data, context, rows):
        self.s, self.context, self.rows = s, context, rows
        self.player = data["player"]
        self.tv = data.get("tv", "")
        self.revision = secrets.token_hex(8)
        self.original = list(rows)
        self.shuffle = False
        self.repeat = "off"
        self.running = False
        self.frozen = 0
        self.index = next(
            (i for i, t in enumerate(rows) if t.get("id") == data.get("start")), 0
        )
        if data.get("start") and rows[self.index]["id"] != data["start"]:
            raise Failure
        self.url = self.video = ""
        self.seen = False
        self.lock = asyncio.Lock()
        self.unsubscribe = None
        self.timer = None
        modes = s.caps.get("visualizations", [])
        self.effects = []
        if self.tv:
            i = modes.index(data["effect"])
            self.effects = (modes[i:] + modes[:i]) if data.get("rotate") else [modes[i]]

    @property
    def duration(self):
        return float(self.rows[self.index].get("duration") or 0)

    def position(self):
        value = max(0, time.monotonic() - self.start) if self.running else self.frozen
        return min(value, self.duration) if self.duration else value

    def live(self):
        return self.s.sessions.get(self.player) is self

    def revoke(self, url):
        if "?t=" in url:
            self.s.tickets.pop(url.split("?t=")[-1], None)

    def close(self):
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.live():
            self.s.sessions.pop(self.player, None)
        self.revoke(self.video)
        self.revoke(self.url)

    async def send(self, p, service, **kw):
        if not self.live() or p not in devices(self.s):
            raise Failure
        await self.s.hass.services.async_call(
            "media_player",
            service,
            dict(entity_id=p, **kw),
            blocking=True,
            context=self.context,
        )

    async def visual(self, pos=0):
        if self.video:
            self.revoke(self.video)
            await asyncio.sleep(0.8)
        self.video = video_link(
            self.s,
            self.rows[self.index],
            self.effects[self.index % len(self.effects)],
            self.tv == self.player,
            pos,
        )
        if self.tv == self.player:
            self.url = self.video
        await self.send(
            self.tv,
            "play_media",
            media_content_id=self.video,
            media_content_type="video/mp4",
        )

    async def load(self):
        row = self.rows[self.index]
        self.running = False
        self.frozen = 0
        self.seen = False
        self.revoke(self.url)
        self.url = ""
        self.arm(90)
        if self.tv == self.player:
            await self.visual()
            return
        self.url, mime = await stream(self.s, row)
        await self.send(
            self.player,
            "play_media",
            media_content_id=self.url,
            media_content_type=mime,
        )
        if self.tv:
            await self.visual()

    def arm(self, seconds):
        if self.timer:
            self.timer.cancel()
        self.timer = asyncio.get_running_loop().call_later(seconds, self.close)

    async def stop_video(self):
        if not self.video:
            return
        self.revoke(self.video)
        state = self.s.hass.states.get(self.tv)
        if (
            state
            and state.attributes.get("media_content_id") == self.video
            and state.attributes.get("supported_features", 0) & F.STOP
        ):
            await self.send(self.tv, "media_stop")
        self.video = ""

    async def jump(self, key):
        async with self.lock:
            revision, _, index = key.partition(":")
            if (
                not self.live()
                or revision != self.revision
                or not index.isdecimal()
                or len(index) > 6
                or int(index) >= len(self.rows)
            ):
                raise Failure
            self.index = int(index)
            await self.load()

    async def control(self, cmd):
        async with self.lock:
            if not self.live():
                raise Failure
            if cmd == "shuffle":
                current = self.rows[self.index]
                self.revision = secrets.token_hex(8)
                self.shuffle = not self.shuffle
                if self.shuffle:
                    rest = self.rows[: self.index] + self.rows[self.index + 1 :]
                    random.shuffle(rest)
                    self.rows = [current] + rest
                    self.index = 0
                else:
                    self.rows = list(self.original)
                    self.index = next(
                        i for i, r in enumerate(self.rows) if r is current
                    )
            elif cmd == "repeat":
                self.repeat = {"off": "all", "all": "one", "one": "off"}[self.repeat]
            elif cmd == "stop":
                try:
                    if self.tv != self.player:
                        await self.stop_video()
                    await self.send(self.player, "media_stop")
                finally:
                    self.close()
            elif cmd == "video_off":
                if self.tv == self.player:
                    await self.stop_video()
                    self.tv = ""
                    await self.load()
                else:
                    await self.stop_video()
                    self.tv = ""
            else:
                i = self.index + (1 if cmd == "next" else -1)
                if self.repeat == "all":
                    i %= len(self.rows)
                if not 0 <= i < len(self.rows):
                    raise Failure
                self.index = i
                await self.load()

    async def changed(self, event):
        old = event.data.get("old_state")
        new = event.data.get("new_state")
        async with self.lock:
            if not self.live():
                return
            try:
                if not new or new.state in ("off", "unavailable", "unknown"):
                    self.close()
                    return
                attr = new.attributes
                media = attr.get("media_content_id")
                if new.state == "playing":
                    if media and media != self.url:
                        if self.seen:
                            self.close()
                        return
                    if not self.seen and not media and old and old.state == "playing":
                        return
                    pos = float(attr.get("media_position") or self.frozen)
                    now = time.monotonic()
                    jump = self.seen and (
                        "media_position" in attr
                        and old
                        and old.attributes.get("media_position") != pos
                        and abs(pos - (now - self.start)) > 3
                    )
                    resume = self.seen and old and old.state == "paused"
                    if not self.seen or jump or resume:
                        self.start = now - pos
                    self.running = True
                    self.seen = True
                    self.arm(43200)
                    if self.tv and self.tv != self.player and (jump or resume):
                        await self.visual(pos)
                elif self.seen and new.state == "paused":
                    self.frozen = self.position()
                    self.running = False
                    if self.tv and self.tv != self.player:
                        await self.stop_video()
                elif self.seen and new.state == "idle":
                    duration = float(self.rows[self.index].get("duration") or 0)
                    elapsed = time.monotonic() - self.start
                    ended = (
                        old
                        and self.running
                        and old.state in ("playing", "buffering")
                        and old.attributes.get("media_content_id")
                        in (None, "", self.url)
                        and duration > 0
                        and duration - min(4, duration * 0.10)
                        <= elapsed
                        <= duration + 60
                    )
                    self.seen = False
                    if ended and (
                        self.repeat != "off" or self.index + 1 < len(self.rows)
                    ):
                        if self.repeat != "one":
                            self.index = (self.index + 1) % len(self.rows)
                        await self.load()
                    else:
                        if self.tv and self.tv != self.player:
                            await self.stop_video()
                        self.close()
            except (Failure, HomeAssistantError, ValueError, TypeError, KeyError):
                self.close()


async def start_session(s, data, context, rows):
    p = data["player"]
    tv = data.get("tv", "")
    if tv and any(item.player != p and item.tv for item in s.sessions.values()):
        raise Failure
    if any(
        item.player != p and (item.tv == p or item.player == tv)
        for item in s.sessions.values()
    ):
        raise Failure
    session = Session(s, data, context, rows)
    if p in s.sessions:
        prev = s.sessions[p]
        if prev.context.user_id != context.user_id:
            raise Failure
        if prev.tv:
            await prev.stop_video()
        prev.close()
    s.sessions[p] = session
    session.unsubscribe = async_track_state_change_event(s.hass, [p], session.changed)
    try:
        async with session.lock:
            volume = s.opts.get("volume", -1)
            if (
                volume >= 0
                and s.hass.states.get(p).attributes.get("supported_features", 0)
                & F.VOLUME_SET
            ):
                await session.send(p, "volume_set", volume_level=volume / 100)
            await session.load()
    except BaseException:
        session.close()
        raise
