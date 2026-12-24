# Zmiany

Opis każdej wersji trafia do wydania na GitHubie i do paska aktualizacji w programie
(sekcja `## <wersja>`).

## 2.11.2

- Zapisy z gry 27.2 (błędy „no stadium table found”): nowa biblioteka fmsave 0.24.0 znów czyta terminarz,
  tabele lig, ligi zawodników i mecze z xG. Zapisy ze starszych wersji gry działają jak dotąd.
- Pressing: udane próby pressingu na 90 minut są dostępne dla bieżącego sezonu i liczą się w SCORE (wagi były
  gotowe, brakowało danych). Zawodnicy bez tych danych mają w tym miejscu średnią pozycji.
- Taktyka z gry: gdy kopii pierwszej drużyny nie da się odczytać (gra 27.2), program bierze kopię tej samej
  taktyki przy rezerwach i mówi o tym w panelu.

## 2.11.1

- „Wagi wg testów silnika”: zamiast kolumny „Wady” zawodnicy z wadami (kluczowy atrybut poniżej 6) znikają
  z tabeli; nad tabelą widać, ilu ukryto.
- Klub → Pensje: bez wskaźnika „Pensje / saldo klubu”.
- Karta zawodnika: zamiast sekcji „Na tle twojego zawodnika” - po wybraniu zawodnika mojego klubu przy
  wykresie pizza werdykt (wzmocnienie / podobny poziom / nie wzmacnia) i różnica SCORE.

## 2.11.0

- Przełącznik „Wagi wg testów silnika” włącza też ocenę przedziałową (tabele 6-8 testu FM27: atrybut liczy się
  tak, jak działa w silniku - np. pracowitość daje prawie wszystko do 12, a wyżej nic) i kolumnę „Wady”
  (atrybuty poniżej 6, które najbardziej obniżają wygrane). Wady są też w karcie zawodnika.
- Klub → Finanse, sekcja „Pensje”: roczne wydatki na pensje, ile wyniosą po nieprzedłużeniu wygasających
  kontraktów, jaki to procent salda klubu oraz miejsce i wykres na tle ligi (pierwsze drużyny).
- Karta zawodnika: wykres pizza można porównać z wybranym zawodnikiem mojego klubu na tej pozycji.
- Lista życzeń: tagi (np. obserwować, za drogi, styczeń) i filtr po tagach.
- Nowe kolumny (np. „Wady”, „Tagi”) pojawiają się na swoim miejscu także przy zapisanym układzie tabeli.
- Przed każdym wydaniem automatyczny test: testy Pythona, ESLint i TypeScript oraz test w przeglądarce
  (ranking, karta zawodnika, filtr kolumny, dymek przy powiększeniu, lista życzeń, wszystkie karty).

## 2.10.1

- Moja kadra → Pozycje: nowa kolejność kolumn (Piłkarz, SCORE, Wiek, Minuty, Płaca / tydz., Kontrakt, Pensja do
  końca), SCORE kolorową czcionką jak w rankingu, równe kolumny we wszystkich kartach pozycji, liczby wyrównane
  do prawej.

## 2.10.0

- Usunięto personel i wyszukiwarkę personelu z karty „Klub” (zostają finanse).
- Moja kadra → Pozycje: płaca tygodniowa i pensje do końca kontraktu przy każdym zawodniku.
- Klub → Finanse: kontrakty wygasające w ciągu 12 miesięcy mają koszt pensji na 3 lata (np. przy przedłużeniu
  umowy na obecnych warunkach) i jego sumę.
- Kolejność kart: Ranking, Lista życzeń, Porównanie, Wykresy, Moja kadra, Profil drużyny, Mecze, Klub, Ligi i kraje.

## 2.9.2

- Moja kadra → Taktyka: podpisy pod żetonami wyglądają tak samo z piłką i bez piłki (nazwisko, pod nim SCORE
  na pozycji tej fazy); wcześniej bez piłki SCORE był w jednym wierszu z nazwiskiem.

## 2.9.1

