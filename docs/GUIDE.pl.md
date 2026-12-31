# Pomoc · Sonic Archive 0.2.7

Wybierz profil i urządzenie, a następnie rozpocznij odtwarzanie. Dostępne funkcje zależą od uprawnień i konfiguracji serwera.

## Logowanie i profile

Przy pierwszym logowaniu zmień hasło tymczasowe i zaloguj się ponownie. Język, ulubione, historia i playlisty należą do profilu. Przed wylogowaniem poczekaj na zapisanie zmian. Nowe konta tworzy administrator.

## Logowanie na telefonie

Na własnym urządzeniu zaznacz przy logowaniu „Ufaj tej przeglądarce do 06:00”. Otwórz ponownie ten sam adres w tej samej przeglądarce lub aplikacji z ekranu głównego. Sesja wygasa o najbliższej 06:00 w strefie czasowej z chwili logowania. Słuchanie muzyki nie przedłuża sesji. Wylogowanie w sekcji Profile cofa zaufanie we wszystkich kartach tej przeglądarki. Po usunięciu danych witryny, zmianie hasła lub restarcie serwera zaloguj się ponownie. Nie zaznaczaj tego pola na wspólnym urządzeniu. Opcja jest domyślnie wyłączona. Użyj HTTPS, localhost lub bezpośredniego adresu IPv4 Tailscale. W zwykłej sieci LAN przez HTTP pole jest ukryte. Nie używaj okna prywatnego.

## Menu i wygląd

Otwórz Profile → Personalizacja. Wybierz pełne, proste lub własne menu, zaznacz sekcje i zapisz zmiany. Profile są zawsze dostępne. Zmiana wyglądu między Classic a Modern nie przerywa muzyki ani nie zmienia uprawnień.

## Wyszukiwanie i foldery

Szukaj według tytułu, wykonawcy lub albumu. Przełączaj widok siatki i listy. Odtwórz folder lub pojedynczy utwór. Jeśli brakuje nowych plików, poproś administratora o odświeżenie indeksu i poczekaj na zakończenie skanowania.

## Kolejka i playlisty

Dodaj utwory do kolejki lub zapisz je jako playlistę. Serce dodaje utwór do ulubionych. Każde urządzenie ma własną kolejkę, tryb losowy i powtarzanie. Pozycja zapisana w przeglądarce nie zastępuje playlisty. Miksy zależą od historii słuchania.

## Audiobooki

Jeden folder to jedna książka. Rozdziały są odtwarzane według nazw plików, bez losowania i powtarzania. Wybierz Wznów, aby wrócić do zakładki profilu. Przed zamknięciem karty wstrzymaj odtwarzanie. Zamknięta karta nie zapisuje postępu na głośniku.

## Telewizor i głośniki

Administrator wyszukuje i zapisuje urządzenie. Wybierz wyjście i naciśnij ▶. Pauza w Sonic kończy sesję Cast i zapisuje pozycję. Aby połączyć się ponownie, naciśnij ▶ w Sonic. Po zatrzymaniu serwer nie odpytuje urządzenia w tle. Ponów wyszukiwanie, aby sprawdzić dostępność. Jeśli urządzenie się wybudza, sprawdź inne aplikacje i starsze serwery.

## Telefon i głośność

Jeśli przeglądarka blokuje regulację, użyj przycisków telefonu. Po rozmowie lub zablokowaniu ekranu w razie potrzeby naciśnij ▶. Odświeżenie strony zatrzymuje lokalne odtwarzanie. Przewijanie zależy od formatu i odbiornika.

## Pliki lokalne i USB

W sekcji pobierania wskaż miejsce docelowe i wybierz pliki lub folder w przeglądarce. Indeksowanie bez kopiowania pozwala słuchać na tym urządzeniu tylko w bieżącej karcie. Nie odłączaj nośnika. Po odświeżeniu lub wylogowaniu wybierz pliki ponownie. Stały import wymaga prawa zapisu.

## Torrenty i Transmission

