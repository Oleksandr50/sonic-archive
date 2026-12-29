# Instalacja w Linux · Raspberry Pi — Sonic Archive v0.2.3

## Easy Installation

Po instalacji zależności wybierz tę metodę zamiast ręcznej poniżej. Zacznij w pustym katalogu bez sudo.

```sh
base=https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3
file=sonic-archive-0.2.3.tar.gz
curl -fLO "$base/$file" && curl -fLO "$base/$file.sha256" &&
sha256sum -c "$file.sha256" && tar -xzf "$file" &&
python3 sonic-archive-0.2.3/install.py --wizard
```

Wybierz język, katalog programu, folder muzyki lub „-”, 1 dla tego komputera albo 2 dla zaufanej sieci. Sprawdź IPv4 i port. Na telefonie otwórz wyświetlony adres LAN, nie 127.0.0.1. Start: 0 ręcznie po restarcie, 1 po zalogowaniu, 2 przy starcie z kontrolą linger. W razie odmowy użyj podanej komendy administratora. Po zmianie hasła zaloguj się ponownie. Wybierz folder, sprawdź, zapisz i uruchom usługę ponownie. W Windows otwórz Pobieranie → kopiowanie i wybierz pliki. Wymagany zapis. W źródłach uruchom skanowanie i test odtwarzania.

```sh
loginctl show-user "$USER" -p Linger
systemctl --user is-enabled sonic-archive.service
systemctl --user restart sonic-archive.service
```

[Home Assistant](HA.pl.md) · [NAS / Transmission](CONFIGURATION.pl.md)

---

[Storage · NAS · Transmission §5](CONFIGURATION.pl.md)

Administrator: otwórz Źródła muzyki → archiwum. Wybierz folder lokalny, USB lub zamontowany udział SMB/NFS. Do słuchania wybierz Tylko odczyt, do importu Odczyt i zapis, a w trybie zaawansowanym poszczególne operacje. Sprawdź, zapisz i uruchom usługę ponownie. Zmiana katalogu nie przenosi plików. API Home Assistant pozostaje tylko do odczytu.

[⚙ Konfiguracja](CONFIGURATION.pl.md) · [Poradnik · odtwarzanie, import i profile](GUIDE.pl.md)

Wyniki wcześniejszych testów ARM64 nie dotyczą tej wersji.

## Przed instalacją: Linux i Raspberry Pi

Zaloguj się zwyczajnie na serwerze, nie jako root ani w kontenerze bez systemd użytkownika. Na Pi wybierz system 64-bitowy z Pythonem 3.10+ i FFmpeg. Polecenia dotyczą Ubuntu lub Debiana z apt. Sprawdź miejsce na dane, okładki i pobrania. Ostatnie polecenie nie powinno zwrócić nasłuchującego gniazda. Jeśli port jest zajęty, wybierz inny; nie zatrzymuj obcej usługi.

```sh
uname -m
df -h "$HOME"
systemctl --user list-units --type=service --no-pager
ss -H -ltn 'sport = :8787'
```

Przykład nasłuchuje tylko lokalnie. Na innym komputerze użyj tunelu SSH albo przed instalacją zastąp OBA adresy 127.0.0.1 prywatnym IPv4 serwera. `--host` określa nasłuch (domyślnie 0.0.0.0), `--url-host` tylko wyświetlany link. HTTP nie szyfruje danych. Dla Cast przeczytaj najpierw rozdział o konfiguracji.


## Wymagania i pobieranie
Sprawdzono Ubuntu 22.04, Python 3.10, FFmpeg oraz zwykłe konto z sesją systemd użytkownika (np. przez SSH). Pobierz **oba** pliki `sonic-archive-0.2.3.tar.gz` i `sonic-archive-0.2.3.tar.gz.sha256` z zasobów wydania v0.2.3 tego repozytorium do jednego pustego katalogu. Zasoby będą dostępne po publikacji wydania. Polecenia wykonuj w tym katalogu. Suma musi dać OK przed rozpakowaniem; w przeciwnym razie przerwij. Suma wykrywa uszkodzenia, ale nie potwierdza wiarygodności źródła.