- Wagi atrybutów wg testów silnika z testu FM27 (harvestgreen22, sortitoutsi.net, ok. 51 tys. meczów): mnożnik
  = 1 + wpływ atrybutu (1→18 na odsetek wygranych) / wpływ szybkości. Szybkość ×2,0 (było ×1,6), przyspieszenie
  ×1,81 (×1,6), wytrzymałość ×1,73 (×1,1), skoczność ×1,56 (×1,3), przewidywanie ×1,41 (×1,1), siła ×1,39 (×1,1),
  zwinność ×1,14 (×1,2), drybling ×1,18 (×1,15). Nowe: pracowitość ×1,37, koncentracja ×1,30, naturalna kondycja
  ×1,26, równowaga ×1,24, wykończenie ×1,17, strzały z dystansu ×1,16, determinacja ×1,15, gra głową ×1,11.
- Mnożnik ligowy Serie A bez zmian (0,86) - wycofana zmiana z 2.9.0.
- Panel filtrów: suwaki i przełączniki bez ramek.
- Wykres pizza w karcie zawodnika: większe napisy, etykiety nie nachodzą na siebie.

## 2.9.0

- Układ tabeli rankingu: kolejność i widoczność kolumn ogólnych (np. Wiek, Klub, Cena) są wspólne dla wszystkich
  pozycji - przesunięcie albo ukrycie kolumny na LO działa też na ŚO i BR. Kolumny statystyk ustawia się osobno
  dla każdej pozycji, a ukryta statystyka nie znika już na innych pozycjach.
- Szybsza tabela po zmianie filtrów: dopasowanie szerokości kolumn mierzy tylko najdłuższe teksty (wcześniej
  każdą komórkę, co blokowało stronę), a odpowiedź serwera jest o ok. jedną trzecią mniejsza.
- Lista życzeń: po powrocie z Porównania albo z innej karty tabela pokazuje aktualną listę (wcześniej zostawali
  w niej zawodnicy sprzed zmiany).
- Mecze: błąd odczytu statystyk meczów (xG, strzały) nie ukrywa już wszystkich meczów - mecze zostają z
  wynikami, a brakujące pola są puste. Program pokazuje ostrzeżenie z przyczyną.
- Dymki nad nagłówkami kolumn i okna filtrów są we właściwym miejscu przy każdym powiększeniu okna.
- Usunięto „Wartość za 2 lata”, „Zmiana wartości” i okazję „kup teraz”.
- Mnożnik ligowy Serie A: 0,867.
- fmsave 0.14.6.
- Karta zawodnika: profil statystyk na wykresie pizza jak w FM27 (wycinek = percentyl w pozycji, kolor =
  kategoria). Porównanie: wykres pizza ze słupkami zawodników w ich kolorach.
- Karta „Okazje” usunięta - jej filtry są w panelu po lewej („Okazje transferowe”, „Tylko zawodnicy z okazją”).
  „Ignoruj mnożnik ligowy” jest bezpośrednio w panelu (bez sekcji „Ustawienia wyniku”).
- Jednolity wygląd panelu filtrów: pola, suwaki, przełączniki i przyciski mają tę samą wysokość, ramkę,
  odstępy i wyrównanie.

## 2.8.1

- Sprawdzanie aktualizacji nie pokazywało nowej wersji, gdy GitHub odrzucił zapytanie (np. limit zapytań
  na adres IP albo wolne łącze), a okno „O programie” pisało wtedy „Masz najnowszą wersję”. Program
  sprawdza teraz także stronę wydań na GitHubie, a gdy obie drogi zawiodą, pokazuje powód i godzinę
  sprawdzenia zamiast fałszywej informacji.

## 2.8.0

- Nowa wyszukiwarka personelu (Klub → Wyszukiwarka personelu): personel wszystkich klubów po atrybutach
  liczbowych 1-20, z gotowymi zestawami kluczowych atrybutów stanowisk („Szukam”: trenerzy, skauci,
  analitycy, fizjoterapeuci, dyrektorzy i inni), minimum dla wybranych atrybutów, stanowiskiem,
  charakterem, wiekiem i płacą. Atrybuty personelu mają nazwy jak w grze.

