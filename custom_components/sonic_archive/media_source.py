from homeassistant.components.media_player import BrowseError, MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    PlayMedia,
    Unresolvable,
)
from .const import DOMAIN
from .library import browse, sections
from .client import Failure
from .proxy import stream


async def async_get_media_source(hass):
    return SonicSource(hass)


def node(path, title, children=None, picture=None, play=False):
    return BrowseMediaSource(
        domain=DOMAIN,
        identifier=path,
        title=title,
        media_class=MediaClass.TRACK if play else MediaClass.DIRECTORY,
        media_content_type=MediaType.MUSIC,
        can_play=play,
        can_expand=not play,
        thumbnail=picture,
        children=children,
    )


LABELS = {
    "en": {
        "artists": "Artists",
        "albums": "Albums",
        "genres": "Genres",
        "tracks": "Tracks",
        "playlists": "Playlists",
        "failed": "Unavailable or unsupported",
    },
    "pl": {
        "artists": "Wykonawcy",
        "albums": "Albumy",
        "genres": "Gatunki",
        "tracks": "Utwory",
        "playlists": "Playlisty",
        "failed": "Niedostępne lub nieobsługiwane",
    },
    "uk": {
        "artists": "Виконавці",
        "albums": "Альбоми",
        "genres": "Жанри",
        "tracks": "Композиції",
        "playlists": "Плейлісти",
        "failed": "Недоступно або не підтримується",
    },
    "ru": {
        "artists": "Исполнители",
        "albums": "Альбомы",
        "genres": "Жанры",
        "tracks": "Композиции",
        "playlists": "Плейлисты",
        "failed": "Недоступно или не поддерживается",
    },
}


class SonicSource(MediaSource):
    name = "Sonic Archive"

    def __init__(self, hass):
        super().__init__(DOMAIN)
        self.hass = hass

    def servers(self):
        return {
            k: s
            for k, s in self.hass.data.get(DOMAIN, {}).items()
            if s.opts["shared"] and s.opts["publish"]
        }

    async def async_browse_media(self, item):
        labels = LABELS.get(self.hass.config.language.split("-")[0], LABELS["en"])
        path = item.identifier or ""
        servers = self.servers()
        if not path:
            return node(
                None, self.name, [node(k, s.entry.title) for k, s in servers.items()]
            )
        try:
            entry, *rest = path.split("/")
            s = servers[entry]
            if not rest:
                return node(
                    entry,
                    s.entry.title,
                    [node(f"{entry}/{k}/_/0", labels[k]) for k in sections(s, True)],
                )
            kind, key, offset = rest
            data = await browse(
                s, kind, "" if key == "_" else key, int(offset), public=True
            )
            children = []
            for row in data["items"]:
                play = not data["folders"]
                sub = "play/" + row["id"] if play else kind + "/" + row["id"] + "/0"
                children.append(
                    node(
                        entry + "/" + sub,
                        row.get("title") or "—",
                        picture=row.get("thumbnail"),
                        play=play,
                    )
                )
            pos = int(offset) + len(children)
            if pos < data["total"]:
                children.append(
                    node(
                        f"{entry}/{kind}/{key}/{pos}", f"→ {pos + 1} / {data['total']}"
                    )
                )
            return node(path, labels[kind], children)
        except (KeyError, Failure, ValueError):
            raise BrowseError(labels["failed"]) from None

    async def async_resolve_media(self, item):
        try:
            entry, action, tid = item.identifier.split("/")
            s = self.servers()[entry]
            if (
                action != "play"
                or item.target_media_player
                and item.target_media_player not in s.opts["players"]
            ):
                raise ValueError
            url, mime = await stream(s, await s.api.get("tracks/" + tid))
            return PlayMedia(url, mime)
        except (Failure, KeyError, ValueError, AttributeError):
            raise Unresolvable("Unavailable") from None
