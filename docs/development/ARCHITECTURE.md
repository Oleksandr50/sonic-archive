# 0.2.1 · ARCHITECTURE

## English

On a personal device, check **Trust this browser until 06:00** at sign-in to reopen the same session. In Playback devices, choose one of six HD previews per Cast display. Local and embedded artwork is detected automatically. Review online matches before saving.

Local scanning runs after indexing. Manual choices in `data/artwork/choices.json` take priority over folder images and embedded art. Only an explicit administrator request starts online lookup.

`run.py` reads instance.json and starts server/sonic.py with --installed. The primary library and books have separate indexes. Catalog decisions are applied when loading tracks. Classic and Modern share the audio element, API and queue. Receiver discovery is explicit. Never open Cast on a status read.

[Installation](../INSTALL.en.md) · [Configuration](../CONFIGURATION.en.md) · [User guide](../GUIDE.en.md)

## Polski

Na własnym urządzeniu zaznacz przy logowaniu **Ufaj tej przeglądarce do 06:00**, aby wrócić do tej samej sesji. W urządzeniach odtwarzających wybierz jeden z sześciu motywów HD dla każdego ekranu Cast. Program sam wykrywa okładki z folderów i nagrań. Sprawdź propozycje z internetu przed zapisaniem.

Skanowanie lokalne następuje po indeksowaniu. Wybór ręczny w `data/artwork/choices.json` ma pierwszeństwo przed plikami w folderze i grafikami w utworach. Wyszukiwanie w internecie uruchamia tylko administrator.

`run.py` czyta instance.json i uruchamia server/sonic.py z --installed. Biblioteka główna i książki mają oddzielne indeksy. Decyzje katalogowe są stosowane przy ładowaniu utworów. Classic i Modern współdzielą element audio, API i kolejkę. Wykrywanie wymaga działania użytkownika. Sam odczyt stanu nie może otwierać Cast.

[Instalacja](../INSTALL.pl.md) · [Konfiguracja](../CONFIGURATION.pl.md) · [Obsługa](../GUIDE.pl.md)

## Русский

На личном устройстве при входе отметьте **«Доверять этому браузеру до 06:00»**, чтобы вернуться в тот же сеанс. В разделе «Устройства воспроизведения» выберите одну из шести тем HD для каждого экрана Cast. Обложки из папок и тегов находятся автоматически. Перед сохранением проверьте результаты поиска в интернете.

Локальный поиск запускается после индексации. Ручной выбор из `data/artwork/choices.json` важнее изображений в папках и тегах. Поиск в интернете запускается только по запросу администратора.

`run.py` читает instance.json и запускает server/sonic.py с --installed. У основной библиотеки и книг разные индексы. Решения каталога применяются при загрузке треков. У Classic и Modern общие элемент audio, API и очередь. Поиск приёмников явный. Чтение статуса не должно открывать Cast.

[Установка](../INSTALL.ru.md) · [Настройка](../CONFIGURATION.ru.md) · [Использование](../GUIDE.ru.md)

## Українська

На особистому пристрої під час входу позначте **«Довіряти цьому браузеру до 06:00»**, щоб повернутися до того самого сеансу. У розділі пристроїв відтворення виберіть одну із шести тем HD для кожного екрана Cast. Обкладинки з папок і тегів знаходяться автоматично. Перед збереженням перевірте результати пошуку в інтернеті.

Локальний пошук починається після індексації. Ручний вибір у `data/artwork/choices.json` має перевагу над зображеннями в теках і тегах. Пошук в інтернеті запускає лише адміністратор.

`run.py` читає instance.json і запускає server/sonic.py з --installed. Основна бібліотека й книжки мають окремі індекси. Рішення каталогу застосовуються під час завантаження треків. У Classic та Modern спільні елемент audio, API й черга. Пошук приймачів явний. Читання стану не має відкривати Cast.

[Установлення](../INSTALL.uk.md) · [Налаштування](../CONFIGURATION.uk.md) · [Користування](../GUIDE.uk.md)

`install.py → run.py → server/sonic.py → dist/index.html → dist/presentation.js + dist/app.js`

`data/ → users.json · library-index.json · books-index.json · bookmarks/ · artwork/ · archive-location.json`
