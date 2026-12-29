# Sonic Archive 0.2.3 · Od instalacji do pierwszego utworu

**Zacznij tutaj, jeśli jeszcze nie masz programu.** Przykład: serwer z Ubuntu 22.04 lub 24.04, laptop z Windows i telefon w jednej sieci domowej. Zainstalujesz program na serwerze, otworzysz odtwarzacz na laptopie i prześlesz jeden utwór. Nie potrzebujesz NAS, Transmission, Dockera, Home Assistant ani abonamentu.

Przygotuj internet na serwerze, zwykłe konto Linux z dostępem do `sudo` oraz plik MP3 lub FLAC. Dla Debiana i 64-bitowego Raspberry Pi OS sprawdź poniżej Python 3.10+ i systemd. **Tej wersji nie instalowano na fizycznym Raspberry Pi.** Jeśli Sonic Archive już działa, pomiń kreator i przeczytaj ostatnią sekcję.

## 1. Otwórz terminal na serwerze

**Na pulpicie Ubuntu:** naciśnij Ctrl+Alt+T. **Z Windows:** jeśli na serwerze działa SSH, otwórz PowerShell. Zastąp `alex` nazwą użytkownika Linux, a `192.168.1.50` adresem serwera z listy urządzeń routera. Przy pierwszym połączeniu sprawdź odcisk klucza serwera przed akceptacją. Jeśli nie masz SSH, użyj terminala Ubuntu i pomiń to polecenie.

```sh
ssh alex@192.168.1.50
```

**Kolejne polecenia wykonuj w Linuksie**, nie w lokalnym PowerShell. Kopiuj po jednym bloku, naciśnij Enter i poczekaj na powrót znaku zachęty. W razie błędu zatrzymaj się. `cd` zmienia katalog, `pwd` pokazuje bieżący katalog, a `$HOME` oznacza katalog domowy. Nie zastępuj tych nazw.

```sh
cd "$HOME"
whoami
pwd
hostname -I
df -h "$HOME"
```

Oczekiwany wynik to nazwa użytkownika, np. `alex`, następnie `/home/alex`. Jeśli widzisz `root`, wpisz `exit` i zaloguj się jako zwykły użytkownik. Zapisz adres sieci domowej. Sprawdź wolne miejsce w kolumnie `Avail`.

## 2. Zainstaluj wymagane pakiety

W katalogu domowym zaktualizuj listę pakietów. `sudo` może poprosić o **hasło użytkownika Linux**. Podczas pisania nie widać liter ani gwiazdek. To normalne. Naciśnij Enter.

```sh
sudo apt update
```

Teraz zainstaluj pakiety. Sprawdź listę i potwierdź zgodnie z komunikatem `apt`. Python uruchamia serwer, FFmpeg i FFprobe obsługują dźwięk, curl i certyfikaty służą do pobierania, tar i gzip do rozpakowania, coreutils do weryfikacji pliku, iproute2 do sprawdzania portu. Podstawowa instalacja nie wymaga `pip`.

```sh
sudo apt install python3 ffmpeg curl ca-certificates tar gzip coreutils iproute2 tzdata
```

```sh
python3 --version
command -v ffmpeg ffprobe curl tar gzip sha256sum ss
systemctl --user list-units --type=service --no-pager
ss -H -ltn 'sport = :8787'
```

Potrzebujesz Pythona 3.10 lub nowszego, ścieżek do wszystkich programów i listy usług bez błędu połączenia. **Brak wyniku ostatniej komendy to dobry znak:** port 8787 jest wolny. Jeśli widzisz `LISTEN`, nie zatrzymuj cudzej usługi. Sprawdź tak samo `8788` i używaj wolnego portu w dalszych krokach.

## 3. Utwórz osobny katalog pobierania

```sh
cd "$HOME" && mkdir sonic-download-0.2.3 && cd sonic-download-0.2.3 && pwd
```

Dla `alex` wynikiem będzie `/home/alex/sonic-download-0.2.3`. To miejsce **tylko na pliki instalacyjne**. `File exists` zatrzymuje polecenie. Nie usuwaj katalogu. Jeśli wznawiasz własną instalację, wpisz `cd "$HOME/sonic-download-0.2.3"` i sprawdź zawartość przez `ls -lh`. Nie rozpakowuj na istniejącą kopię.

## 4. Pobierz i sprawdź serwer

Wykonaj cały blok w jednym terminalu. Pobierze archiwum serwera i sumę kontrolną z GitHub. Nie wybieraj ZIP wtyczki ani „Source code”.

```sh
cd "$HOME/sonic-download-0.2.3" &&
base=https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.3 &&
curl -fLO "$base/sonic-archive-0.2.3.tar.gz" &&
curl -fLO "$base/sonic-archive-0.2.3.tar.gz.sha256" &&
sha256sum -c sonic-archive-0.2.3.tar.gz.sha256
```

Kontynuuj tylko po komunikacie `sonic-archive-0.2.3.tar.gz: OK` lub jego odpowiedniku. `FAILED` oznacza uszkodzony lub niezgodny plik. Nie uruchamiaj go. Pobierz oba pliki ponownie.

