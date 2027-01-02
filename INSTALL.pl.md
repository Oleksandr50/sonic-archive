[English](INSTALL.en.md) · [Polski](INSTALL.pl.md) · [Українська](INSTALL.uk.md) · [Русский](INSTALL.ru.md)

# Sonic Archive Docker 0.2.7 — od instalacji do pierwszego utworu

## 1. Sprawdź serwer
Potrzebujesz 64-bitowego Linuksa (x86-64 lub ARM64, np. Raspberry Pi 5), internetu do budowy obrazu oraz [Docker Engine z Compose](https://docs.docker.com/engine/install/). Otwórz terminal serwera. W Windows użyj PowerShell: `ssh alex@192.168.1.20`. Wpisz własną nazwę użytkownika Linuksa i adres serwera, nie telefonu. Podczas wpisywania hasła nie widać znaków. Kolejne bloki wykonuj na serwerze bez sudo. `$HOME` oznacza Twój katalog domowy.

```sh
docker info --format '{{.ServerVersion}}'
docker compose version
python3 --version
command -v curl tar sha256sum ip ss
ip -br -4 addr
ss -H -ltn 'sport = :19003'
docker compose ls -a
```

Sprawdź wersje Dockera, Compose i Pythona (3.10 lub nowszy), ścieżki pięciu narzędzi oraz adres sieci domowej. Pomiń końcówkę `/24`. Jeśli brakuje narzędzi lub widzisz Permission denied, najpierw dokończ konfigurację. Brak wyniku `ss` oznacza wolny port. Jeśli istnieje projekt `sonic-archive-docker`, nie instaluj drugiej kopii na nim.

## 2. Pobierz i sprawdź pliki
```sh
cd "$HOME" && mkdir sonic-docker && cd sonic-docker &&
base=https://github.com/Oleksandr50/sonic-archive/releases/download/docker-v0.2.7 &&
f=sonic-archive-docker-0.2.7.tar.gz &&
curl -fLO "$base/$f" && curl -fLO "$base/$f.sha256" &&
sha256sum -c "$f.sha256" && tar -xzf "$f"
```

Poczekaj na `OK`. W razie błędu sumy kontrolnej przerwij instalację. Nie usuwaj istniejącego katalogu. Po przerwaniu pobierania wpisz `cd "$HOME/sonic-docker"` i powtórz blok od `base=`.

## 3. Uruchom aplikację
```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && sh install.sh
```

Jeśli serwer ma kilka adresów lub port jest zajęty, **zamiast** `sh install.sh` wpisz `BIND_IP=192.168.1.20 WEB_PORT=19007 sh install.sh` z własnym adresem LAN i wolnym portem. Pierwsze uruchomienie zapisuje je w `.env`. Poczekaj na zbudowanie obu kontenerów i wyświetlenie adresu. Na pytanie `Show one-time password` odpowiedz `y` i naciśnij Enter tylko w prywatnym terminalu. Sam Enter ukrywa hasło. Przed zmianą można je wyświetlić ponownie:

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && docker compose exec -T web cat /state/initial-password
```

## 4. Zaloguj się
W telefonie lub komputerze w tej samej sieci otwórz podany adres, np. `http://192.168.1.20:19003`. HTTP nie szyfruje haseł. Korzystaj tylko z zaufanej sieci i nie wystawiaj portu do internetu. Wybierz język. Zaloguj się jako `admin` hasłem tymczasowym. Ustaw unikalne hasło mające co najmniej 12 znaków, zapisz i zaloguj się ponownie. Pusta biblioteka to normalny widok.

## 5. Przygotuj cztery katalogi na serwerze
```sh
mkdir -p "$HOME/Sonic/Music" "$HOME/Sonic/Books" "$HOME/Sonic/Uploads" "$HOME/Sonic/Torrents"
printf '%s\n' "$HOME/Sonic/Music" "$HOME/Sonic/Books" "$HOME/Sonic/Uploads" "$HOME/Sonic/Torrents"
```

Skopiuj plik MP3 lub FLAC do Music. W Windows otwórz **nowe** okno PowerShell w folderze z utworem: `scp "song.mp3" alex@192.168.1.20:Sonic/Music/`. Zmień nazwę pliku, użytkownika i adres. Możesz też podać pełną ścieżkę istniejącego katalogu muzyki. W przypadku NAS najpierw zamontuj udział i sprawdź, czy Linux widzi pliki.

## 6. Podłącz katalogi
W przeglądarce wybierz **Ustawienia → Źródła muzyki → Zarządzanie pamięcią**. Wklej po kolei cztery wyświetlone ścieżki bez cudzysłowów, `$HOME` ani liter dysków Windows. Katalogi muszą być oddzielne, nie umieszczaj jednego w drugim.

- Muzyka i Audiobooki: wybierz **Odczyt**, aby chronić oryginały. Import do biblioteki wymaga opcji **Odczyt i zapis**.
- Przesyłanie i Torrenty: katalogi tymczasowe, oba wymagają odczytu i zapisu. Katalog torrentów musi być pusty. Nie wskazuj tu swojej biblioteki.

Nie zaznaczaj **Utwórz**, bo katalogi już istnieją. Kliknij **Dodaj**. W terminalu serwera wykonaj:

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && python3 -B storage.py --apply
```

Sprawdź ścieżki i uprawnienia. Jeśli wszystko się zgadza, wpisz wielkimi literami `APPLY` i naciśnij Enter. Poczekaj na `Applied`. Podczas restartu strona na chwilę straci połączenie.

## 7. Sprawdź i włącz muzykę
Zaloguj się ponownie i kliknij **Sprawdź**. Po czterech poprawnych wynikach kliknij **Zaktualizuj indeks**. Poczekaj, otwórz Foldery, wybierz przeglądarkę jako odtwarzacz i naciśnij ▶. Jeśli brakuje utworu, sprawdź plik, ścieżkę i odczyt dla Host UID z terminala. Nie przyznawaj wszystkim prawa zapisu.

```sh
cd "$HOME/sonic-docker/sonic-archive-docker-0.2.7" && docker compose ps
```

Oba kontenery powinny mieć stan `healthy`. Sprawdź Wi-Fi, IP i port, jeśli strona się nie otwiera. W katalogu instalacji `docker compose stop` zatrzymuje aplikację, a `docker compose start` uruchamia ją ponownie. `down -v` usuwa dane z wolumenów. Wykonuj kopie wolumenów, `.env`, `storage.json`, `docker-compose.override.yml` oraz osobno muzyki.

**Opcjonalnie:** VPN, głośniki i Home Assistant nie są wymagane. W Profilach utwórz zwykłego użytkownika dla HA, zmień jego hasło tymczasowe i przy wydawaniu klucza w oknie Home Assistant włącz odtwarzanie sieciowe. Od razu skopiuj klucz. Po zmianie adresu serwera zmień też adres docelowy osobnego mostka audio, jeśli go używasz.

Oleksandr Mazka · [@Oleksandr50](https://github.com/Oleksandr50) · [amazka@gmail.com](mailto:amazka@gmail.com)
