# Sonic Archive → Home Assistant

**Instrukcja instalacji i konfiguracji**

Sonic Archive Server 0.2.3 · Integration 0.2.4 · Home Assistant ≥ 2026.12.2

## 1. Co i gdzie zainstalować

Serwer czyta muzykę z dysku lub NAS. Integrację instaluje się w działającym Home Assistant (HA). Nie kopiuj muzyki do HA. Nie instaluj ponownie działającego serwera. Masz już integrację? Przejdź do sekcji 8.

[Ubuntu / Raspberry Pi · Server 0.2.3](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/INSTALL.pl.md) · [NAS / SMB / NFS](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/CONFIGURATION.pl.md) · [Tailscale](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.3/docs/HA.pl.md)

1. Jako administrator HA otwórz Ustawienia → System → Kopie zapasowe. Utwórz i pobierz kopię. Sprawdź wersję HA.
2. Odtwórz utwór w bibliotece Sonic. Jeśli jest pusta, dodaj folder i poczekaj na indeksowanie.
3. W Ustawienia → Urządzenia i usługi → Encje znajdź `media_player.…`. Jeśli go nie ma, dodaj integrację odtwarzacza, np. Google Cast.

## 2. Serwer: tworzenie tokenu

Masz token z `library` i `stream`? Przejdź do sekcji 3. W przeciwnym razie w profilach Sonic utwórz zwykłego użytkownika `HomeAssistant`, zaloguj się i zmień hasło. W terminalu Ubuntu jako właściciel standardowej instalacji 0.2.3 wykonaj poniższe polecenia. Ostatnie włącza API i może ponownie uruchomić serwer. Uzgodnij przerwę.

```sh
cd "$HOME/sonic-archive-app" &&
ls ha_setup.py instance.json data/users.json &&
python3 ha_setup.py --login HomeAssistant --days 90 --restart
```

Jeśli `cd` lub `ls` zawiedzie, sprawdź katalog. Zapisz ID i token w menedżerze haseł. Wartość po `Bearer (shown once):` zobaczysz tylko raz. W HA wklej sam token, bez Bearer, cudzysłowów i spacji. Nie publikuj go w YAML, rozmowach ani na zrzutach. `--personal` udostępnia historię i ulubione, nie używaj przy wspólnym dostępie.

**Dlaczego 90 dni?** Sonic ogranicza czas użycia skradzionego klucza. Brak automatycznego odnowienia. Na 85. dzień zaplanuj ponowne wykonanie polecenia i zmianę klucza w HA (sekcja 8), inaczej odtwarzanie przez HA przestanie działać.

## 3. Adres serwera

**Jaki adres wybrać?** Integracja wysyła tajny klucz z każdym żądaniem. Zwykły HTTP w sieci domowej go nie szyfruje. Dlatego Sonic Archive, a nie HA, odrzuca część adresów działających w przeglądarce. Wybierz jedną opcję:

- **Ten sam komputer:** dla HA Container z siecią `host`, gdy Sonic nasłuchuje lokalnie, wpisz `http://127.0.0.1:8787`. VPN nie jest potrzebny.
- **Oddzielne urządzenia:** zamiast `https://music.example.org` wpisz własny adres HTTPS z zaufanym certyfikatem.
- **Bez HTTPS:** połącz oba urządzenia z tą samą siecią Tailscale (sekcja 1). Na Ubuntu uruchom `tailscale ip -4`. Wstaw ten IP w `http://100.101.102.103:8787`. Sonic musi nasłuchiwać na tym adresie. Sam telefon nie wystarczy.

Opcjonalny test z HA. Zmień adres przed `/api`. Port 8123 należy do HA.

```sh
curl --max-time 8 -sS -o /dev/null -w "%{http_code}\n" https://music.example.org/api/v1/status
```

Bez tokenu oczekuj **401**. To test połączenia, nie autoryzacji. **404**: sprawdź API i proxy. **000**: sprawdź sieć, port i certyfikat.

## 4. Marketplace → Add from link

1. Otwórz Ustawienia → Marketplace → Add from link. Przeczytaj ostrzeżenie.
2. Wklej adres repozytorium poniżej, nie ZIP. Wybierz Add.
3. Jeśli trzeba, połącz GitHub, sprawdź aplikację i uprawnienia, wróć do HA. W razie potrzeby powtórz dodawanie. Nie używaj tokenu Sonic.
4. Wybierz Integration, jeśli pojawi się wybór. Sprawdź Sonic Archive, Oleksandr50 i 0.2.4. Wybierz Install i uruchom HA ponownie.

