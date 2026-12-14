# Instalacja w Ubuntu — Sonic Archive v0.1.0

Raspberry Pi 5 przetestowano z Ubuntu 24.04 ARM64, Pythonem 3.12.3, FFmpeg 6.1.1 i sesją systemd użytkownika. Instalator Linux jest wspólny dla x86-64 i ARM64. Na Pi sprawdzono instalację, zmianę hasła przy pierwszym logowaniu, uprawnienia, indeksowanie WAV i transmisję HTTP 206. Test sprzętowy nie obejmował Raspberry Pi OS, NAS, USB, Transmission ani urządzeń audio.

## Wymagania i pobieranie
Sprawdzono Ubuntu 22.04, Python 3.10, FFmpeg oraz zwykłe konto z sesją systemd użytkownika (np. przez SSH). Pobierz **oba** pliki `sonic-archive-0.1.0.tar.gz` i `sonic-archive-0.1.0.tar.gz.sha256` z zasobów wydania v0.1.0 tego repozytorium do jednego pustego katalogu. Zasoby będą dostępne po publikacji wydania. Polecenia wykonuj w tym katalogu. Suma musi dać OK przed rozpakowaniem; w przeciwnym razie przerwij. Suma wykrywa uszkodzenia, ale nie potwierdza wiarygodności źródła.

## Weryfikacja i instalacja
```sh
sudo apt update
sudo apt install python3 ffmpeg
sha256sum -c sonic-archive-0.1.0.tar.gz.sha256
tar -xzf sonic-archive-0.1.0.tar.gz
python3 sonic-archive-0.1.0/install.py --directory "$HOME/sonic-archive-app" --port 8787 --url-host YOUR_SERVER_ADDRESS
```

Zastąp YOUR_SERVER_ADDRESS rzeczywistym adresem LAN lub nazwą Ubuntu. Python uruchamiaj **bez sudo**. Wybierz wolny port. Druga instancja wymaga też innego katalogu i `--service-name sonic-archive-test`. Instalator odrzuca zajęte porty i obce katalogi. Powtórzenie identycznej komendy zachowuje dane i hasła; nie aktualizuje kodu.

## Pierwsze logowanie i muzyka
Instalator wyświetla **jednorazowo w terminalu** URL, login `admin` oraz losowe hasło tymczasowe o długości 48 znaków. Zachowaj je prywatnie. Otwórz URL na komputerze lub telefonie w LAN, wybierz język i zaloguj się. Ustaw inne hasło (12–256 znaków); do tego czasu pozostałe operacje API są blokowane. Stare hasło i sesja tracą ważność. Zaloguj się ponownie nowym hasłem.

Biblioteka jest pusta. Umieść własne nagrania w `$HOME/sonic-archive-app/music` lub dodaj istniejący folder dostępny dla serwera przez Źródła muzyki. Uruchom indeksowanie, wpisz tytuł w polu wyszukiwania i odtwórz przez „Ten telefon”. W Profilach/Użytkownikach administrator tworzy zwykłe konta, a następnie może nadać rolę administratora, resetować hasła i wyłączać konta. Ostatni aktywny administrator jest chroniony. Playlisty, ulubione i historia są osobne dla każdego konta.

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
Lokalne odtwarzanie, indeksowanie i wyszukiwanie nie wymagają kluczy ani opłat. Wzbogacanie online jest **domyślnie wyłączone**; MusicBrainz i okładki wymagają zgody oraz prawdziwego kontaktu opiekuna. MusicBrainz jest bezpłatny bez klucza do użytku niekomercyjnego; sprawdź warunki komercyjne. Okładki mają osobne prawa. LiteLLM jest niezależnie wyłączony; po skonfigurowaniu modelu i zezwoleniu na zapytania dostawca może naliczać opłaty. Cast potrzebuje opcjonalnych pakietów pip, Transmission osobnego lokalnego demona, Arylic zgodnego urządzenia. USB/NAS i zarządzanie plikami wymagają osobnej konfiguracji. [Konfiguracja](CONFIGURATION.md), [zależności](../THIRD_PARTY_NOTICES.md).

## Aktualizacja i przywracanie
Zatrzymaj tę instancję i prywatnie skopiuj całą instalację oraz jednostkę użytkownika. Zachowaj `data/`, `instance.json` i `music/`; wymień kod po sprawdzeniu migracji. Instalator nie aktualizuje istniejącej kopii. Uruchom usługę i sprawdź dziennik. Aby wycofać zmianę, zatrzymaj usługę i odtwórz pełną kopię. Nie publikuj kopii prywatnych.