## 2.7.1

- Zapisy z gry po aktualizacji 27.1 dały błąd „Zapis ma układ danych, którego program nie potrafi
  odczytać”: biblioteka fmsave 0.12.3 nie znała nowego układu danych. Program używa teraz fmsave
  0.12.6, które czyta zapisy z wersji 27.1 i nadal starsze zapisy FM27.

## 2.7.0

- Po uruchomieniu żadna kolumna nie jest posortowana (bez strzałki przy SCORE): wiersze są ułożone
  od najwyższego SCORE przez serwer, a sortowanie włącza dopiero kliknięcie nagłówka.
- Sezon statystyk działa osobno dla każdej ligi: ligi zmieniają sezon w różnych dniach (np. w lipcu
  Serie A ma już nowy sezon, a LaLiga jeszcze nie). Automatycznie: każdy zawodnik ma swój ostatni
  sezon z minutami. Zamiast „ostatni zakończony” wybierasz konkretny sezon (np. 2027/28), a pod polem
  widać, jakie sezony są użyte i dla ilu zawodników.
- Dymki z opisem przy każdym filtrze panelu bocznego.
- Taktyka: żetony zawodników tej samej wielkości z piłką i bez piłki.
- Mecze: najechanie na mecz na wykresie podświetla go w tabeli.
- Bez kolumny „Percentyl” w głównej tabeli (zostaje na karcie zawodnika).
- Role jak w FM27: role z piłką i bez piłki na każdej pozycji (np. bramkarz-libero, stoper doskakujący,
  wahadłowy do środka, pomocnik wbiegający w kanały, napastnik wracający do obrony). Nowe kolumny
  „Rola bez piłki” i „Ocena roli bez piłki”; lista ról w README.

## 2.6.0

- Spójny wygląd całej aplikacji: wspólny margines zakładek, jedna czcionka i odstępy we wszystkich
  tabelach, jedna skala nagłówków sekcji, jednakowa wysokość pól i przycisków oraz wspólne szerokości
  pól - ustawione centralnie w motywie.
- Nowe filtry kolumn (prawy przycisk na nagłówku): lista wartości występujących w kolumnie z checkboxami
  i liczbą wierszy, puste jako „(brak)”; zakres od-do dla liczb i dat; wyszukiwanie dla kolumn
  z setkami wartości (np. nazwisko).
- Szerokość kolumn dopasowana do zawartości: wąskie kolumny krótkich wartości (wiek, HG, oceny),
  pełne nazwiska, kluby, role i pozycje. Ręcznie zmieniona szerokość jest zapamiętana.
- „Sezon statystyk” w panelu bocznym: wybór sezonu statystyk dla wszystkich zakładek (automatycznie,
  bieżący, ostatni zakończony, sezon wcześniej).
- To samo zielone podświetlenie wiersza pod kursorem we wszystkich tabelach i listach.
- Mecze: kolumna „Strona” (Dom, Wyjazd, Neutralne).
- Personel: kandydaci do sztabu bez menedżerów (pierwszych trenerów) innych klubów.

## 2.5.0

- Początek sezonu: w lipcu statystyki sezonu są w zapisie wyzerowane, więc zawodnicy lig europejskich
  znikali z rankingu (np. bramkarz Osako, który miał SCORE 56). Program bierze wtedy statystyki ostatniego
  zakończonego sezonu z archiwum gry. Kolumna „Sezon statystyk” pokazuje, skąd są dane.
- Filtry w tabelach: bez ikonek w nagłówkach - filtr kolumny otwiera prawy przycisk myszy na nagłówku.
  Kolumna z aktywnym filtrem ma wyróżniony nagłówek.
- Karta zawodnika jest szersza i czytelniejsza.
- Rozwój atrybutów pokazuje tylko atrybuty, które się zmieniły, i od razu wszystkie rysuje na wykresie.
- Wykresy działają poprawnie przy każdym powiększeniu: podpowiedź jest pod kursorem, a wykres ostry.
- Mecze: wykres pokazuje średnią xG przeciw; mecz wskazany w tabeli jest podświetlony na wykresie,
  a kliknięcie punktu wskazuje mecz w tabeli.
