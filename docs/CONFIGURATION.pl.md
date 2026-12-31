# Konfiguracja i utrzymanie · Sonic Archive 0.2.7

## 1. Sprawdź usługę

Polecenia dotyczą domyślnej instalacji użytkownika. Wszędzie podstaw właściwą usługę, ścieżkę, adres i port. Użyj konta instalatora. Oczekuj active, potem HTTP 200 i 401 bez ciasteczek. Dla usługi systemowej pomiń --user i przed zmianami zapytaj administratora.

```sh
cd "$HOME/sonic-archive-app"
systemctl --user is-active sonic-archive.service
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8787/
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8787/catalog
```

Brak curl? Zainstaluj `curl` przez apt. Dla serwera lokalnego wykonaj na kliencie poniższe polecenie z własnym loginem i hostem. Pozostaw tunel otwarty i wejdź na `http://127.0.0.1:18787/` na kliencie. Tunel nie podłącza telewizora.

```sh
ssh -N -L 127.0.0.1:18787:127.0.0.1:8787 user@server.example
```

## 2. Wybierz jedną bibliotekę

NAS nie jest wymagany. Użyj `music/` w katalogu instalacji albo dodaj `--archive "$HOME/Music"` przy pierwszej instalacji dla istniejącego folderu poza aplikacją. Zarezerwuj w nim `Audiobooks/` na książki. Najpierw zamontuj USB na serwerze, sprawdź etykietę i użyj stałej ścieżki. Sprawdź dostęp jako użytkownik usługi, nie root.

```sh
lsblk -f
LIB=/mnt/sonic-music
findmnt -T "$LIB" -o TARGET,SOURCE,FSTYPE
test -r "$LIB" && test -x "$LIB" && echo OK
```

Administrator: otwórz Źródła muzyki → archiwum. Wybierz folder lokalny, USB lub zamontowany udział SMB/NFS. Do słuchania wybierz Tylko odczyt, do importu Odczyt i zapis, a w trybie zaawansowanym poszczególne operacje. Sprawdź, zapisz i uruchom usługę ponownie. Zmiana katalogu nie przenosi plików. API Home Assistant pozostaje tylko do odczytu.

```sh
systemctl --user restart sonic-archive.service
```

Dozwolone: oryginalna biblioteka, `~/Music`, `/mnt`, `/media`, `/run/media`, `/srv/music`. Aby rozszerzyć listę, wykonaj kopię i edytuj prywatny `data/archive-roots.json` jako tablicę ścieżek bezwzględnych, np. `["/srv/audio"]`. Zrestartuj. Nie dodawaj całego katalogu domowego, systemu, dowiązań, ukrytych ścieżek ani danych aplikacji.

## 3. NAS: SMB / NFS

Przykłady niżej używają `ro`. Przy imporcie zmień `ro` na `rw` przed montowaniem. Przyznaj dedykowanemu kontu NAS zapis tylko do biblioteki. W NFS sprawdź eksport oraz UID/GID. Jako użytkownik usługi wykonaj `findmnt -T /mnt/sonic-music` i `test -w /mnt/sonic-music`. Nie stosuj chmod 777. Montowanie wykonuje Linux, nie przeglądarka.

Wybierz **jeden** przykład. Użyj nowego pustego punktu montowania. Zastąp nas.example i nazwę udziału lub eksportu. Formularz tylko przygotowuje polecenie. Dla SMB utwórz plik, jeśli nie istnieje, i w edytorze wpisz dwa wiersze: `username=…` i `password=…`.  Nie wpisuj sekretów w poleceniu ani adresie.

### SMB

```sh
sudo apt install cifs-utils
sudo test ! -e /etc/sonic-archive.smb && sudo install -m 600 -o root -g root /dev/null /etc/sonic-archive.smb && sudoedit /etc/sonic-archive.smb
sudo mkdir /mnt/sonic-music && sudo mount -t cifs //nas.example/Music /mnt/sonic-music -o ro,nosuid,nodev,noexec,credentials=/etc/sonic-archive.smb,uid="$(id -u)",gid="$(id -g)"
```