```text
https://github.com/Oleksandr50/sonic-archive
```

Po instalacji z Marketplace uruchom HA ponownie i przejdź do sekcji 6. Nie instaluj dodatkowo ZIP.

## 5. ZIP · HA OS / Container

Alternatywa dla Marketplace. Wybierz jedną metodę. Pobierz ZIP i rozpakuj na komputerze. Znajdź `sonic_archive` w `custom_components`.

[sonic-archive-ha-0.2.4.zip](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.4/sonic-archive-ha-0.2.4.zip)

```text
SHA-256: bcca9f88c0a424018b1ee8f5159cdfc5caf45e3db94e6d9fba103e9778936e84
/config/custom_components/sonic_archive/manifest.json
```

**HA OS.** Przez Sambę otwórz katalog z `configuration.yaml`. Utwórz `custom_components`, jeśli go nie ma. Skopiuj cały folder `sonic_archive` i sprawdź ścieżkę powyżej. Ustawienia → System → menu zasilania → Uruchom ponownie Home Assistant.

**Container.** Wykonaj pierwsze polecenie na hoście Docker, podając nazwę kontenera. Skopiuj komponent jak wyżej do katalogu podłączonego do `/config`. Jeśli wynik jest pusty, sprawdź montowanie. Drugie polecenie wykonaj dopiero po sprawdzeniu pliku.

```sh
docker inspect homeassistant --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{println}}{{end}}'

docker restart homeassistant
```

## 6. Podłączenie i konfiguracja

1. Ustawienia → Urządzenia i usługi → Dodaj integrację → Sonic Archive.
2. Wpisz nazwę, adres z sekcji 3 i token z sekcji 2. Potwierdź zwykłe konto Sonic i wyślij formularz.
3. Otwórz konfigurację. Zezwól na głośnik. Wybierz głośnik jako wyjście audio i włącz bibliotekę w menu bocznym.
4. Wybierz Full lub w Custom zaznacz foldery, listy i ulubione. Auto używa języka HA. Zacznij od Single, głośności −1 i odpytywania co 30 s. Zapisz.
5. Testuj jako administrator. Oba przełączniki udostępniania włączaj tylko dla osobnego konta wspólnego. Listy udostępnia się oddzielnie.

## 7. Muzyka i foldery

1. W menu bocznym Sonic Archive wybierz głośnik, zmniejsz głośność, odtwórz utwór i sprawdź pauzę.
2. W folderach wybierz album. Odtwórz folder lub wybierz opcję z podfolderami. Kolejka jest tymczasowa. Poczekaj na drugi utwór: odtwarzacz musi zgłaszać ID strumienia i stan.
3. Edytuj pulpit → Dodaj kartę → Ręcznie. Zastąp ID głośnika poniżej i zapisz.

```yaml
type: custom:sonic-player
player: media_player.living_room
```

Ta wersja serwera nie obsługuje wizualizacji TV. Muzyka nie wymaga dodatkowych ustawień.

![Sonic Archive · Folders](screenshots/ha.png)

## 8. Aktualizacje i diagnostyka

- **Brak dźwięku:** głośnik musi widzieć wewnętrzny adres HA w Ustawienia → System → Sieć, nie `127.0.0.1`.
- **Brak panelu:** sprawdź uprawnienia, menu boczne, Ctrl+F5 i dzienniki `sonic_archive`.
- **401:** skonfiguruj ponownie z nowym tokenem. Sprawdź odtwarzanie i udostępnianie, potem unieważnij stary token. **403:** sprawdź uprawnienia.
- **Aktualizacja:** wykonaj kopię, użyj Update lub wymień cały folder ręcznej instalacji po zapisaniu go poza `custom_components`. Uruchom HA ponownie. Aby cofnąć zmianę, przywróć poprzedni folder i uruchom HA ponownie.
- **Usuwanie:** usuń wpis integracji, następnie pakiet Marketplace lub wyłącznie folder komponentu. Uruchom HA ponownie i unieważnij zbędny token. Zachowaj muzykę.

Po sprawdzeniu nowego klucza zastąp OLD_ID identyfikatorem starego, nie tokenem.

```sh
cd "$HOME/sonic-archive-app" && python3 server/api_v1.py data revoke OLD_ID
```
