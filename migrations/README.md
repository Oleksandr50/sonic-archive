# 0.1.x → 0.2.0

## English

Private JSON, not SQL. Preserve all of data/, including users.json, sources.json, bookmarks, artwork and archive-location.json. Accounts adds missing IDs. Login-keyed favorites and playlists are copied only if the stable-ID target is absent; the old files stay. Keep primary paths; never substitute @sample. Start twice on an isolated copy and compare identifiers and counts.

Repeat §1. Sign in again, refresh Help, compare counts, playlists, artwork and history, seek in a track. On failure stop the service, preserve the new state separately, extract the backup to an empty folder and restore matching code, data, unit and overrides at the original paths. Review file moves separately. Never extract over live data. After unit changes run daemon-reload before starting.

[Installation](../docs/INSTALL.en.md) · [Configuration](../docs/CONFIGURATION.en.md) · [User guide](../docs/GUIDE.en.md)

## Polski

Prywatne pliki JSON, nie SQL. Zachowaj całe data/, w tym users.json, sources.json, zakładki, okładki i archive-location.json. Accounts dodaje brakujące ID. Ulubione i playlisty według loginu są kopiowane tylko przy braku celu według ID. Stare pliki zostają. Zachowaj ścieżki primary, nigdy @sample. Uruchom dwukrotnie na oddzielnej kopii, porównaj ID i liczby.

Powtórz §1. Zaloguj się ponownie, odśwież pomoc, porównaj liczby, playlisty, okładki i historię, przewiń utwór. Jeśli test zawiedzie, zatrzymaj usługę, zachowaj nowy stan osobno, rozpakuj kopię do pustego folderu i przywróć pasujący kod, dane, usługę i nadpisania pod dawne ścieżki. Osobno sprawdź przeniesione pliki. Nigdy nie rozpakowuj na działającą instalację. Po zmianie usługi wykonaj daemon-reload przed startem.

[Instalacja](../docs/INSTALL.pl.md) · [Konfiguracja](../docs/CONFIGURATION.pl.md) · [Obsługa](../docs/GUIDE.pl.md)

## Русский

Закрытые JSON, не SQL. Сохраните весь data/, включая users.json, sources.json, закладки, обложки и archive-location.json. Accounts добавляет отсутствующие ID. Избранное и плейлисты по логину копируются, только если файла по стабильному ID ещё нет. Старые файлы остаются. Сохраните пути primary, не подставляйте @sample. На изолированной копии выполните два запуска, сверьте ID и количества.

Повторите §1. Войдите заново, обновите справку, сверьте число треков, плейлисты, обложки и историю, проверьте перемотку. При сбое остановите службу, сохраните новое состояние отдельно, распакуйте копию в пустую папку и верните согласованный комплект кода, данных, службы и переопределений на исходные пути. Проверьте перемещения файлов отдельно. Никогда не распаковывайте поверх рабочих данных. После изменения службы выполните daemon-reload перед запуском.

[Установка](../docs/INSTALL.ru.md) · [Настройка](../docs/CONFIGURATION.ru.md) · [Использование](../docs/GUIDE.ru.md)

## Українська

Приватні JSON, не SQL. Збережіть увесь data/, зокрема users.json, sources.json, закладки, обкладинки й archive-location.json. Accounts додає відсутні ID. Обране й списки за логіном копіюються лише за відсутності файлу за сталим ID. Старі файли залишаються. Збережіть шляхи primary, не підставляйте @sample. На ізольованій копії виконайте два запуски, звірте ID та кількість.

Повторіть §1. Увійдіть знову, оновіть довідку, звірте кількість треків, списки, обкладинки й історію, перевірте перемотування. У разі збою зупиніть службу, збережіть новий стан окремо, розпакуйте копію в порожню папку й поверніть узгоджений комплект коду, даних, служби та перевизначень на початкові шляхи. Перевірте переміщення файлів окремо. Не розпаковуйте поверх робочих даних. Після зміни служби виконайте daemon-reload перед запуском.

[Установлення](../docs/INSTALL.uk.md) · [Налаштування](../docs/CONFIGURATION.uk.md) · [Користування](../docs/GUIDE.uk.md)

[JSON](../schemas/README.md)