### NFS

```sh
sudo apt install nfs-common
sudo mkdir /mnt/sonic-music && sudo mount -t nfs nas.example:/exports/Music /mnt/sonic-music -o ro,nosuid,nodev,noexec
```

Po błędzie przerwij. Powtórz kontrole z §2. Dla NFS sprawdź eksport oraz UID/GID na NAS. W formularzu podaj dokładne źródło z findmnt. Montowanie działa do restartu. Na stałe skonfiguruj montowanie przy starcie przed usługą. Jeśli udział zniknie, przywróć go przed skanowaniem.

## 4. Google Cast · TV · Arylic

Dla Cast w rozpakowanym katalogu utwórz środowisko **przed** instalacją. Uruchom install.py jego interpreterem zamiast python3. W obu opcjach hosta podaj prywatny adres LAN dostępny dla odbiornika. Dla istniejącej standardowej instalacji zamiast ponownej instalacji użyj poniższego nadpisania usługi.

```sh
sudo apt install python3-venv
python3 -m venv "$HOME/sonic-venv"
"$HOME/sonic-venv/bin/python" -m pip install -r requirements-cast.txt
"$HOME/sonic-venv/bin/python" -c 'import pychromecast, zeroconf'
```

`systemctl --user edit sonic-archive.service` →

```ini
[Service]
ExecStart=
ExecStart=%h/sonic-venv/bin/python %h/sonic-archive-app/run.py
```

```sh
systemctl --user daemon-reload
systemctl --user restart sonic-archive.service
```

Jako administrator wyszukaj ręcznie, zapisz odbiornik, wybierz go i włącz odtwarzanie. Brak urządzenia: sprawdź multicast i izolację klientów. Brak dźwięku: sprawdź dostęp odbiornika do portu HTTP. Zacznij od audio. Dla ekranu Cast włącz efekt i uruchom kolejny utwór. FFmpeg wymaga libx264, AAC, showfreqs, showwaves i gblur. Dodatkowe efekty wykorzystują overlay, loop, geq, colorkey, remap, showvolume, convolution, alphamerge. Wideo: HD 1280×720, 20 kl./s, do dwóch strumieni; fragmentowany MP4 bez przewijania bajtowego. Przy przegrzewaniu Pi lub zacięciach wyłącz efekty. Nie dla samego DLNA ani głośników.

Dla jednego odtwarzacza audio Arylic dodaj `arylic_config` w instance.json z bezwzględną ścieżką prywatnego pliku JSON jak poniżej. Zmień IP odbiornika, adres serwera i ścieżkę kolejki. Każda instalacja wymaga oddzielnej ścieżki z prawem zapisu.

```json
{"host":"192.168.50.20","lan_url":"http://192.168.50.10:8787","state":"/home/music/sonic-archive-app/data/arylic.json"}
```

## 5. Transmission · NAS

Do przesyłania plików Transmission nie jest potrzebny. W Pobranych wybierz muzykę lub książki, pliki lub folder i kopiowanie. Indeksowanie w przeglądarce jest tymczasowe. Limit 4 GiB na plik i dodatkowe 2 GiB wolnego miejsca. `Uploads` i `Torrents` to różne nazwy podfolderów, nie pełne ścieżki. Książki używają `Audiobooks` w katalogu głównym. Kosz jest poza biblioteką w `data/trash`. Starszy tryb `managed_nas` wymaga kopii zapasowej i osobnej migracji.

![Storage](screenshots/storage.png)

W Profilach rozwiń uprawnienia. Oddzielnie przyznaj przesyłanie, dodawanie torrentów, zarządzanie własnymi zadaniami, przenoszenie do kosza, przywracanie i trwałe usuwanie. Po zapisie użytkownik loguje się ponownie. Operacje muszą być także dozwolone dla biblioteki. Trwałe usuwanie dotyczy wspólnego kosza i jest nieodwracalne. Przyznaj je wyłącznie zaufanym osobom. Testuj na kopii: Foldery → Edytuj → Usuń → Kosz → Przywróć.

### 5.1. Ubuntu / Debian · systemd

