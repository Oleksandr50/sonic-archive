# Sonic Archive – HA 0.2.2 · Instalacja

[Linux / Raspberry Pi](INSTALL.pl.md) · [SMB / NFS](CONFIGURATION.pl.md) · [Sonic Archive](GUIDE.pl.md)

## 1. Biblioteka

Użyj katalogu music lub najpierw zamontuj udział SMB/NFS tylko do odczytu na serwerze. Polecenia i dane dostępowe opisuje instrukcja konfiguracji poniżej. Sprawdź montowanie i odczyt pliku jako użytkownik usługi. Przy pierwszej instalacji dodaj poniższą opcję dla zewnętrznej biblioteki. Umieść Audiobooks w wybranym katalogu. Nie kopiuj muzyki do HA.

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

## 3. API v1

W profilach utwórz zwykłego użytkownika HomeAssistant. Zrób kopię instance.json i ustaw api_v1 na true w głównym obiekcie, zachowując pozostałe pola. Uruchom usługę ponownie. W prywatnym terminalu wygeneruj token bez zbędnych uprawnień.

```sh
cd "$HOME/sonic-archive-app"
cp -n instance.json instance.json.pre-ha
nano instance.json  # "api_v1": true
python3 -m json.tool instance.json >/dev/null && systemctl --user restart sonic-archive.service
python3 server/api_v1.py data issue HomeAssistant 90 library stream covers playlists audiobooks favorites history
```

## 4. Home Assistant Container

Rozpakuj ZIP w katalogu konfiguracji HA i uruchom HA ponownie. Ustawienia → Urządzenia i usługi → Dodaj integrację → Sonic Archive. Wpisz nazwę, bazowy URL i token. HTTP tylko przez loopback lub IPv4 Tailscale, w innych przypadkach zaufany HTTPS. Na wspólnym hoście w trybie host użyj loopback, jeśli Sonic tam nasłuchuje.

```sh
# /config → custom_components/sonic_archive/manifest.json
unzip sonic-archive-ha-0.2.2.zip -d /path/to/ha-config
docker restart homeassistant
```

`http://127.0.0.1:8787` · `http://100.x.y.z:8787` · `https://music.example.org`

Wybierz dozwolone odtwarzacze i domyślne wyjście. Głośnik musi mieć dostęp do wewnętrznego URL HA. Wybierz menu pełne, proste lub własne i zaznacz sekcje. Auto korzysta z języka HA, ręcznie wybierz EN/PL/UK/RU. Inne języki używają angielskiego. Przyciski + i ♥ zapisują prywatne listy HA. Listy Sonic są tylko do odczytu i początkowo puste. Nie udostępniaj prywatnych list.

![Sonic Archive](screenshots/menu.png)

![Home Assistant](screenshots/ha.png)

## 5. HTTP 401 / 403

401: wymień token i zaloguj się ponownie. 403: sprawdź uprawnienia. Ważność: 1–90 dni. Po weryfikacji unieważnij stary token według ID. Przed aktualizacją zrób kopię /config i wymień tylko katalog komponentu. Aby cofnąć zmiany, przywróć poprzedni katalog, uruchom HA ponownie i unieważnij nieużywane tokeny.

```sh
python3 server/api_v1.py data list
# python3 server/api_v1.py data revoke TOKEN_ID
```
