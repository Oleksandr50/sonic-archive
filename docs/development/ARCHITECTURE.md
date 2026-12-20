# 0.2.0 · ARCHITECTURE

## English

`run.py` reads instance.json and starts server/sonic.py with --installed. The primary library and books have separate indexes. Catalog decisions are applied when loading tracks. Classic and Modern share the audio element, API and queue. Receiver discovery is explicit. Never open Cast on a status read.

[Installation](../INSTALL.en.md) · [Configuration](../CONFIGURATION.en.md) · [User guide](../GUIDE.en.md)

## Polski

`run.py` czyta instance.json i uruchamia server/sonic.py z --installed. Biblioteka główna i książki mają oddzielne indeksy. Decyzje katalogowe są stosowane przy ładowaniu utworów. Classic i Modern współdzielą element audio, API i kolejkę. Wykrywanie wymaga działania użytkownika. Sam odczyt stanu nie może otwierać Cast.

[Instalacja](../INSTALL.pl.md) · [Konfiguracja](../CONFIGURATION.pl.md) · [Obsługa](../GUIDE.pl.md)

## Русский

`run.py` читает instance.json и запускает server/sonic.py с --installed. У основной библиотеки и книг разные индексы. Решения каталога применяются при загрузке треков. У Classic и Modern общие элемент audio, API и очередь. Поиск приёмников явный. Чтение статуса не должно открывать Cast.

[Установка](../INSTALL.ru.md) · [Настройка](../CONFIGURATION.ru.md) · [Использование](../GUIDE.ru.md)

## Українська

`run.py` читає instance.json і запускає server/sonic.py з --installed. Основна бібліотека й книжки мають окремі індекси. Рішення каталогу застосовуються під час завантаження треків. У Classic та Modern спільні елемент audio, API й черга. Пошук приймачів явний. Читання стану не має відкривати Cast.

[Установлення](../INSTALL.uk.md) · [Налаштування](../CONFIGURATION.uk.md) · [Користування](../GUIDE.uk.md)

`install.py → run.py → server/sonic.py → dist/index.html → dist/presentation.js + dist/app.js`

`data/ → users.json · library-index.json · books-index.json · bookmarks/ · artwork/ · archive-location.json`