Wybierz muzykę lub książki, a następnie plik .torrent. Jeśli pobieranie stoi, sprawdź komunikat, liczbę osób udostępniających i wolne miejsce. Duplikat nie tworzy drugiego zadania. Usunięcie ze wspólnej kolejki po potwierdzeniu dotyczy też innych klientów, ale nie usuwa plików.

## Katalog i kosz

Zmiany nazw i łączenie wpisów są widoczne dla wszystkich i nie zmieniają tagów plików. Błędne decyzje można cofnąć w dzienniku. Przeniesienie do kosza, jeśli jest dostępne, przenosi oryginał. Przed przywróceniem zwolnij pierwotną nazwę. Nie odłączaj NAS podczas operacji.

## Instalacja i aktualizacja

Nowa instalacja wymaga Pythona, FFmpeg i usługi systemd użytkownika. Administrator: sprawdź docs/INSTALL.pl.md i docs/CONFIGURATION.pl.md w pakiecie. Przed aktualizacją zabezpiecz kod, usługę i prywatną kopię danych zatrzymanej instancji. Instalator nie aktualizuje istniejącego katalogu. Nie przenoś kont testowych do produkcji.

## Lokalizacja archiwum

Administrator: otwórz Źródła muzyki → archiwum. Wybierz folder lokalny, USB lub zamontowany udział SMB/NFS. Do słuchania wybierz Tylko odczyt, do importu Odczyt i zapis, a w trybie zaawansowanym poszczególne operacje. Sprawdź, zapisz i uruchom usługę ponownie. Zmiana katalogu nie przenosi plików. API Home Assistant pozostaje tylko do odczytu.

## Okładki

Otwórz Porządkuj bibliotekę → Okładki. Okładki albumów i folderów są wspólne. Serwer szuka obrazów cover, folder lub front (JPEG, PNG lub WebP), a następnie grafik osadzonych w utworach. Folder z jednym albumem może przejąć jego okładkę. Po dodaniu obrazu ponów wyszukiwanie lokalne. Wybór ręczny ma pierwszeństwo, a reset przywraca automatykę. Wybierz album i kliknij „Szukaj w internecie”, aby wysłać do Deezer lub MusicBrainz / Cover Art Archive tylko ID wydania lub tytuł albumu i wykonawcę. Sprawdź podgląd przed zapisaniem. Możesz też wybrać istniejącą okładkę lub przesłać obraz do 2 MB. Okładki playlist są prywatne. Pliki audio pozostają bez zmian. Jako administrator wybierz serwis w sekcji „Brakujące okładki albumów” i kliknij „Znajdź brakujące okładki w internecie”. Sprawdź podglądy, zaznacz właściwe wydania i zapisz je przed przejściem do kolejnej grupy (do 25 albumów). Zatrzymanie wstrzymuje kolejne zapytania. Po wyjściu z panelu niezapisane podglądy znikną.

## Okładki lokalne i opcjonalne wyszukiwanie w internecie

Umieść cover.jpg, folder.png lub front.webp obok utworów i ponów wyszukiwanie lokalne. Pierwsze skanowanie może potrwać dłużej na Raspberry Pi. Jeśli okładki nadal nie ma, sprawdź tytuł i wykonawcę albumu, zmień serwis lub prześlij właściwy obraz. Dla folderu z kilkoma albumami wybierz okładkę ręcznie. Reset usuwa wybór, a nie plik.

## Wizualizacja na TV

Jako administrator otwórz Urządzenia odtwarzające i wybierz zapisany ekran Cast. W sekcji Wizualizacja na TV wybierz widmo z odbiciem, neonowy retrowave, płynne wstęgi, geometryczny kalejdoskop, oscyloskop analogowy lub galaktykę spiralną. Sprawdź podgląd i uruchom następny utwór. Każdy ekran zapamiętuje własny efekt. Wszystkie wizualizacje działają w HD (1280 × 720). Przed przewijaniem wstrzymaj odtwarzanie. Aby słuchać samego dźwięku, wyłącz wizualizację. Głośniki nie mają tego menu.

## Pierwszy album w pięciu krokach