- Finanse: nowy wykres - przepływy miesiąca (przychody w górę, wydatki w dół, transfery, wynik)
  i osobno saldo.
- Personel: sztab podzielony na drużyny (pierwsza, rezerwy, młodzież) z oceną dla każdej drużyny
  na tle ligi. „Wzmocnij obszar”: wybór obszaru i kandydaci z innych klubów zestawieni z obecnym
  członkiem sztabu.

## 2.4.0

- Usunięte „Czy przyjdzie?” (kolumna, filtr i pole na karcie zawodnika): gra liczy zainteresowanie
  zawodnika na bieżąco i nie zapisuje go w pliku, a przybliżenie z reputacji było zbyt niedokładne.
- Nowa karta Klub - Finanse: miesięczne przychody, wydatki, płace i saldo na wykresie, prognoza salda
  za 12 miesięcy, udział płac w przychodach, wolny budżet płacowy i transferowy, wygasające kontrakty.
- Klub - Personel: oceny sztabu w obszarach pracy (trening, skauting, fizjoterapia, analiza, młodzież)
  na tle ligi, luki w sztabie i kandydaci do ich uzupełnienia z innych klubów.
- Wartość za 2 lata: prognoza ceny zawodnika z wieku i typowego rozwoju w tym wieku (kolumny w rankingu
  i pole na karcie) oraz nowa okazja „kup teraz” dla dobrych zawodników, których wartość ma wyraźnie
  wzrosnąć.

## 2.3.0

- Czy przyjdzie?: nowy model. Poprzedni porównywał tylko reputację Twojego klubu i zawodnika, więc np.
  Buendía (Aston Villa) wychodził jako chętny do przejścia do Torino. Teraz liczy się też reputacja jego
  obecnego klubu i status w kadrze: zawodnicy kluczowi prawie nie przechodzą do słabszego klubu (6% ich
  transferów w karierze FM27), rezerwowi i zbędni dużo częściej. Gra liczy tekst „zainteresowany
  dołączeniem” na bieżąco i nie zapisuje go w pliku, więc to nadal przybliżenie. Karta zawodnika pokazuje
  status w kadrze i reputacje: zawodnika, jego klubu i Twojego klubu.
- Rozwój atrybutów: karta zawodnika pokazuje, jak zmieniały się jego atrybuty między migawkami historii
  (wykres i tabela zmian). Starsze migawki bez atrybutów są uzupełniane z zapisów w folderze gry.
- Nowa karta Mecze. Analiza meczów: wyniki, xG za i przeciw, punkty oczekiwane, forma, wykres xG
  i mecze wygrane lub przegrane wbrew xG. Raport o rywalu: miejsce w tabeli, forma i xG jego ostatnich
  meczów na tle Twoich, wspólne mecze i kluczowi zawodnicy.
- Szybsze wczytywanie zapisu: terminarz jest czytany raz zamiast dwóch razy.

## 2.2.0

- Ocena pod rolę FM: kolumny Rola FM i Ocena roli (1-20) z atrybutów zawodnika, na wzór ról z gry
  (atrybuty kluczowe i zalecane). Domyślnie najlepsza rola na pozycji; w panelu można wybrać konkretną
  rolę. Karta zawodnika pokazuje oceny we wszystkich rolach pozycji.
- Wagi atrybutów wg testów silnika meczowego (FM-Arena): szybkość, przyspieszenie, skoczność, zwinność
  i drybling liczą się w ocenie roli mocniej. Przełącznik w panelu.
- Czy przyjdzie?: szansa, że zawodnik zgodzi się na transfer do Twojego klubu, z różnicy reputacji
  (skalibrowana na transferach z kariery FM27). Kolumna, filtr w panelu i pole na karcie zawodnika.
- Klauzule odstępnego z kontraktów: kolumna Klauzula (kwota obowiązująca wobec Twojego klubu) i nowa
  okazja „klauzula ≤ wartość”.
- Home-grown: kolumna HG i filtr wychowanków kraju Twojego klubu albo samego klubu.

