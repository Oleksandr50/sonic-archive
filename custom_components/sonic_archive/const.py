DOMAIN = "sonic_archive"
LIBRARY = ["home", "albums", "artists", "genres", "tracks", "folders", "audiobooks"]
MUSIC = ["queue", "playlists", "favorites", "sonic_likes", "history"]
CHOICES = {
    "menu_mode": ["full", "simple", "custom"],
    "menu_library": LIBRARY,
    "menu_music": MUSIC,
    "language": ["auto", "en", "pl", "uk", "ru"],
}
DEFAULTS = dict(
    menu_mode="full",
    menu_library=LIBRARY,
    menu_music=MUSIC,
    language="auto",
    publish=False,
    shared=False,
    playlists=False,
    artists=True,
    albums=True,
    genres=True,
    covers=True,
    cache=True,
    panel=True,
    players=[],
    player="",
    page=50,
    poll=30,
    playlist_poll=60,
    connect=5,
    timeout=15,
    volume=-1,
    sort="title",
    queue="single",
    diagnostic=False,
)
