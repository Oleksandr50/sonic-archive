# Sonic Archive v0.2.7 — Live Queue

**Matched release: Linux server 0.2.7 + Home Assistant integration 0.2.7.** Install both separately. The HA integration alone does not install or upgrade the server. Minimum tested HA Core: 2026.12.2.

- Server: Profiles → Home Assistant for revocable access, optional trusted LAN HTTP, optional discovery, API 1.1 folders and six TV effects. Separate profile permissions for network playback and library operations. Torrent hash folders are hidden, not moved.
- HA: start at any song, browse and jump within your current Sonic queue, see the active song, shuffle, repeat and control playback. Automatic transitions require player state updates. Queue does not read unrelated device queues.
- Existing users: back up the server application, data and configuration and HA before updating. Use a new directory for the server installer; it does not overwrite existing installations. Old keys do not gain new scopes. For TV, grant network playback and issue a key with visualizations. Never expose plain HTTP to the internet.
- Choose the HA integration from the repository link or install `sonic-archive-ha-0.2.7.zip` manually. The manuals ZIP is not a plugin. For manual server startup without systemd use `python3 install.py --no-service --directory "$HOME/sonic-manual" --host 127.0.0.1`, then `cd "$HOME/sonic-manual" && python3 run.py`.

[EN](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.en.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.pl.md) · [RU](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.ru.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/MARKETPLACE.uk.md)

# Sonic Archive – HA v0.2.3 — Easy Installation

[RU](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.ru.md) · [EN](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.en.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.pl.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.uk.md)

`install.py --wizard` checks the selected listener, offers local or LAN access and startup choices. First-library assistant, playback check and `ha_setup.py` for non-admin tokens.

Storage settings in Music sources: read-only by default, write or advanced mode for local disks, USB and Linux-mounted SMB/NFS. Configure import subfolders and optional local Transmission RPC. Use Profiles to grant uploads, add torrents, manage own jobs, move to trash, restore or permanently delete. Permanent deletion is off by default and affects the shared trash.

Back up before upgrading. No automatic migration of legacy managed NAS configurations. Restart Sonic after storage changes. Use a dedicated Transmission daemon; the optional helper creates a private profile and does not install or start services. Keep space for retained downloads. HA remains read-only. Physical NAS, remote RPC, system service installation and speakers are not certified by local tests.

[EN](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.en.md) · [RU](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.ru.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.pl.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.uk.md)

# Sonic Archive – HA v0.2.2

Install the server archive and the separate Home Assistant ZIP. API v1 is opt-in. Use a non-admin account, never post tokens. Existing tokens need replacement for new scopes. No changes to main, no automatic upgrade.

Read-only folders, audiobooks, chapters, favorites and listening history. Local HA lists remain separate. English, Polish, Ukrainian and Russian. Shared mode hides Sonic favorites and history. No transcoding or device queue editing. No Marketplace listing. Physical speaker compatibility and Raspberry Pi installation have not been verified for this release. The panel screenshot uses a sample library in a browser harness.

[EN](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.2/docs/HA.en.md) · [RU](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.2/docs/HA.ru.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.2/docs/HA.pl.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.2/docs/HA.uk.md)

# 0.2.1 · 2026-12-27

**English** — On a personal device, check **Trust this browser until 06:00** at sign-in to reopen the same session. In Playback devices, choose one of six HD previews per Cast display. Local and embedded artwork is detected automatically. Review online matches before saving.

**Polski** — Na własnym urządzeniu zaznacz przy logowaniu **Ufaj tej przeglądarce do 06:00**, aby wrócić do tej samej sesji. W urządzeniach odtwarzających wybierz jeden z sześciu motywów HD dla każdego ekranu Cast. Program sam wykrywa okładki z folderów i nagrań. Sprawdź propozycje z internetu przed zapisaniem.

**Русский** — На личном устройстве при входе отметьте **«Доверять этому браузеру до 06:00»**, чтобы вернуться в тот же сеанс. В разделе «Устройства воспроизведения» выберите одну из шести тем HD для каждого экрана Cast. Обложки из папок и тегов находятся автоматически. Перед сохранением проверьте результаты поиска в интернете.

**Українська** — На особистому пристрої під час входу позначте **«Довіряти цьому браузеру до 06:00»**, щоб повернутися до того самого сеансу. У розділі пристроїв відтворення виберіть одну із шести тем HD для кожного екрана Cast. Обкладинки з папок і тегів знаходяться автоматично. Перед збереженням перевірте результати пошуку в інтернеті.

---

# 0.2.0 · Changes / Zmiany / Изменения / Зміни

## English

Classic is the default. Profiles can switch to Modern and choose a full, simple or custom menu without interrupting playback. Missing metadata follows the interface language. Audiobooks use chapter bookmarks. The phone remembers the last library queue in the same browser and profile.

Choose the archive at install time or in Music sources. Assign album, folder and playlist artwork without rewriting tags. Downloads separates temporary browser files from managed imports and shared Transmission tasks. Catalog changes are shared; personal collections are not.

Cast now distinguishes a previous track’s interruption from a new load. The loading indicator, receiver volume, pause and resume follow the active output. Spectrum, light wave and winter aurora are optional on compatible Cast screens. Mobile buffering and diagnostics help with interruptions; browser background playback is not guaranteed.

[Installation](docs/INSTALL.en.md) · [Configuration](docs/CONFIGURATION.en.md) · [User guide](docs/GUIDE.en.md)

## Polski

Classic jest domyślny. W profilu można wybrać Modern oraz pełne, proste lub własne menu bez przerywania muzyki. Brakujące metadane są opisane w języku interfejsu. Audiobooki mają zakładki rozdziałów. Telefon pamięta ostatnią kolejkę biblioteki w tej samej przeglądarce i profilu.