Nowa instancja Ubuntu/Debian. Sprawdź wersję i porty. Pomiń apt, jeśli program jest zainstalowany. Pakiet może uruchomić usługę systemową; sprawdź ją, nie wyłączaj używanej usługi. Skrypt tworzy osobny profil z hasłem, bez zastępowania kolejki. Uruchom jako użytkownik Sonic, nie root. Dostosuj ścieżkę i wybierz wolny port, np. 19091.

```sh
command -v transmission-daemon
ss -ltn | grep -E ':(9091|19091|19092) '
sudo apt update
sudo apt install transmission-daemon
systemctl is-active transmission-daemon.service
transmission-daemon --version
cd "$HOME/sonic-archive-app"
python3 scripts/setup_transmission.py "$PWD" 19091
systemctl --user daemon-reload
systemctl --user enable --now sonic-transmission-user.service
systemctl --user status sonic-transmission-user.service
ss -ltn 'sport = :19091'
```

### 5.2. Transmission · 127.0.0.1:9091

Istniejący Transmission: pomiń tworzenie profilu. Użyj dedykowanego demona z lokalnym `/transmission/rpc` i dostępem tego samego użytkownika do `data/incomplete`. Zatrzymaj tylko własnego demona przed edycją settings.json. Ustaw `rpc-enabled=true`, `rpc-bind-address=127.0.0.1`, `rpc-authentication-required=true`, nazwę, hasło i port. Uruchom ponownie. Zapisz jeden wiersz `login:hasło` w prywatnym pliku poniżej. Numer oznacza lokalny port RPC. Nie podawaj hasła w poleceniu.

```sh
cd "$HOME/sonic-archive-app"
umask 077
touch data/transmission-9091.auth
chmod 600 data/transmission-9091.auth
nano data/transmission-9091.auth
```

### 5.3. NAS / SSH