## 2.1.1

- Boisko bez piłki pokazuje tylko ustawienie z zapisu gry: bez ręcznie ustawianych linii obrony i pressingu
  (gra zapisuje je w formie, której biblioteka fmsave jeszcze nie odczytuje).

## 2.1.0

- Taktyka bez piłki: przełącznik „Z piłką / Bez piłki” na tablicy taktycznej. Żetony płynnie przechodzą
  na pozycje bez piłki, a strzałki pokazują, kto zmienia miejsce. Linię obrony i linię pressingu
  przeciągasz na boisku (gra zapisuje je w formie, której biblioteka fmsave jeszcze nie odczytuje).
  Najechanie na zawodnika podświetla jego ruch; w rogu boiska jest podgląd drugiej fazy.
- Poprawka: opis taktyki bez piłki przypisywał części zawodników cudze pozycje (np. Maldini „schodził na
  skrzydło”, a gra jako napastnik). Zapis trzyma pozycje bez piłki w osobnej kolejności - program czyta
  teraz przypisanie każdego zawodnika z zapisu.
- Filtry kolumn tabeli (np. Klub: Torino) zostają przy zmianie pozycji i po ponownym uruchomieniu; filtry
  statystyk są osobne dla każdej pozycji. Nad tabelą widać aktywne filtry (kliknięcie usuwa filtr).
- Menu pod prawym przyciskiem na zawodniku: otwórz kartę, dodaj do porównania lub listy życzeń, kopiuj
  imię i nazwisko - w rankingu, okazjach, liście życzeń, Mojej kadrze, taktyce, profilu drużyny,
  porównaniu, wykresach i karcie zawodnika.
- Ctrl+C kopiuje wartość zaznaczonego pola tabeli, Enter otwiera kartę zawodnika, a w karcie strzałki
  w lewo i w prawo przechodzą do poprzedniego i następnego zawodnika z tabeli.
- Kontrola jakości odczytu (Źródło danych): czy gole zawodników zgadzają się z tabelami lig. Przy
  rozbieżnościach program ostrzega, w których ligach statystyki mogą być odczytane błędnie.
- Starsze zapisy do historii kariery są czytane w osobnym procesie - program nie zwalnia w tym czasie.

## 2.0.0

Program czyta teraz tylko zapisy Football Managera 27.

- Szybsze przełączanie kart. Odwiedzone karty zostają w pamięci, a dane pobierają się ponownie tylko po
  wczytaniu nowego zapisu. Powrót na kartę trwa kilkadziesiąt milisekund (wcześniej do kilku sekund).
  Po wczytaniu zapisu program liczy w tle SCORE wszystkich pozycji, więc pierwsze wejście w Moją kadrę trwa
  ułamek sekundy zamiast kilkunastu sekund. Ranking i ciężkie widoki są zapamiętywane, a odczyt zapisu jest
  szybszy o ok. 15 s.
- Nagłówek pokazuje imię i nazwisko menedżera zamiast nazwy pliku (nazwa pliku jest w podpowiedzi).
- Okno otwiera się zmaksymalizowane.
- Powiększenie interfejsu: Ctrl + kółko myszy (albo Ctrl + „+” / „−”), Ctrl + 0 przywraca 100%. Skala jest
  zapamiętywana.
- Spójny wygląd: wszystkie pola, listy i przyciski mają tę samą wysokość, a pola formularzy jedną z trzech
  szerokości.
- Taktyka z gry (Moja kadra → Taktyka):
  - „Wczytaj taktykę z gry” ustawia na tablicy formację i wybraną w grze jedenastkę;
  - panel pokazuje nazwę taktyki, mentalność, zmiany pozycji bez piłki i rezerwowych;
  - ról i instrukcji biblioteka fmsave jeszcze nie odczytuje.
- Nazwy krajów i lig ustalają się same: kraje z tabeli numerów bazy gry (wszystkie kraje z zawodnikami,
  m.in. poprawiona Argentyna), brakujące ligi nazwane (np. Saudi Pro League, 25 brazylijskich lig stanowych,
  MLS / Liga MX). Liga spoza tabeli dostaje nazwę z kraju i liczby klubów zamiast „Rozgrywki #id”.