1. Zaloguj się jako administrator. 2. W źródłach muzyki sprawdź aktywną ścieżkę na serwerze. 3. Umieść tam mały album testowy, odśwież indeks i poczekaj na koniec skanowania. 4. W albumach wyszukaj wykonawcę i otwórz album. 5. Wybierz odtwarzanie lokalne i uruchom pierwszy utwór. Sprawdź kolejność w kolejce przed przełączeniem na głośnik.

## Wspólny komputer

W profilach utwórz oddzielne konto słuchacza dla każdej osoby. Pełne menu przywraca ukryte sekcje. Jeśli funkcji nadal nie ma, sprawdź rolę i ustawienia serwera. Anuluj odrzuca niezapisane zmiany menu. Po przywróceniu ustawień domyślnych zapisz je. Wyloguj się przed oddaniem urządzenia.

## Powrót do odtwarzacza

Wstrzymaj i chwilę poczekaj przed zamknięciem. Otwórz ten sam adres i port w tej samej przeglądarce i profilu. Sprawdź utwór i czas, następnie wznów. Usunięcie danych witryny, tryb prywatny lub inny adres może ukryć zapisaną kolejkę. Aby słuchać na innym urządzeniu, najpierw zapisz playlistę.

## Odtwarzanie po kolei

Jeśli utwór się powtarza, wyłącz powtarzanie. Jeśli zmienia się kolejność, wyłącz losowanie i ponownie uruchom album. W Historii znajdź wczorajszy utwór i dodaj go do ulubionych. Miks to propozycja, nie kopia kolejki.

## Bluetooth i blokada ekranu

Opcja buforowania jest w profilach na tym urządzeniu. Sparuj słuchawki w ustawieniach telefonu. Wybierz odtwarzanie lokalne zamiast Cast. Jeśli strumień się zatrzymuje, spróbuj buforowania w telefonie przed rozpoczęciem albumu. Małe utwory można załadować wcześniej, duże nadal są przesyłane strumieniowo. Sprawdź przejście między utworami przy zablokowanym ekranie. Połączenia, oszczędzanie energii i uśpienie przeglądarki mogą przerwać dźwięk.

## Oczekiwanie na Cast

Po jednym naciśnięciu Dalej poczekaj na zniknięcie wskaźnika ładowania. Kolejne naciśnięcie może pominąć utwór. Jeśli dźwięk i pozycja się różnią, zapisz godzinę, zatrzymaj odtwarzanie w Sonic, sprawdź wyjście i uruchom ponownie. Gdy działa tylko dźwięk, wyłącz efekty i sprawdź kolejny utwór.

## Przed zgłoszeniem problemu

Otwórz Profile → Diagnostyka odtwarzania. Przed odświeżeniem skopiuj diagnostykę odtwarzania. Podaj przeglądarkę, wyjście, czas UTC i kroki. Porównaj pos_s (pozycja) z ahead_s (sekundy w buforze). Samo stalled nie oznacza zatrzymania. Usuń dane osobowe. Nie wysyłaj haseł, ciasteczek ani linków do mediów.

## O Sonic Archive

Autor programu: Oleksandr Mazka (GitHub: Oleksandr50). Kontakt: amazka@gmail.com

## Uprawnienia · Transmission

W Profilach rozwiń uprawnienia. Oddzielnie przyznaj przesyłanie, dodawanie torrentów, zarządzanie własnymi zadaniami, przenoszenie do kosza, przywracanie i trwałe usuwanie. Po zapisie użytkownik loguje się ponownie. Operacje muszą być także dozwolone dla biblioteki. Trwałe usuwanie dotyczy wspólnego kosza i jest nieodwracalne. Przyznaj je wyłącznie zaufanym osobom. Testuj na kopii: Foldery → Edytuj → Usuń → Kosz → Przywróć. Włącz Transmission w formularzu, wpisz port lokalny i sprawdź. W trybie zaawansowanym włącz dodawanie i zarządzanie. Zapisz i zrestartuj Sonic. W Pobranych wybierz cel i dodaj dozwolony plik .torrent z audio. Magnet nie jest obsługiwany. Sprawdź indeks. Oryginał zostaje w `data/incomplete`; zaplanuj miejsce na dwie kopie. Usunięcie zadania zachowuje pliki. Limity ustaw w Transmission.