## Weryfikacja i instalacja
```sh
sudo apt update
sudo apt install python3 ffmpeg curl tzdata
python3 --version
ffmpeg -version
ffprobe -version
```

```sh
sha256sum -c sonic-archive-0.2.3.tar.gz.sha256 &&
tar -xzf sonic-archive-0.2.3.tar.gz &&
python3 sonic-archive-0.2.3/install.py --directory "$HOME/sonic-archive-app" --port 8787 --host 127.0.0.1 --url-host 127.0.0.1
```

Python uruchamiaj **bez sudo**. Wybierz wolny port. Druga instancja wymaga też innego katalogu i `--service-name sonic-archive-test`. Instalator odrzuca zajęte porty i obce katalogi. Powtórzenie identycznej komendy zachowuje dane i hasła; nie aktualizuje kodu.

## Pierwsze logowanie i muzyka
Instalator wyświetla **jednorazowo w terminalu** URL, login `admin` oraz losowe hasło tymczasowe o długości 48 znaków. Zachowaj je prywatnie. Otwórz lokalny URL na serwerze lub skorzystaj z §1 konfiguracji dla dostępu zdalnego. Wybierz język i zaloguj się. Ustaw inne hasło (12–256 znaków); do tego czasu pozostałe operacje API są blokowane. Stare hasło i sesja tracą ważność. Zaloguj się ponownie nowym hasłem.

Biblioteka jest pusta. Umieść muzykę w `$HOME/sonic-archive-app/music`, a książki w `music/Audiobooks`. Uruchom indeksowanie, wpisz tytuł w polu wyszukiwania i odtwórz przez „Ten telefon”. W Profilach/Użytkownikach administrator tworzy zwykłe konta, a następnie może nadać rolę administratora, resetować hasła i wyłączać konta. Ostatni aktywny administrator jest chroniony. Playlisty, ulubione i historia są osobne dla każdego konta.

## Stan usługi i odzyskiwanie dostępu
```sh
systemctl --user status sonic-archive.service
journalctl --user -u sonic-archive.service -n 100 --no-pager
```

Jeśli hasło zaginie, zatrzymaj **tę instancję** i wydaj nowe hasło tymczasowe lokalnie:

```sh
systemctl --user stop sonic-archive.service
python3 "$HOME/sonic-archive-app/recover-admin.py" admin
systemctl --user start sonic-archive.service
```

Przy następnym logowaniu zmień je. Dla innej nazwy usługi zmień ją we wszystkich poleceniach. Start bez zalogowanego użytkownika można włączyć przez `sudo loginctl enable-linger "$USER"`. Instalator nie otwiera portów internetowych. Używaj zaufanej LAN, VPN lub HTTPS. Błędy startu sprawdzaj w dzienniku powyżej.

## Dodatki i koszty
Podstawowy serwer nie wymaga płatnego API. Uwzględnij dysk, transfer i obciążenie procesora przez wideo. Instalator nie uruchamia subskrypcji. Przed aktualizacją sprawdź źródła, niedokończone pobrania i poprzedni kosz. Zobacz [konfigurację](CONFIGURATION.pl.md).

## Aktualizacja i przywracanie
Zatrzymaj tę instancję i prywatnie skopiuj całą instalację oraz jednostkę użytkownika. Zachowaj `data/`, `instance.json` i `music/`; wymień kod po sprawdzeniu migracji. Instalator nie aktualizuje istniejącej kopii. Uruchom usługę i sprawdź dziennik. Aby wycofać zmianę, zatrzymaj usługę i odtwórz pełną kopię. Nie publikuj kopii prywatnych.

## Lokalizacja archiwum

Administrator: w źródłach muzyki wybierz folder serwera lub USB. Najpierw zamontuj zasób SMB/NFS w Linuksie. Sprawdź ścieżkę, zapisz i uruchom usługę ponownie. Indeksowanie nie przenosi plików. W nowym archiwum książki trafiają do podfolderu Audiobooks, a zarządzany zapis na NAS jest wyłączony. Aby wrócić, zresetuj wybór i uruchom usługę ponownie.

`install.py … --archive "$HOME/Music"` · [Linux / Raspberry Pi OS · SMB / NFS](CONFIGURATION.pl.md)