- Nowy mnożnik lig oparty na danych z kariery FM27:
  - zmiana gry tych samych zawodników po zmianie ligi, połączona z reputacją ligi z zapisu;
  - Serie A nie jest już karana mocniej niż Premier League;
  - słabsze ligi (Championship, ligi portugalska i belgijska, 2. Bundesliga, Ekstraklasa) są obniżone;
  - nieznane ligi dostają mnożnik z reputacji zamiast stałego najniższego;
  - własny mnożnik wpisany w „Ligach i krajach” zapisuje się po numerze ligi i nie ginie przy zmianie nazwy.
- Minimum minut domyślnie automatyczne: osobno dla każdej ligi, 1/3 minut podstawowego zawodnika tej ligi
  w danym momencie sezonu. Stałe 1000 minut ukrywało jesienią większość zawodników.
- SCORE:
  - statystyki, których zapis FM27 nie podaje (pressing), są ukryte w wagach i tabelach z informacją, że są
    pominięte;
  - minuty poniżej 900 są w rankingu oznaczone jako mała próba;
  - prognoza za rok ma krzywą wieku i stabilność wyniku policzone z danych FM27 (młodzi rosną wolniej, niż
    zakładał stary model).
- Historia kariery ze starszych zapisów folderu:
  - program w tle tworzy migawki ze starszych save'ów (po jednym na miesiąc w grze), więc Δ SCORE i wykresy
    rozwoju działają od razu;
  - historia FM27 jest osobno od dawnych karier FM26.
- Komunikaty błędów odczytu po polsku, z radą, co zrobić; jedno jasne ostrzeżenie o wstępnej obsłudze FM27.
- fmsave 0.12.3.

## 1.9.2

- fmsave 0.12.1. Sprawdzone na zapisie FM27 w wersji poprawkowej 27.0.1: dane identyczne jak z poprzednim
  fmsave. Ta wersja gry nie jest jeszcze zweryfikowana w fmsave, więc ostrzeżenie zostaje (pokaże się raz
  ponownie, bo zmieniła się jego treść).

## 1.9.1

- Ostrzeżenia na górze programu można zamknąć przyciskiem „x”. Zamknięte zostają zamknięte także po
  ponownym uruchomieniu; wracają tylko, gdy zmieni się ich treść (np. inna wersja gry).
- fmsave 0.10.0: pełniejsza obsługa zapisów FM27.
- Profil drużyny: wskaźnik, którego zapis nie podaje (w FM27 pressing) albo w którym wszystkie kluby mają tę
  samą wartość, nie dostaje już miejsca w lidze i nie trafia do mocnych ani słabych stron.

## 1.9.0

- Obsługa zapisów FM27 (fmsave 0.9.3). Program szuka zapisów najpierw w folderze „Football Manager 27”,
  potem „Football Manager 26”; kariery FM26 działają jak dotąd.
- Obsługa FM27 w fmsave jest wstępna: część pól nie jest jeszcze potwierdzona, a nowsze wersje gry niż
  zweryfikowana są czytane z ostrzeżeniem (krótki komunikat po polsku zamiast technicznego).
- Kilku „wolnych agentów” z błędnie odczytanymi statystykami znika z puli FM26 (dokładniejszy odczyt klubów
  w nowym fmsave).

## 1.8.0

- Liga według drużyny, w której zawodnik grał: mnożnik ligi w SCORE to średnia mnożników lig ważona minutami.
  Minuty w rezerwach, drużynach młodzieżowych i ligach niewykrytych liczą się z mnożnikiem rezerw (domyślnie jak
  liga nieznana, do zmiany w „Ligach i krajach”). Wolni agenci dostają mnożnik lig, w których grali.
  Karta pokazuje, gdzie zawodnik grał; w rankingu przy lidze gwiazdka i podpowiedź.
