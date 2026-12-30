# Sonic Archive · Home Assistant 0.2.4

Settings → Marketplace → Add from link → `https://github.com/Oleksandr50/sonic-archive` → Integration. Home Assistant **2026.12.2+**. This installs the integration only, not the server. Server 0.2.3 remains unchanged. Start with the guide below. It explains which address to enter and how to renew the 90-day key. The public server supports music playback, not TV visualizations.

[EN](docs/MARKETPLACE.en.md) · [RU](docs/MARKETPLACE.ru.md) · [UK](docs/MARKETPLACE.uk.md) · [PL](docs/MARKETPLACE.pl.md)

## Server 0.2.3 — Easy Installation

[RU](https://github.com/Oleksandr50/sonic-archive/blob/Sonic-Archive-HA/docs/INSTALL.ru.md) · [EN](https://github.com/Oleksandr50/sonic-archive/blob/Sonic-Archive-HA/docs/INSTALL.en.md) · [PL](https://github.com/Oleksandr50/sonic-archive/blob/Sonic-Archive-HA/docs/INSTALL.pl.md) · [UK](https://github.com/Oleksandr50/sonic-archive/blob/Sonic-Archive-HA/docs/INSTALL.uk.md)

`install.py --wizard` checks the selected listener, offers local or LAN access and startup choices. First-library assistant, playback check and `ha_setup.py` for non-admin tokens.

[Home Assistant ZIP](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.4/sonic-archive-ha-0.2.4.zip) · [EN](docs/HA.en.md) · [RU](docs/HA.ru.md) · [PL](docs/HA.pl.md) · [UK](docs/HA.uk.md)

**Storage · permissions · Transmission** — [EN](docs/CONFIGURATION.en.md) · [RU](docs/CONFIGURATION.ru.md) · [PL](docs/CONFIGURATION.pl.md) · [UK](docs/CONFIGURATION.uk.md)

![Storage settings](docs/screenshots/storage.png)

![Home Assistant · folder browser with sample library](docs/screenshots/ha.png)

[**Download v0.2.3**](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3/sonic-archive-0.2.3.tar.gz) · [SHA-256](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3/sonic-archive-0.2.3.tar.gz.sha256) · [PDF + HTML · EN / PL / RU / UK](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3/Sonic-Archive-0.2.3-manuals-r2.zip)

[English](#english) · [Polski](#polski) · [Русский](#русский) · [Українська](#українська)

![Modern player and menu customization](docs/screenshots/menu.png)

## English

On a personal device, check **Trust this browser until 06:00** at sign-in to reopen the same session. In Playback devices, choose one of six HD previews per Cast display. Local and embedded artwork is detected automatically. Review online matches before saving.

A private music and audiobook server for Linux and Raspberry Pi. Start with a local folder, then add a USB disk or mounted NAS. Listen in a browser or on a compatible network receiver. No NAS or cloud account is required.

New: verify both release files and follow Installation. Upgrading from 0.1.x or 0.2.0: stop and back up first; follow Configuration §6. Do not reinstall over your data. Use a trusted network; no public HTTP. For a NAS configure the OS mount first.

[Installation](docs/INSTALL.en.md) · [Configuration](docs/CONFIGURATION.en.md) · [User guide](docs/GUIDE.en.md)

## Polski

Na własnym urządzeniu zaznacz przy logowaniu **Ufaj tej przeglądarce do 06:00**, aby wrócić do tej samej sesji. W urządzeniach odtwarzających wybierz jeden z sześciu motywów HD dla każdego ekranu Cast. Program sam wykrywa okładki z folderów i nagrań. Sprawdź propozycje z internetu przed zapisaniem.

Prywatny serwer muzyki i audiobooków dla Linuksa i Raspberry Pi. Zacznij od lokalnego folderu, potem wybierz dysk USB lub zamontowany NAS. Słuchaj w przeglądarce albo na zgodnym odbiorniku sieciowym. NAS i konto w chmurze nie są wymagane.

Nowa instalacja: sprawdź oba pliki i przejdź do instalacji. Aktualizacja z 0.1.x lub 0.2.0: zatrzymaj usługę i wykonaj kopię według §6 konfiguracji. Nie instaluj ponownie na danych. Używaj zaufanej sieci, bez publicznego HTTP. NAS najpierw zamontuj w systemie.

[Instalacja](docs/INSTALL.pl.md) · [Konfiguracja](docs/CONFIGURATION.pl.md) · [Obsługa](docs/GUIDE.pl.md)

## Русский

На личном устройстве при входе отметьте **«Доверять этому браузеру до 06:00»**, чтобы вернуться в тот же сеанс. В разделе «Устройства воспроизведения» выберите одну из шести тем HD для каждого экрана Cast. Обложки из папок и тегов находятся автоматически. Перед сохранением проверьте результаты поиска в интернете.

Личный сервер музыки и аудиокниг для Linux и Raspberry Pi. Начните с локальной папки, затем выберите USB-диск или подключённый NAS. Слушайте в браузере или на совместимом сетевом приёмнике. NAS и облачная учётная запись не нужны.

Для новой установки проверьте оба файла и откройте инструкцию. При обновлении с 0.1.x или 0.2.0 сначала остановите службу и сделайте копию по §6 настройки. Не устанавливайте поверх данных. Используйте доверенную сеть, не открывайте HTTP в интернет. NAS сначала подключите средствами ОС.

[Установка](docs/INSTALL.ru.md) · [Настройка](docs/CONFIGURATION.ru.md) · [Использование](docs/GUIDE.ru.md)

## Українська

На особистому пристрої під час входу позначте **«Довіряти цьому браузеру до 06:00»**, щоб повернутися до того самого сеансу. У розділі пристроїв відтворення виберіть одну із шести тем HD для кожного екрана Cast. Обкладинки з папок і тегів знаходяться автоматично. Перед збереженням перевірте результати пошуку в інтернеті.

Особистий сервер музики й аудіокнижок для Linux і Raspberry Pi. Почніть із локальної папки, потім виберіть USB-диск або під’єднаний NAS. Слухайте в браузері або на сумісному мережевому приймачі. NAS та обліковий запис у хмарі не потрібні.

Для нової інсталяції перевірте обидва файли й відкрийте інструкцію. Під час оновлення з 0.1.x або 0.2.0 спочатку зупиніть службу й зробіть копію за §6 налаштувань. Не встановлюйте поверх даних. Використовуйте довірену мережу, не відкривайте HTTP в інтернет. Спочатку під’єднайте NAS засобами ОС.

[Установлення](docs/INSTALL.uk.md) · [Налаштування](docs/CONFIGURATION.uk.md) · [Користування](docs/GUIDE.uk.md)

## Screenshots · Zrzuty ekranu · Скриншоты · Знімки екрана

### Modern · Classic

![Choose Classic or Modern and configure playback buffering](docs/screenshots/appearance.png)

### Mobile · Telefon · Телефон · Телефон

<p align="center">
  <img src="docs/screenshots/mobile-player.jpg" width="38%" alt="Mobile album and Modern player">
  <img src="docs/screenshots/mobile-library.jpg" width="38%" alt="Mobile catalog review and album covers">
</p>

### Cast · TV

![TV visualization selector and six HD themes](docs/screenshots/cast-tv.png)

### 06:00 · Browser / Przeglądarka / Браузер / Браузер

![Optional sign-in checkbox on a personal device](docs/screenshots/trust.png)

### Archive · Archiwum · Архив · Архів

![Set the library folder on local storage, USB or a mounted NAS](docs/screenshots/archive.png)

[Release notes](RELEASE_NOTES.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE) · [Third-party notices](THIRD_PARTY_NOTICES.md)

## Developer · Autor programu · Разработчик · Розробник

**Oleksandr Mazka** · [@Oleksandr50](https://github.com/Oleksandr50) · [amazka@gmail.com](mailto:amazka@gmail.com)

Copyright (c) 2026 Oleksandr Mazka.