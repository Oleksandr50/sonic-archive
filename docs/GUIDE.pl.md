# Pomoc · Sonic Archive 0.2.0

Wybierz profil i urządzenie, a następnie rozpocznij odtwarzanie. Dostępne funkcje zależą od uprawnień i konfiguracji serwera.

## Logowanie i profile

Przy pierwszym logowaniu zmień hasło tymczasowe i zaloguj się ponownie. Język, ulubione, historia i playlisty należą do profilu. Przed wylogowaniem poczekaj na zapisanie zmian. Nowe konta tworzy administrator.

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

Administrator: w źródłach muzyki wybierz folder serwera lub USB. Najpierw zamontuj zasób SMB/NFS w Linuksie. Sprawdź ścieżkę, zapisz i uruchom usługę ponownie. Indeksowanie nie przenosi plików. W nowym archiwum książki trafiają do podfolderu Audiobooks, a zarządzany zapis na NAS jest wyłączony. Aby wrócić, zresetuj wybór i uruchom usługę ponownie.

## Okładki

W porządkowaniu biblioteki otwórz Okładki. Wybierz album, folder lub playlistę i użyj istniejącej okładki albo prześlij JPEG, PNG lub WebP do 2 MB. Reset usuwa tylko przypisanie. Pliki audio pozostają bez zmian. W playlistach każdy może zmienić własne okładki.

## Wizualizacja na TV

W urządzeniach odtwarzających administrator wybiera dla zapisanego ekranu Cast widmo z odbiciem, falę światła lub zimową zorzę. Uruchom kolejny utwór. Wyłączenie oznacza sam dźwięk. Wymaga FFmpeg z H.264 i AAC. Przed przewijaniem wstrzymaj odtwarzanie. Nie włączaj na głośniku.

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