- Karta zawodnika: „Skąd ten SCORE” - wykres wkładu każdej statystyki i korekty ligowej (suma = SCORE).
- Presety ról w panelu wag: np. stoper grający piłką, regista, niszczyciel, target man, fałszywa 9
  (2-4 role na pozycję, każda jako punkt startu do własnych wag).
- Prognoza SCORE za rok (kolumna w rankingu i karta): regresja wyniku za grę w stronę średniej plus krzywa wieku,
  szacowane z historii kariery i łączone z wartościami typowymi.

## 1.7.0

- Nowe statystyki z zapisu gry w SCORE: udane odbiory, wygrane główki, celność podań, asysty, kartki,
  błędy prowadzące do gola i obrony chwytem (bramkarz). Nowe wagi wszystkich pozycji (tabela w README);
  statystyki ujemne (straty, kartki, błędy) obniżają wynik, a skorelowane dzielą jedną wagę.
- Boczny pomocnik (LP/PP) ma osobne wagi od skrzydłowego (LS/PS): więcej dośrodkowań i obrony.
- Niepełne statystyki: część rozgrywek (np. ligi drużyn rezerw) nie ma szczegółowych statystyk, a zapis
  podaje je jako 0 - dotąd zaniżało to SCORE wielu zawodników. Teraz każda statystyka liczona jest tylko
  z minut, w których była mierzona; brak danych = średnia pozycji. Tacy zawodnicy mają ⚠ przy nazwisku.
- Skala SCORE wyznaczana przez zawodników z pełnymi danymi; Δ SCORE względem starszych migawek liczone
  na wspólnych statystykach (bez skoku wynikającego ze zmiany modelu).
- Uwaga: własne wagi pozycji zapisane w programie mają pierwszeństwo - nowe wagi zobaczysz po „Przywróć
  domyślne wagi” w panelu wag.

## 1.6.0

- Nowa nazwa: **FM27 Dashboard** (karta przeglądarki, nagłówek, okno programu, instalator i skróty, komunikaty).
  Dane użytkownika (`~/.fm_moneyball`) i folder instalacji zostają bez zmian; skróty „FM26 Moneyball” zastępują nowe.
  Instalator nazywa się teraz `FM27Dashboard-Setup.exe`.
- Tablica taktyczna: przeciągany zawodnik zachowuje miejsce chwycenia - jedzie za kursorem bez przeskoku środkiem
  pod kursor; po upuszczeniu na wolne miejsce zostaje tam, gdzie go widać.

## 1.5.0

- Δ SCORE liczone także przy małej liczbie minut i pokazywane w Rankingu - z oznaczeniem ⚠ (pomarańczowa kursywa),
  gdy w którymś sezonie zawodnik miał mniej niż 1000 minut. Znacznik okazji „szybki rozwój” nadal wymaga pełnej próby.
- Historia zawodnika i Δ SCORE także wtedy, gdy w dawnej migawce zawodnik nie miał danej pozycji (np. przed
  przekwalifikowaniem) - SCORE według kryteriów pozycji, na skali zawodników, którzy wtedy na niej grali.
- Zmiany bliskie zeru wyświetlane jako 0,0 (bez „-0,0”).

## 1.4.1

- Naprawiony błąd 500 w „Profilu drużyny” przy migawce z poprzedniego sezonu i domyślnych wagach statystyk.
- Zmiany mniejsze niż wyświetlana dokładność nie trafiają do list spadków i wzrostów.

## 1.4.0

- Karta zawodnika działa dla każdego zawodnika, także spoza bieżącego Rankingu (np. z małą liczbą minut, otwarta
  z tablicy taktycznej).
- Tablica taktyczna: przeciąganie bez półprzezroczystej kopii, zawodnika można upuścić w dowolnym miejscu boiska
  (trafia na najbliższą pozycję); w liście kadry minuty w sezonie, poniżej 1000 na pomarańczowo.
- Optymalizator budżetu: budżet transferowy i wolne miejsce w budżecie płacowym domyślnie z finansów klubu w zapisie
  gry (można wpisać własne); pozycje do wzmocnienia domyślnie puste.
