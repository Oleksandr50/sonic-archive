# Konfiguracja i utrzymanie · Sonic Archive 0.2.2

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

Źródła muzyki → archiwum: wybierz folder serwera, sprawdź, zapisz i uruchom usługę ponownie. Poczekaj na indeks i odtwórz znany plik. Aby wrócić, zresetuj i zrestartuj. Pliki nie są przenoszone. Nowa ścieżka zastępuje źródła dodatkowe oraz wyłącza zapis zarządzany, import i kosz. Zachowaj ścieżki względne: pliki o tych samych nazwach mogą odziedziczyć powiązania. Nie odłączaj używanego dysku.

```sh
systemctl --user restart sonic-archive.service
```

Dozwolone: oryginalna biblioteka, `~/Music`, `/mnt`, `/media`, `/run/media`, `/srv/music`. Aby rozszerzyć listę, wykonaj kopię i edytuj prywatny `data/archive-roots.json` jako tablicę ścieżek bezwzględnych, np. `["/srv/audio"]`. Zrestartuj. Nie dodawaj całego katalogu domowego, systemu, dowiązań, ukrytych ścieżek ani danych aplikacji.

## 3. NAS: SMB / NFS

Wybierz **jeden** przykład. Użyj nowego pustego punktu montowania. Zastąp nas.example i nazwę udziału lub eksportu. Formularz tylko przygotowuje polecenie. Dla SMB utwórz plik, jeśli nie istnieje, i w edytorze wpisz dwa wiersze: `username=…` i `password=…`. Użyj konta NAS tylko do odczytu. Nie wpisuj sekretów w poleceniu ani adresie.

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

Pomiń ten rozdział przy zwykłym odtwarzaniu. Indeksowanie w przeglądarce jest tymczasowe. Import zarządzany wymaga istniejącej instalacji z zapisem na CIFS: oryginalnego folderu muzyki i sąsiedniego `Audiobooks` na tym samym udziale. Obie usługi działają lokalnie na tym samym koncie właściciela, nie root. To nie jest archiwum niestandardowe. Nie obchodź kontroli ani nie zwiększaj uprawnień po błędzie.

Po wykonaniu kopii ustaw `managed_nas` na true tylko z bezwzględnymi ścieżkami `downloads_config` i `filemanager_config`. Drugi plik wymaga sprawdzonej, niepustej listy `mappings`, nie przekierowuje zapisu. Poniżej przykład pliku pobrań. Opcjonalny plik uwierzytelniający zawiera jeden wiersz login:hasło, tryb 0600. Wyłączając, usuń wszystkie trzy klucze razem. `allow_trash` oddzielnie zezwala na przenoszenie oryginałów.

```json
{"rpc":"http://127.0.0.1:9091/transmission/rpc","credentials":"/home/music/private/rpc.auth"}
```

Kontroluj miejsce w `data/managed-v2/staging`: kopie lokalne pozostają. Przed potwierdzeniem sprawdź cel. Istniejące pliki nie są zastępowane. Odłączenie zadania wpływa na innych klientów, a nie na pobrane pliki. Stare limity, kosz i własność nie przechodzą automatycznie.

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

Przy przejściu z 0.1.x lub 0.2.0 sprawdź nowy pakiet w czystym folderze. Nie uruchamiaj install.py na starej instalacji. Porównaj lokalne zmiany. Zachowaj `music/`, `data/` z kontami, źródłami, okładkami i preferencjami oraz `instance.json`. Zastąp całe `server/`, `dist/`, skrypty startowe, wersję, zależności i dokumentację jako komplet; poprzedni zachowaj oddzielnie. Nie mieszaj danych testowych z roboczymi. Sprawdź zależności w interpreterze usługi. Przy samej kopii pomiń wymianę.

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
