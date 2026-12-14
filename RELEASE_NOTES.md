# Sonic Archive v0.1.1 — Raspberry Pi 5 / Ubuntu ARM64

## English

Validated on a physical Raspberry Pi 5 with Ubuntu 24.04 ARM64, kernel 6.8.0-1068-raspi and Python 3.12.3. The previously completed hardware run exited with status 0; its results are reused for unchanged runtime and installer behavior. Raspberry Pi OS, NAS/SMB, USB and external devices are not certified by this Pi run. One Linux installer serves x86-64 and ARM64; dependencies are installed on the target, with no bundled architecture-specific binaries.

Passed: installation, sign-in, mandatory password change, authorization, WAV indexing and HTTP 206 streaming (FFmpeg 6.1.1). Updated the four installation guides and in-app help; added x86-64/ARM64 streaming CI. MIT License and copyright © 2026 Oleksandr Mazka are unchanged.

[English: installation / instalacja / встановлення / установка](docs/INSTALL.en.md)

## Polski

Sprawdzono na fizycznym Raspberry Pi 5 z Ubuntu 24.04 ARM64, jądrem 6.8.0-1068-raspi i Pythonem 3.12.3. Wcześniejszy test sprzętowy zakończył się kodem 0; jego wyniki dotyczą niezmienionego działania aplikacji i instalatora. Ten test Pi nie potwierdza Raspberry Pi OS, NAS/SMB, USB ani urządzeń zewnętrznych. Jeden instalator Linux obsługuje x86-64 i ARM64; zależności są instalowane na komputerze docelowym, bez dołączonych binariów zależnych od architektury.

Zaliczono instalację, logowanie, obowiązkową zmianę hasła, uprawnienia, indeksowanie WAV i transmisję HTTP 206 (FFmpeg 6.1.1). Zaktualizowano cztery instrukcje i pomoc w aplikacji; dodano CI transmisji dla x86-64/ARM64. Licencja MIT i prawa autorskie © 2026 Oleksandr Mazka pozostają bez zmian.

[Polski: installation / instalacja / встановлення / установка](docs/INSTALL.pl.md)

## Українська

Перевірено на фізичній Raspberry Pi 5 з Ubuntu 24.04 ARM64, ядром 6.8.0-1068-raspi та Python 3.12.3. Попередній апаратний прогін завершився з кодом 0; його результати використано для незмінної поведінки програми й інсталятора. Цей тест Pi не підтверджує Raspberry Pi OS, NAS/SMB, USB та зовнішні пристрої. Один інсталятор Linux підходить для x86-64 і ARM64; залежності встановлюються на цільовій системі, без вбудованих платформних бінарних файлів.

Пройшли встановлення, вхід, обов’язкова зміна пароля, перевірка прав, індексування WAV і передавання HTTP 206 (FFmpeg 6.1.1). Оновлено чотири інструкції та довідку програми; додано CI передавання для x86-64/ARM64. Ліцензія MIT та авторські права © 2026 Oleksandr Mazka незмінні.

[Українська: installation / instalacja / встановлення / установка](docs/INSTALL.uk.md)

## Русский

Проверено на физической Raspberry Pi 5 с Ubuntu 24.04 ARM64, ядром 6.8.0-1068-raspi и Python 3.12.3. Предыдущий аппаратный прогон завершился с кодом 0; его результаты использованы для неизменного поведения приложения и установщика. Этот тест Pi не подтверждает Raspberry Pi OS, NAS/SMB, USB и внешние устройства. Один установщик Linux подходит для x86-64 и ARM64; зависимости устанавливаются на целевой системе, без встроенных платформенных бинарных файлов.

Пройдены установка, вход, обязательная смена пароля, проверка прав, индексация WAV и передача HTTP 206 (FFmpeg 6.1.1). Обновлены четыре инструкции и справка приложения; добавлен CI передачи для x86-64/ARM64. Лицензия MIT и авторские права © 2026 Oleksandr Mazka сохранены.

[Русский: installation / instalacja / встановлення / установка](docs/INSTALL.ru.md)

## Assets

Download `sonic-archive-0.1.1.tar.gz` and `sonic-archive-0.1.1.tar.gz.sha256` into one directory. / Pobierz oba pliki do jednego katalogu. / Завантажте обидва файли в один каталог. / Скачайте оба файла в одну папку.

```sh
sha256sum -c sonic-archive-0.1.1.tar.gz.sha256
tar -xzf sonic-archive-0.1.1.tar.gz
python3 sonic-archive-0.1.1/install.py --directory "$HOME/sonic-archive-app" --port 8787 --url-host YOUR_SERVER_ADDRESS
```

Run as an ordinary user; replace YOUR_SERVER_ADDRESS with the server LAN address. / Uruchom jako zwykły użytkownik; wpisz adres LAN serwera. / Запускайте як звичайний користувач; вкажіть LAN-адресу сервера. / Запускайте как обычный пользователь; укажите LAN-адрес сервера.

An identical installer rerun preserves an existing installation and does not upgrade its code. Follow the guide for manual update and rollback. / Powtórzenie nie aktualizuje kodu; aktualizacja i rollback są opisane w instrukcji. / Повтор не оновлює код; ручне оновлення й відкат описано в інструкції. / Повтор не обновляет код; ручное обновление и откат описаны в инструкции.