- Sprzedaj drogo: zastępca musi mieć styl gry podobny w co najmniej 85%; bez takiego zastępcy - komunikat.
- Moja kadra: średni SCORE przy każdej pozycji.
- Profil drużyny: „Słabe strony” na czerwono; zmiany względem poprzedniego sezonu od 25% minut możliwych w lidze;
  średnie oceny z poprzedniego sezonu z historii sezonów zapisanej w pliku gry (wczytywane w tle).
- Biblioteka fmsave 0.6.0.

## 1.3.0

- **Tablica taktyczna** (Moja kadra → Taktyka): pionowe boisko, 9 formacji, przeciąganie zawodników na pozycje,
  zamiana i przesuwanie pozycji, zmiana pozycji miejsca, „Ułóż najlepszą XI” (optymalny przydział według SCORE
  na pozycjach), zapisane ustawienia.
- Moja kadra domyślnie pokazuje tylko seniorską pierwszą drużynę (bez rezerw, drużyn B i juniorów - z zapisu gry);
  przełącznik „Tylko pierwsza drużyna”. Dotyczy też „Sprzedaj drogo”, optymalizatora, profilu i porównania z moim zawodnikiem.
- Profil drużyny: miejsca w lidze w płynnym gradiencie (1. złote, od zielonego do czerwonego), czytelny tekst.
- Taktyki z gry nie da się odczytać z zapisu (biblioteka fmsave nie obsługuje tej sekcji).

## 1.2.0

- **Profil drużyny** (nowa zakładka): twoja drużyna na tle całej ligi - wyniki, gra z piłką, bez piłki
  i fizycznie (wartość, średnia ligi, miejsce), mocne i słabe strony, atletyzm składu (dystans i sprinty na 90 minut
  względem pozycji, ranking klubów) oraz największe spadki i wzrosty względem poprzedniego sezonu.
- Z zapisu czytane są też: dystans, średnia ocena, sumy statystyk drużyn i tabela ligi. Pierwsze wczytanie zapisu
  po aktualizacji trwa dłużej (nowy format pamięci podręcznej).

## 1.1.2

- Gotowość serwera z sygnału serwera zamiast odpytywania; dokładniejsze czasy etapów startu w dzienniku.

## 1.1.1

- Szybszy start: biblioteki ładują się równolegle z otwieraniem okna, a sprawdzanie gotowości serwera nie czeka
  już ok. 2 s na połączenie IPv6 (Windows).

## 1.1.0

- **Optymalizator budżetu** (Moja kadra): podajesz budżet transferowy i płacowy oraz pozycje do wzmocnienia,
  a aplikacja dobiera zestaw zawodników z największym przyrostem SCORE nad twoją kadrą - i porównuje go
  z „jedną gwiazdą” za te same pieniądze.
- **Sprzedaj drogo** (Moja kadra): twoi zawodnicy, za których rynek płaci wyraźnie więcej, niż wynika z ich gry,
  z najtańszym podobnym zastępcą i zyskiem z wymiany.
- Szybszy start: okno programu pojawia się od razu, biblioteki ładują się w tle (czas startu w dzienniku).

## 1.0.1

- Filtr pensji (tygodniowej) w panelu, pod ceną.
- Filtry panelu (minuty, wiek, cena, pensja, kontrakt...) są wspólne dla wszystkich pozycji i nie zmieniają się
  po przełączeniu pozycji. Wagi statystyk zostają osobne dla każdej pozycji.

## 1.0.0

- Program dla Windows we własnym oknie, bez okna konsoli; instalator bez uprawnień administratora.
- Automatyczne sprawdzanie aktualizacji przy starcie i instalacja jednym kliknięciem.
- Lista życzeń, filtry, wagi i układ tabel zapisywane w `%USERPROFILE%\.fm_moneyball\pamiec.json`
  (wspólne dla okna i przeglądarki, aktualizacje ich nie zmieniają); przycisk „Przenieś dane z przeglądarki”.
- Wycena wg wyniku: długość kontraktu odcinkami, bez ekstrapolacji dla najlepszych zawodników.
- „Następca” w Mojej kadrze, Lista życzeń z kolumnami Rankingu, nowe wykresy.
