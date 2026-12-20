# 0.2.0 · DATABASE MIGRATION

## English

Private JSON, not SQL. Preserve all of data/, including users.json, sources.json, bookmarks, artwork and archive-location.json. Accounts adds missing IDs. Login-keyed favorites and playlists are copied only if the stable-ID target is absent; the old files stay. Keep primary paths; never substitute @sample. Start twice on an isolated copy and compare identifiers and counts.

[Installation](../INSTALL.en.md) · [Configuration](../CONFIGURATION.en.md) · [User guide](../GUIDE.en.md)

## Polski

Prywatne pliki JSON, nie SQL. Zachowaj całe data/, w tym users.json, sources.json, zakładki, okładki i archive-location.json. Accounts dodaje brakujące ID. Ulubione i playlisty według loginu są kopiowane tylko przy braku celu według ID. Stare pliki zostają. Zachowaj ścieżki primary, nigdy @sample. Uruchom dwukrotnie na oddzielnej kopii, porównaj ID i liczby.

[Instalacja](../INSTALL.pl.md) · [Konfiguracja](../CONFIGURATION.pl.md) · [Obsługa](../GUIDE.pl.md)

## Русский

Закрытые JSON, не SQL. Сохраните весь data/, включая users.json, sources.json, закладки, обложки и archive-location.json. Accounts добавляет отсутствующие ID. Избранное и плейлисты по логину копируются, только если файла по стабильному ID ещё нет. Старые файлы остаются. Сохраните пути primary, не подставляйте @sample. На изолированной копии выполните два запуска, сверьте ID и количества.

[Установка](../INSTALL.ru.md) · [Настройка](../CONFIGURATION.ru.md) · [Использование](../GUIDE.ru.md)

## Українська

Приватні JSON, не SQL. Збережіть увесь data/, зокрема users.json, sources.json, закладки, обкладинки й archive-location.json. Accounts додає відсутні ID. Обране й списки за логіном копіюються лише за відсутності файлу за сталим ID. Старі файли залишаються. Збережіть шляхи primary, не підставляйте @sample. На ізольованій копії виконайте два запуски, звірте ID та кількість.

[Установлення](../INSTALL.uk.md) · [Налаштування](../CONFIGURATION.uk.md) · [Користування](../GUIDE.uk.md)

[JSON](../../schemas/README.md) · [0.1.x → 0.2.0](../../migrations/README.md)