## 5. Rozpakuj archiwum i przejdź do katalogu instalatora

```sh
cd "$HOME/sonic-download-0.2.3" &&
tar -xzf sonic-archive-0.2.3.tar.gz &&
cd sonic-archive-0.2.3 && pwd && ls install.py easy.py VERSION
```

Powinny pojawić się `install.py`, `easy.py` i `VERSION`. Nie uruchamiaj Sonic Archive przez `sudo`. Instalator sam utworzy katalog programu **obok katalogu pobierania**, a nie w nim.

## 6. Uruchom kreator i odpowiedz na pytania

```sh
cd "$HOME/sonic-download-0.2.3/sonic-archive-0.2.3" && python3 install.py --wizard
```

Odpowiadaj po kolei. Sam Enter zatwierdza wartość w nawiasach. Przykład dotyczy telefonu i komputera w **zaufanej** sieci domowej. HTTP nie szyfruje haseł. W sieci współdzielonej wybierz tryb lokalny i bezpieczne połączenie.

1. **Język:** wpisz `pl` i naciśnij Enter.
2. **Katalog instalacji:** Enter. Dla `alex` to `/home/alex/sonic-archive-app`. Nie twórz go wcześniej.
3. **Muzyka:** Enter pozostawia `-` i tworzy `music`. Jeśli masz muzykę, wpisz pełną ścieżkę, np. `/home/alex/Music`, bez cudzysłowów, `~` i `$HOME`. Najpierw sprawdź montowanie USB lub NAS. Pliki nie są kopiowane.
4. **Dostęp:** `2` dla telefonu lub laptopa. `1` tylko dla serwera, bez pytania o IP.
5. **IPv4:** porównaj z krokiem 1. Jeśli widzisz adres Dockera lub innej sieci, wpisz domowy adres serwera. Nie wpisuj adresu telefonu ani routera.
6. **Port:** Enter dla wolnego `8787`.
7. **Autostart:** `2` dla serwera bez monitora. `1` uruchamia po zalogowaniu do Linuksa, `0` oznacza start ręczny po restarcie. Teraz usługa uruchomi się w każdym trybie.
8. **Potwierdzenie:** sprawdź ścieżki i adres. Wpisz `1` i naciśnij Enter. Sam Enter anuluje instalację.

## 7. Zapisz dane logowania i sprawdź usługę

Nie zamykaj terminala. Znajdź `URL:`, `Login: admin` oraz `Temporary password:`. Zapisz hasło tymczasowe w menedżerze haseł. Pojawia się tylko raz. Nie wysyłaj go w czacie ani na zrzucie ekranu. To nie jest hasło Linuksa. Jeśli tych wierszy nie ma, przeczytaj komunikat instalatora zamiast ponawiać instalację.

```sh
cd "$HOME/sonic-archive-app" && pwd
systemctl --user is-active sonic-archive.service
systemctl --user is-enabled sonic-archive.service
loginctl show-user "$USER" -p Linger
```

Dla opcji 2 oczekuj `active`, `enabled`, `Linger=yes`. Dla 0 działająca usługa może mieć `disabled`. Tylko jeśli wybrano 2 i widzisz `Linger=no`, następne polecenie pozwoli uruchamiać usługi użytkownika przed logowaniem. Dotyczy wszystkich usług tego konta. Uzyskaj zgodę administratora. Sprawdź `Linger=yes`.

```sh
sudo loginctl enable-linger "$USER"
loginctl show-user "$USER" -p Linger
```

## 8. Otwórz odtwarzacz na telefonie lub w Windows

1. Połącz się z tą samą siecią domową, nie z Wi-Fi dla gości. W pasku adresu przeglądarki wpisz **dokładny URL z kroku 7**, np. `http://192.168.1.50:8787/`. Nie szukaj go w Google i nie przekierowuj portu na routerze.
2. W trybie 1 otwórz `http://127.0.0.1:8787/` na serwerze. Na telefonie ten adres oznacza telefon. Dostęp z Windows w trybie 1 opisano poniżej.
3. Wybierz język. Wpisz `admin` i hasło tymczasowe. Ustaw nowe, unikalne hasło o długości 12–256 znaków i zaloguj się ponownie. Pusta biblioteka na tym etapie jest normalna.

**Tylko tryb 1 z SSH:** w Windows otwórz drugie okno PowerShell i zmień nazwę oraz IP jak w kroku 1. Pozostaw okno otwarte i wejdź na `http://127.0.0.1:18787/` na tym komputerze. Jeśli port serwera jest inny, zmień tylko `8787` po prawej.

```sh
ssh -N -L 127.0.0.1:18787:127.0.0.1:8787 alex@192.168.1.50
```

## 9. Prześlij jeden utwór z Windows przez przeglądarkę

