# Sonic Archive – HA 0.2.7 · Instalacja

[Linux / Raspberry Pi](INSTALL.pl.md) · [SMB / NFS](CONFIGURATION.pl.md) · [Sonic Archive](GUIDE.pl.md)

## 1. Biblioteka

Administrator: otwórz Źródła muzyki → archiwum. Wybierz folder lokalny, USB lub zamontowany udział SMB/NFS. Do słuchania wybierz Tylko odczyt, do importu Odczyt i zapis, a w trybie zaawansowanym poszczególne operacje. Sprawdź, zapisz i uruchom usługę ponownie. Zmiana katalogu nie przenosi plików. API Home Assistant pozostaje tylko do odczytu.

Przykłady niżej używają `ro`. Przy imporcie zmień `ro` na `rw` przed montowaniem. Przyznaj dedykowanemu kontu NAS zapis tylko do biblioteki. W NFS sprawdź eksport oraz UID/GID. Jako użytkownik usługi wykonaj `findmnt -T /mnt/sonic-music` i `test -w /mnt/sonic-music`. Nie stosuj chmod 777. Montowanie wykonuje Linux, nie przeglądarka.

[Transmission · NAS · §5](CONFIGURATION.pl.md)

```sh
findmnt -T /mnt/sonic-music
ls -ld /mnt/sonic-music
# install.py … --archive /mnt/sonic-music
```

## 2. Tailscale · Opcjonalna sieć VPN

W Linuksie pobierz oficjalny skrypt i sprawdź go przed uruchomieniem. Otwórz odnośnik logowania. Połącz host HA i telefon z tą samą siecią Tailscale. Zezwól tylko wybranym klientom na TCP 8787. Podczas instalacji użyj IPv4 serwera w --host i --url-host. Sprawdź dostęp z hosta HA. Nie przekierowuj portów do internetu.

```sh
curl -fsSLo tailscale-install.sh https://tailscale.com/install.sh
less tailscale-install.sh
sudo sh tailscale-install.sh
sudo tailscale up
tailscale ip -4
tailscale status
```