Wybierz archiwum przy instalacji lub w źródłach muzyki. Przypisz okładki albumów, folderów i playlist bez zapisu tagów. Pobieranie rozdziela tymczasowe pliki przeglądarki, import zarządzany i wspólne zadania Transmission. Zmiany katalogu są wspólne, prywatne kolekcje nie.

Cast odróżnia przerwanie poprzedniego utworu od ładowania następnego. Wskaźnik, głośność, pauza i wznawianie dotyczą aktywnego wyjścia. Widmo, fala świetlna i zimowa zorza są opcjonalne na zgodnych ekranach Cast. Bufor i diagnostyka pomagają przy przerwach; przeglądarka nie gwarantuje odtwarzania w tle.

[Instalacja](docs/INSTALL.pl.md) · [Konfiguracja](docs/CONFIGURATION.pl.md) · [Obsługa](docs/GUIDE.pl.md)

## Русский

По умолчанию включён Classic. В профиле можно выбрать Modern и полное, простое или своё меню без остановки музыки. Подписи для пропущенных тегов меняются вместе с языком. У аудиокниг есть закладки по главам. Телефон помнит последнюю очередь библиотеки в том же браузере и профиле.

Выбирайте архив при установке или в источниках музыки. Назначайте обложки альбомам, папкам и плейлистам без изменения тегов. В загрузках разделены временные файлы браузера, управляемый импорт и общие задачи Transmission. Правки каталога общие, личные подборки — нет.

Cast различает прерывание предыдущей песни и загрузку следующей. Индикатор загрузки, громкость, пауза и продолжение связаны с активным выходом. На совместимых экранах Cast доступны спектр, световая волна и зимнее сияние. Буфер и диагностика помогают при сбоях на телефоне, но фоновое воспроизведение в браузере не гарантировано.

[Установка](docs/INSTALL.ru.md) · [Настройка](docs/CONFIGURATION.ru.md) · [Использование](docs/GUIDE.ru.md)

## Українська

Типово ввімкнено Classic. У профілі можна вибрати Modern і повне, просте або власне меню без зупинки музики. Підписи для відсутніх тегів змінюються разом із мовою. В аудіокнижках є закладки за розділами. Телефон пам’ятає останню чергу бібліотеки в тому самому браузері та профілі.

Вибирайте архів під час встановлення або в джерелах музики. Призначайте обкладинки альбомам, папкам і спискам без зміни тегів. У завантаженнях розділено тимчасові файли браузера, керований імпорт і спільні завдання Transmission. Зміни каталогу спільні, особисті добірки — ні.

Cast розрізняє переривання попередньої пісні й завантаження наступної. Індикатор завантаження, гучність, пауза й продовження пов’язані з активним виходом. На сумісних екранах Cast доступні спектр, світлова хвиля й зимове сяйво. Буфер і діагностика допомагають у разі збоїв на телефоні, але фонове відтворення в браузері не гарантовано.

[Установлення](docs/INSTALL.uk.md) · [Налаштування](docs/CONFIGURATION.uk.md) · [Користування](docs/GUIDE.uk.md)

## 0.2.0 · Engineering notes

- Replace duplicate 0.1.1 help with four offline guides generated from Markdown. Verify the bundled pages and archive inventory.
- Document separate installed and Beta data, managed storage, rollback and opt-in integrations.
- Release idle network outputs. Stop and pause no longer cause background receiver launches.
- Localize catalog decisions and status messages across four languages.
- Preserve primary-source identifiers during installed upgrades. Package both design thumbnails.

- Downloads: one destination, file/folder or torrent panels, local playback without uploading, mobile queue cards and confirmed removal without deleting data.
- Explain duplicate jobs, tracker and storage failures. Prepare nested folders on start/retry, skip hidden metadata and import verified completed audio despite tracker warnings.

- Support an opt-in Unix socket broker for reversible NAS trash, sibling books and shared downloads, without global Transmission changes.
- Add a separate folder-only audiobook catalog, per-profile bookmarks and a configurable menu entry.
- Remember output-specific queues and offsets. Returning to an idle output does not start playback automatically.
- Restore Downloads UI, add music/book routing, admin browser imports and opt-in reversible music trash. External writes stay disabled by default.

- Persist queue modes separately for phone and receivers. Retain all tracks on selection, shuffle without replacement, handle Cast FINISHED and Arylic position reset.
- Mirror native media volume where supported; keep native mobile playback.

- Hide NAS torrent wrappers from folder captions, tree, queue and search. Keep paths in Properties.
- Save independent album and folder grid/list choices per profile. Restore admin review, reversible catalog labels, merge/keep, joint credits and manual release IDs. Catalog operations do not write to audio files.

- Leave phone Play/Pause to native media controls. Request playback audio mode where supported, keep metadata stable, and resume the same track once after a reported system interruption. Preserve deliberate pauses.

- Restore native phone audio; separate source-based stereo/spectrum metering from local and network playback.
- Direct music folders, optional tree with recursive Play, NAS-only library, admin-only refresh of the private read-only index.

- Personalization per account: Full, Simple and Custom menu, protected Profiles, server-side role checks.
- Classic and Modern with live local metering, responsive transport, server-side choice and uninterrupted switching.
- Typed missing metadata, v3 index hydration and dynamic localized playback labels including Media Session.
- Fixed duplicated language names. Added full read-only NAS support, audio quality badges and opt-in LAN playback on saved Cast and Arylic devices. Read-only mode does not write to the music share.

### Archive, artwork and Cast screens

- Choose an existing local, USB or system-mounted SMB/NFS folder on install or after setup.
- Assign private playlist and shared album/folder artwork independently of music files.
- Optional, audio-reactive visualizations for Cast displays; ordinary audio remains the default.