1. W kreatorze pierwszego folderu kliknij **Wybierz folder**. Jeśli go zamknięto, otwórz **Źródła muzyki** jako `admin`.
2. Dla wbudowanej biblioteki pozostaw folder `music`. U użytkownika `alex` to `/home/alex/sonic-archive-app/music`. **Nie wpisuj `C:\Music`**: serwer widzi katalogi Linuksa, nie dyski Windows.
3. Aby przesyłać pliki przez przeglądarkę, wybierz odczyt i zapis. Ten tryb pozwala też używać kosza i przywracać pliki. Aby zezwolić tylko na przesyłanie, wybierz tryb zaawansowany i zaznacz tylko przesyłanie. Pozostaw Transmission wyłączone. Sprawdź folder i po pomyślnej kontroli zapisz ustawienia.
4. Wróć do terminala Linux z kroku 1. Następne polecenia restartują tylko Sonic Archive i przerwą odtwarzanie.

```sh
systemctl --user restart sonic-archive.service &&
systemctl --user is-active sonic-archive.service
```

Po `active` odśwież stronę i w razie potrzeby zaloguj się ponownie. W sekcji Pobieranie wybierz muzykę, kopiowanie na serwer i jeden plik MP3 z Windows. Poczekaj na zakończenie importu. **Indeksowanie bez kopiowania** działa tylko w bieżącej karcie. Dla zwykłego użytkownika przyznaj też prawo przesyłania w profilach i zaloguj się ponownie na to konto.

## 10. Sprawdź, czy muzyka została zapisana

W źródłach muzyki kliknij Skanuj bibliotekę i zaczekaj na zakończenie indeksowania. Zmniejsz głośność, wybierz odtwarzanie na tym urządzeniu i kliknij Odtwórz pierwszy utwór. Wyszukaj swój utwór po tytule. Zamknij kartę, otwórz stronę ponownie i sprawdź, czy utwór pozostał. Teraz możesz dodać pozostałe albumy.

## 11. Jeśli muzyka jest już na USB lub NAS

Zamiast przesyłania wybierz istniejący folder. Linux musi widzieć dysk przed startem Sonic. W terminalu zastąp przykładową ścieżkę własną. `findmnt` ma pokazać właściwy dysk lub udział, a `ls` znane albumy. Jeśli widzisz jedynie dysk systemowy albo pusty katalog zamiast kolekcji, nie zapisuj i nie skanuj. Najpierw zamontuj udział według instrukcji SMB/NFS poniżej.

```sh
folder=/mnt/sonic-music
findmnt -T "$folder"
ls -la "$folder"
```

Wybierz folder lokalny dla USB lub SMB/NFS dla dysku sieciowego. Sprawdź ścieżkę i zacznij w trybie tylko do odczytu. Zapisz, uruchom usługę ponownie jak w kroku 9 i powtórz krok 10. Zmiana ścieżki nie przenosi plików. Przesyłanie wymaga zapisu na NAS, montowania `rw`, praw konta usługi Linux i uprawnień w aplikacji. Nie używaj `chmod 777`.

## 12. Gdy coś nie działa

- `Failed to connect to bus`: zaloguj się bezpośrednio przez SSH jako zwykły użytkownik, nie przez `sudo su`. Nie uruchamiaj instalatora jako root.
- `No such file or directory`: sprawdź `pwd` i wróć do kroku 5. Pobrany katalog zawiera archiwum, rozpakowany zawiera `install.py`, a roboczy `run.py` i dane.
- Strona niedostępna: sprawdź `active`, IP i port. Jeśli po restarcie zmienił się IP, zarezerwuj w routerze poprzedni adres dla serwera. Nie wyłączaj zapory.
- Dla ręcznego startu po restarcie wpisz `systemctl --user start sonic-archive.service`. Polecenia diagnostyczne są poniżej. Przed wysłaniem dziennika usuń dane prywatne.

```sh
systemctl --user status sonic-archive.service --no-pager
journalctl --user -u sonic-archive.service -n 40 --no-pager
```

**Tylko w razie utraty hasła administratora.** Jako właściciel instalacji zatrzymaj usługę, wygeneruj hasło tymczasowe i uruchom usługę ponownie. To przerwie odtwarzanie i zastąpi stare hasło. Zapisz nowe hasło i powtórz krok 8.

```sh
cd "$HOME/sonic-archive-app" &&
systemctl --user stop sonic-archive.service &&
python3 recover-admin.py admin
systemctl --user start sonic-archive.service
```

## 13. Co zachować i co dalej

**Instalator nie aktualizuje istniejącej kopii.** Zachowaj `~/sonic-archive-app`. Przed aktualizacją zatrzymaj usługę i wykonaj prywatną kopię całego katalogu, w tym `data`, `instance.json`, `music`, oraz pliku `~/.config/systemd/user/sonic-archive.service`. Muzykę z innego dysku zabezpiecz osobno. Sprawdź kopię przed wymianą kodu. Przywracaj program i dane z tej samej wersji.

[USB / SMB / NFS · Transmission §5](CONFIGURATION.pl.md) · [Home Assistant / Tailscale](HA.pl.md) · [Podręcznik użytkownika](GUIDE.pl.md)