Serwer zdalny lub NAS: użyj tunelu SSH i tego samego prywatnego katalogu `data/incomplete` pod identyczną ścieżką na obu hostach. Inaczej RPC może działać bez importu. Nie udostępniaj RPC publicznie. Utrzymuj tunel i użyj portu 19092 z `transmission-19092.auth`. Nie udostępniaj całego katalogu data.

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:19092:127.0.0.1:9091 user@nas.example
```

### 5.4. Sonic Archive

Włącz Transmission w formularzu, wpisz port lokalny i sprawdź. W trybie zaawansowanym włącz dodawanie i zarządzanie. Zapisz i zrestartuj Sonic. W Pobranych wybierz cel i dodaj dozwolony plik .torrent z audio. Magnet nie jest obsługiwany. Sprawdź indeks. Oryginał zostaje w `data/incomplete`; zaplanuj miejsce na dwie kopie. Usunięcie zadania zachowuje pliki. Limity ustaw w Transmission.

```sh
systemctl --user restart sonic-archive.service
systemctl --user is-active sonic-archive.service
df -h "$HOME/sonic-archive-app/data"
```

Sprawdź usługę, port, nazwę pliku logowania, miejsce i montowanie. Po zmianie dysku ponów sprawdzenie i zapis. Wyłączenie Transmission i restart Sonic nie zatrzymują zadań demona. Ostatnie polecenie dotyczy tylko usługi utworzonej tutaj. Sprawdzono lokalnie na Transmission 3.00. Inne wersje, NAS i zdalny serwer wymagają sprawdzenia na miejscu.

```sh
systemctl --user disable --now sonic-transmission-user.service
```

## 6. Kopia, aktualizacja i powrót

Zakończ import, sprawdź wspólne zadania i stary kosz, zatrzymaj odtwarzanie, zanotuj liczbę utworów i zapisz playlisty. Osobno zabezpiecz multimedia i konfigurację zewnętrzną. Przykład zapisuje stan i kod standardowej instalacji, **bez muzyki**, w nowym prywatnym katalogu. Sprawdź miejsce. Przerwij po każdym błędzie. Zachowaj zaszyfrowaną kopię poza serwerem.

```sh
(
set -eu
umask 077
cd "$HOME/sonic-archive-app"
b=$(mktemp -d "$HOME/sonic-backup.XXXXXXXX")
printf '%s\n' "$b"
systemctl --user cat sonic-archive.service > "$b/unit.txt"
systemctl --user stop sonic-archive.service
tar --exclude=./music -czf "$b/app.tar.gz" .
tar -tzf "$b/app.tar.gz" >/dev/null
)
```

Przy przejściu z 0.1.x lub 0.2.0–0.2.2 sprawdź nowy pakiet w czystym folderze. Nie uruchamiaj install.py na starej instalacji. Porównaj lokalne zmiany. Zachowaj `music/`, `data/` z kontami, źródłami, okładkami i preferencjami oraz `instance.json`. Zastąp całe `server/`, `dist/`, skrypty startowe, wersję, zależności i dokumentację jako komplet; poprzedni zachowaj oddzielnie. Nie mieszaj danych testowych z roboczymi. Sprawdź zależności w interpreterze usługi. Przy samej kopii pomiń wymianę.

```sh
cd "$HOME/sonic-archive-app"
python3 -m json.tool instance.json >/dev/null && systemctl --user start sonic-archive.service
journalctl --user -u sonic-archive.service -n 40 --no-pager
```

Powtórz §1. Zaloguj się ponownie, odśwież pomoc, porównaj liczby, playlisty, okładki i historię, przewiń utwór. Jeśli test zawiedzie, zatrzymaj usługę, zachowaj nowy stan osobno, rozpakuj kopię do pustego folderu i przywróć pasujący kod, dane, usługę i nadpisania pod dawne ścieżki. Osobno sprawdź przeniesione pliki. Nigdy nie rozpakowuj na działającą instalację. Po zmianie usługi wykonaj daemon-reload przed startem.

## 7. Rozwiązywanie problemów

Brak magistrali użytkownika: zaloguj się bezpośrednio przez SSH na konto instalatora. Witryna niedostępna: sprawdź lokalnie usługę i port przed siecią LAN. Brak logowania: sprawdź adres i profil, potem odzyskaj hasło według instrukcji instalacji. Puste archiwum: sprawdź montowanie, listę ścieżek i uprawnienia przed indeksowaniem. Brak dźwięku: sprawdź lokalny MP3. Przy błędach startu sprawdź dziennik lokalnie; nie udostępniaj surowych logów, podpisanych URL ani konfiguracji.

## 8. Okładki lokalne i opcjonalne wyszukiwanie w internecie

Wyszukiwanie lokalne wymaga odczytu archiwum oraz `ffmpeg` i `ffprobe`. Internet nie jest potrzebny. Pliki takie jak `cover.jpg` mają pierwszeństwo przed obrazami w utworach. Ukryte pliki, tylne okładki i przypadkowe zdjęcia są pomijane. W kopii zapasowej uwzględnij `data/artwork/`, zwłaszcza `choices.json` i zapisane obrazy. Nie kopiuj tego folderu z instalacji testowej.

Wyszukiwanie w internecie uruchamia administrator. Wybrany serwis otrzymuje identyfikator wydania lub tytuł albumu i wykonawcę, a nie pliki audio. Aby wyłączyć wyszukiwanie online, ustaw `enabled` na `false` w `data/online-services.json`, zachowując inne klucze. Bez tego pliku wyszukiwanie jest dostępne na żądanie. Gdy brak wyników, sprawdź tagi oraz dostępność serwisu. Porównaj wydania przed zapisem. Zmiany dotyczą wspólnego katalogu, nie tagów.

## 9. Zaufanie do przeglądarki

Opcja jest domyślnie wyłączona. Użyj HTTPS, localhost lub bezpośredniego adresu IPv4 Tailscale. W zwykłej sieci LAN przez HTTP pole jest ukryte. Nie używaj okna prywatnego. Zainstaluj `tzdata` na serwerze. Proxy HTTPS musi zachować nagłówki Host i Origin. Przy logowaniu obowiązuje strefa czasowa przeglądarki. Restart usługi cofa zaufanie.