[Tailscale Linux](https://tailscale.com/kb/1031/install-linux) · [Access](https://tailscale.com/kb/1018/acls)

## Home Assistant 0.2.7


Serwer czyta muzykę z dysku lub NAS. Integrację instaluje się w działającym Home Assistant (HA). Nie kopiuj muzyki do HA. Nie instaluj ponownie działającego serwera. Masz już integrację? Przejdź do sekcji 8.

[Ubuntu / Raspberry Pi · Server 0.2.7](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/INSTALL.pl.md) · [NAS / SMB / NFS](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/CONFIGURATION.pl.md) · [Tailscale](https://github.com/Oleksandr50/sonic-archive/blob/v0.2.7/docs/HA.pl.md)

1. Jako administrator HA otwórz Ustawienia → System → Kopie zapasowe. Utwórz i pobierz kopię. Sprawdź wersję HA.
2. Odtwórz utwór w bibliotece Sonic. Jeśli jest pusta, dodaj folder i poczekaj na indeksowanie.
3. W Ustawienia → Urządzenia i usługi → Encje znajdź `media_player.…`. Jeśli go nie ma, dodaj integrację odtwarzacza, np. Google Cast.

## 2. Serwer: tworzenie tokenu

1. Jako administrator otwórz Profile w Sonic. Utwórz zwykłego użytkownika HomeAssistant. W oknie prywatnym zaloguj się na to konto i zmień hasło tymczasowe. Wróć do administratora, rozwiń uprawnienia użytkownika, włącz odtwarzanie sieciowe i zapisz. Nowe konta mają je wyłączone, stare zachowują dostęp. Przesyłanie, torrenty, przenoszenie do kosza, przywracanie i trwałe usuwanie wymagają oddzielnych uprawnień magazynu i profilu. HA ich nie potrzebuje.

2. W Profilach kliknij Home Assistant → wybierz konto → pozostaw muzykę i wizualizacje. Historia i ulubione są opcjonalne. Wybierz 30, 90, 365 dni lub bezterminowo i utwórz klucz. Skopiuj go teraz, wyświetli się tylko raz. Przy wymianie najpierw podłącz nowy klucz w HA, potem odwołaj tutaj stary.

## 3. Adres serwera

Sprawdź wykryty adres lub wpisz `http://192.168.1.10:8787` z IP serwera. Zaznacz LAN tylko w zaufanej sieci: HTTP przesyła klucz bez szyfrowania. Nie otwieraj portu na internet. VPN jest opcjonalny. Dla wykrywania w Ubuntu przed uruchomieniem Sonic można wykonać `sudo apt install python3-zeroconf python3-ifaddr`.

## 4. Marketplace → Add from link

1. Otwórz Ustawienia → Marketplace → Add from link. Przeczytaj ostrzeżenie.
2. Wklej adres repozytorium poniżej, nie ZIP. Wybierz Add.
3. Jeśli trzeba, połącz GitHub, sprawdź aplikację i uprawnienia, wróć do HA. W razie potrzeby powtórz dodawanie. Nie używaj tokenu Sonic.
4. Wybierz Integration, jeśli pojawi się wybór. Sprawdź Sonic Archive, Oleksandr50 i 0.2.7. Wybierz Install i uruchom HA ponownie.

```text
https://github.com/Oleksandr50/sonic-archive
```

Po instalacji z Marketplace uruchom HA ponownie i przejdź do sekcji 6. Nie instaluj dodatkowo ZIP.

## 5. ZIP · HA OS / Container

Alternatywa dla Marketplace. Wybierz jedną metodę. Pobierz ZIP i rozpakuj na komputerze. Znajdź `sonic_archive` w `custom_components`.

[sonic-archive-ha-0.2.7.zip](https://github.com/Oleksandr50/sonic-archive/releases/download/v0.2.7/sonic-archive-ha-0.2.7.zip)

```text
SHA-256: 96a4f863931d8ba6d5445ab419a3ff00f3ef8f0e1139f9c548114c6bfb56b4d8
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

Zezwól na telewizor i głośnik w opcjach integracji. Na panelu wybierz wyjście audio, telewizor i efekt. Ten sam telewizor na obu wyjściach daje obraz i dźwięk, osobny głośnik oznacza obraz bez dźwięku na TV. Jeśli brak efektów, sprawdź odtwarzanie sieciowe i utwórz klucz z wizualizacjami. Widok folderów pomija katalog techniczny torrenta bez przenoszenia plików.

![Sonic Archive · Folders](screenshots/ha.png)

Uruchom utwór z listy i otwórz Kolejkę odtwarzacza. Kliknij wiersz, aby przejść do utworu. ♫ oznacza bieżący utwór. Losowanie nie przerywa utworu. Powtarzanie: wszystko → jeden → wyłączone. Kolejka dotyczy Sonic. Automatyczne przejście wymaga informacji o stanie odtwarzacza.

## 8. Aktualizacje i diagnostyka

- **Brak dźwięku:** głośnik musi widzieć wewnętrzny adres HA w Ustawienia → System → Sieć, nie `127.0.0.1`.
- **Brak panelu:** sprawdź uprawnienia, menu boczne, Ctrl+F5 i dzienniki `sonic_archive`.
- **401:** skonfiguruj ponownie z nowym tokenem. Sprawdź odtwarzanie i udostępnianie, potem unieważnij stary token. **403:** sprawdź uprawnienia.
- **Aktualizacja:** wykonaj kopię, użyj Update lub wymień cały folder ręcznej instalacji po zapisaniu go poza `custom_components`. Uruchom HA ponownie. Aby cofnąć zmianę, przywróć poprzedni folder i uruchom HA ponownie.
- **Usuwanie:** usuń wpis integracji, następnie pakiet Marketplace lub wyłącznie folder komponentu. Uruchom HA ponownie i unieważnij zbędny token. Zachowaj muzykę.
