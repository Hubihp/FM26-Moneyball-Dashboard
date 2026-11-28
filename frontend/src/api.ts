// Typy i wywolania API serwera (fm_moneyball/serwer/api.py).

export type Opcje = {
  rodzaj_statystyk: 'league' | 'overall';
  min_minut: number;
  kurs_waluty: number;
  wszystkie_naturalne_pozycje: boolean;
  tylko_kluby_w_lidze: boolean;
  wolni_agenci: boolean;
  sezon_statystyk?: SezonStatystyk;
};

// auto: biezacy, a na poczatku sezonu ostatni zakonczony (dla zawodnikow bez minut); ostatni/przedostatni - archiwum gry
// rok sezonu ("2027" = 2027/28) albo dawne wartosci (ostatni / przedostatni)
export type SezonStatystyk = string;

export type Klub = { uid: number; nazwa: string };

export type Stan = {
  status: 'pusto' | 'wczytywanie' | 'gotowe' | 'blad';
  komunikat: string;
  wersja: number;
  etap: { nr: number; z: number; nazwa: string; start: number } | null;
  zrodlo: {
    typ: 'brak' | 'folder' | 'plik' | 'demo';
    folder: string | null;
    plik: string | null;
    sledz: boolean;
    wczytaj_przy_starcie: boolean;
    opcje: Opcje;
  };
  meta: {
    nazwa_zapisu?: string;
    menedzer_nazwa?: string | null;   // imie i nazwisko menedzera z zapisu (naglowek)
    plik?: string;
    data_gry?: string | null;
    moj_klub?: string | null;
    moj_klub_uid?: number | null;
    budzet?: { transfer: number | null; transfer_przydzielony: number | null; place_budzet: number | null;
      place_wydatki: number | null; place_wolne: number | null; miesiac: string } | null;
    moje_kluby?: Klub[];
    z_cache?: boolean;
    ostrzezenia?: string[];
    liczniki?: Record<string, number>;
    czas_odczytu_s?: number;
    sezony_statystyk?: Record<string, number>;   // "2027/28" -> liczba zawodnikow z tym sezonem statystyk
    wczytano?: string;
    demo?: boolean;
  };
  pozycje: Record<string, number>;
};

export type MetaPozycji = {
  pozycja: string;
  liczba: number;
  nogi: string[];
  wiek: [number, number] | null;
  cena_max: number | null;
  pensja_max: number | null;
  minuty_max: number | null;
  wagi_domyslne: Record<string, number>;
  role: { nazwa: string; opis: string; wagi: Record<string, number> }[];
  ma_kontrakty: boolean;
  okazje: string[];
  ma_historie: boolean;
  data_porownania: string | null;
  min_minut_rozwoju: number;
  min_minut_auto: number;            // prog automatyczny calej puli (orientacyjnie; filtr liczy go wg ligi)
  statystyki_niedostepne: string[];  // cechy wag domyslnych, ktorych zapis nie podaje
  role_fm?: { nazwa: string; faza?: 'z' | 'bez'; kluczowe: string[]; zalecane: string[] }[]; // role FM do oceny z atrybutow
  ma_hg?: boolean;                   // zapis gry: kraje i kluby wychowania (home-grown)
};

export type Mecz = {
  data: string; sezon: number; rozgrywki_id: number; rozgrywki: string; u_siebie: boolean;
  strona?: 'Dom' | 'Wyjazd' | 'Neutralne';
  rywal_uid: string; rywal: string; rozegrany: boolean;
  gole: number | null; gole_rywala: number | null; xg: number | null; xg_rywala: number | null;
  strzaly: number | null; strzaly_rywala: number | null; celne: number | null; celne_rywala: number | null;
  posiadanie: number | null; xpkt: number | null; ocena: string | null;
};

export type PodsumowanieMeczow = {
  mecze: number; wygrane: number; remisy: number; porazki: number; gole: number; stracone: number;
  mecze_z_xg: number; xg: number | null; xg_rywala: number | null; gole_z_xg: number; stracone_z_xg: number;
  punkty_z_xg: number; xpkt: number | null; xg_mecz: number | null; xg_rywala_mecz: number | null;
  forma: string; szczesliwe: number; pechowe: number;
};

export type WierszTabeli = { club_uid: number; klub: string; pozycja: number; mecze: number; wygrane: number;
  remisy: number; porazki: number; gole: number; stracone: number; punkty: number };

export type KluczowyZawodnik = { ID: string; pozycja_puli: string; Piłkarz: string; Klub_UID: number;
  Wiek: number | null; Pozycja: string | null; SCORE: number; Minuty: number | null; 'Rola FM': string | null;
  'Ocena roli': number | null; Wartość_Numeryczna: number | null };

export type RaportRywala = {
  uid: string; nazwa: string | null; mecze: Mecz[]; podsumowanie: PodsumowanieMeczow;
  tabela: WierszTabeli | null; moja_tabela: WierszTabeli | null; liczba_w_tabeli: number;
  z_nami: Mecz[]; kluczowi: KluczowyZawodnik[]; moje_podsumowanie: PodsumowanieMeczow;
};

export type MiesiacFinansow = {
  miesiac: string; saldo: number | null; przychody: number | null; wydatki: number | null; place: number | null;
  transfery: number | null; wynik: number | null; place_tydzien: number | null; budzet_plac_tydzien: number | null;
  budzet_transferowy: number | null;
};

export type Finanse = {
  ma_dane: boolean; miesiace: MiesiacFinansow[];
  podsumowanie: {
    miesiecy: number; saldo: number | null; przychody: number | null; wydatki: number | null; place: number | null;
    transfery: number | null; wynik_operacyjny_miesiac: number | null; prognoza_salda_12: number | null;
    udzial_plac: number | null; status_plac: 'ok' | 'uwaga' | 'błąd' | null; place_rocznie: number | null;
    przychody_rocznie: number | null; place_tydzien: number | null; budzet_plac_tydzien: number | null;
    budzet_transferowy: number | null; prog_plac: number;
  } | null;
  wygasajace: { Piłkarz: string; Wygasa: string; Płaca_tydzien: number | null; Wiek: number | null }[];
};

export type OsobaPersonelu = {
  uid: string; nazwa: string; wiek: number | null; klub: string; stanowisko: string; druzyna: number;
  placa_tydzien: number | null; kontrakt_do: string | null; oceny: Record<string, number | null>;
  obszary: string[]; najlepszy_obszar: string | null; najlepsza_ocena: number | null;
};

export type ObszarSztabu = { obszar: string; moja: number | null; kto: string | null; kto_uid: string | null;
  mediana_ligi: number | null; najlepsza_ligi: number | null; miejsce: number | null; klubow: number; luka: boolean };

export type Personel = {
  sztab: OsobaPersonelu[];
  obszary: ObszarSztabu[];                       // pierwsza druzyna
  druzyny: Record<string, ObszarSztabu[]>;       // slot druzyny -> obszary jej sztabu
  nazwy_druzyn: Record<string, string>;
  kandydaci: Record<string, OsobaPersonelu[]>;
  obszary_opis: Record<string, string[]>;
  liga_klubow: number;
};

export type ZapytanieSzukajPersonelu = {
  stanowiska: string[]; min_atrybuty: Record<string, number>; wiek: [number, number] | null;
  maks_placa: number | null; szukaj: string; bez_menedzerow: boolean; bez_mojego: boolean; charakter: string[];
  sortuj?: string | null; limit?: number;
};

export type PracownikWyszukiwarki = {
  uid: string; nazwa: string; wiek: number | null; klub: string; klub_uid: number | null; stanowisko: string;
  druzyna: number; placa_tydzien: number | null; kontrakt_do: string | null; kontrakt: boolean; menedzer: boolean;
  moj: boolean; atrybuty: Record<string, number>; charakter: string | null;
};

export type WynikSzukajPersonelu = {
  liczba: number; wszystkich: number; wyniki: PracownikWyszukiwarki[]; atrybuty: Record<string, string>;
  stanowiska: string[]; charaktery: string[]; zestawy: Record<string, string[]>;
};

export type PunktHistorii = {
  data: string;
  sezon: number;
  SCORE: number | null;
  Percentyl: number | null;
  Minuty: number | null;
  mala_proba: boolean; // mniej niz min_minut (1000) - dane z malej liczby minut
  inna_pozycja?: boolean; // wtedy bez tej pozycji - oceniony wg jej kryteriow (jak kandydat)
  pozycje_wtedy?: string | null;
  Wartość: number | null;
  statystyki: Record<string, number | null>;
  atrybuty?: Record<string, number | null>;   // atrybuty 1-20 z zapisu (migawki od wersji 2.3)
};
export type CechaPorownania = {
  nazwa: string;
  nizsze_lepsze: boolean;
  kandydat: number | null;
  moj: number | null;
  percentyl_kandydata: number | null;
  percentyl_moj: number | null;
  lepszy: 'kandydat' | 'moj' | null;
};
export type PorownanieZMoim = {
  moj: Wiersz | null;
  werdykt: 'wzmocnienie' | 'podobny poziom' | 'nie wzmacnia' | 'brak zawodnika' | 'twój zawodnik' | 'nieznany klub' | null;
  roznica: number | null;
  cechy: CechaPorownania[];
};
export type ZmianaSezonowa = {
  wartosc: number;
  wzgledem: string;
  minuty_wtedy: number | null;
  minuty_teraz: number | null;
  mala_proba: boolean;
};
export type Historia = {
  punkty: PunktHistorii[];
  statystyki: string[];
  min_minut: number;
  brak: string[]; // daty migawek bez zawodnika (np. ponizej progu wczytywania)
  delta: ZmianaSezonowa | null;
  nazwy_atrybutow?: Record<string, string>;   // atrybut fmsave -> nazwa polska
  atrybuty_kluczowe?: string[];               // kluczowe atrybuty rol pozycji
};
export type HistoriaWielu = {
  zawodnicy: (Omit<Historia, 'statystyki' | 'min_minut'> & { id: string; pilkarz: string | null; statystyki?: string[] })[];
  min_minut: number;
};

export type Filtry = {
  ligi: string[];
  nogi: string[];
  kraje: string[];
  wiek: [number, number] | null;
  cena: [number | null, number | null] | null;
  pensja: [number | null, number | null] | null;
  bez_ceny: boolean;
  szukaj: string;
  kontrakt_mies: number | null;
  min_minut: number | null;   // null = automatycznie wg ligi zawodnika (moment sezonu)
  bez_mojego_klubu: boolean;
  okazje: string[];
  min_rozwoj: number | null; // zmiana SCORE wzgledem poprzedniego sezonu
  kandydaci: boolean;
  min_score_kandydata: number;
  min_niedowartosciowanie: number | null;
  tylko_z_okazja?: boolean;
  kandydaci_z: string[]; // pozycje, z ktorych pochodza kandydaci (puste = wszystkie)
  rola_fm: string | null;     // rola FM do oceny z atrybutow (null = najlepsza rola pozycji)
  silnik_fm: boolean;         // wagi atrybutow wg testow silnika (FM-Arena)
  home_grown: string | null;  // 'kraj' (wychowanek kraju mojego klubu) albo 'klub'
};

export type ZapytanieRankingu = {
  pozycja: string;
  wagi: Record<string, number> | null;
  ignoruj_mnoznik: boolean;
  k_baza: number;
  filtry: Filtry;
};

export type Format = 'score' | 'pasek' | 'int' | 'dec1' | 'dec2' | 'eur' | 'eur_tyg' | 'data' | 'tekst' | 'mnoznik' | 'zmiana';

// Model ceny wg wyniku (fm_moneyball/wycena.py)
export type ModelWyceny = {
  r2: number | null;
  liczba: number;
  proc_za_10_score: number | null;
  proc_za_rok_mlodszy: number | null;
};
export type Kolumna = {
  naglowek: string;
  pole: string;
  format: Format;
  statystyka: boolean;
  nizsze_lepsze: boolean;
  sortuj?: boolean; // domyslne sortowanie tabeli (np. podobienstwo w "Nastepcy")
};
export type Wiersz = Record<string, string | number | boolean | null>;

export type Ranking = {
  pozycja: string;
  kolumny: Kolumna[];
  wiersze: Wiersz[];
  liczba: number;
  liczba_wszystkich: number;
  liczba_kandydatow: number;
  liczba_ukrytych_mojego_klubu: number;
  pominiete: string[];
  statystyki: string[];
  model_wyceny: ModelWyceny;
  model_prognozy?: { b: number; pary: number; srednia: number } | null;
};

export type SkladnikWyniku = {
  cecha: string;
  wartosc: number | null;
  z: number;
  waga_proc: number;
  punkty: number;
  nizsze_lepsze: boolean;
  brak_danych: boolean;
};

export type RozbicieWyniku = { start: number; skladniki: SkladnikWyniku[]; liga: number; score: number };

export type Radar = {
  etykiety: string[];
  nazwy?: string[];                // nazwy statystyk (bez dopisku "mniej strat = wyzej")
  kategorie?: string[];            // Wykończenie / Kreowanie / Podania / Obrona / Bramkarz / Inne (wykres pizza)
  nizsze_lepsze?: boolean[];
  seria: { id: string; pilkarz: string | null; percentyle: number[]; wartosci: (number | null)[] }[];
};

export type Zapisy = {
  folder: string | null;
  domyslny: string | null;
  kandydaci: string[];
  pliki: { nazwa: string; sciezka: string; rozmiar_mb: number; zmieniony: number }[];
};

export type Liga = {
  klucz: number | null;
  domyslna: string;
  nazwa: string | null;
  liczba: number;
  kluby: string[];
  mnoznik: number | null;           // wpisany recznie (pierwszenstwo)
  mnoznik_auto?: number | null;     // z danych o transferach i reputacji ligi
  zrodlo_mnoznika?: 'transfery' | 'reputacja';
  reputacja?: number | null;
  nazwa_auto?: boolean;
};
export type Ligi = {
  ligi: Liga[]; znane_nazwy: string[]; mnoznik_nieznanej: number;
  mnoznik_rezerw: number | null; nazwa_rezerw: string; mnoznik_rezerw_auto: number;
};

export type PozycjaKadry = {
  pozycja: string;
  liczba: number;
  ukryci?: number;
  sredni_score?: number | null;
  najlepszy: number | null;
  sredni_wiek: number | null;
  konczace_kontrakty: number;
  zawodnicy: Wiersz[];
};
export type Kadra = { klub: string | null; pozycje: PozycjaKadry[] };

export type ZawodnikSkladu = {
  klucz: string;
  ID: string;
  Piłkarz: string;
  Wiek: number | null;
  Minuty: number | null;
  Pozycja: string | null;
  Pula_główna: string | null;
  Drużyna: string | null;
  oceny: Record<string, number>;
  score: Record<string, number>;
  id_w_pulach: Record<string, string>;
};

export type SlotZGry = {
  numer: number; pozycja: string; pozycja_bez: string | null; x: number; y: number;
  x_bez?: number | null; y_bez?: number | null;   // miejsce bez pilki w ukladzie formacji
  uid: string | null; nazwa: string | null;
};
export type TaktykaZGry = {
  nazwa: string; styl: string | null; mentalnosc: string | null; formacja: string; formacja_bez: string;
  sloty: SlotZGry[]; rezerwowi: { uid: string; nazwa: string | null }[];
  aktywna: boolean;   // taktyka, do ktorej pasuje wybrana w grze XI (pierwsza na liscie)
};

export type MetrykaProfilu = {
  nazwa: string;
  wartosc: number;
  srednia: number;
  miejsce: number;
  n: number;
  wyzej_lepiej: boolean;
  format: string;
  opis: string;
  rozklad: { klub: string; wartosc: number; moj: boolean }[];
};

export type ZawodnikAtletyzmu = {
  Piłkarz: string;
  ID: string | null;
  Pozycja: string | null;
  Pula: string | null;
  Minuty: number;
  Atletyzm: number;
  'Dystans (km)/90'?: number;
  'Sprinty/90'?: number;
};

export type ZmianaScore = { Piłkarz: string; ID: string; pozycja: string; SCORE: number; 'Δ SCORE': number; 'SCORE wtedy': number };
export type ZmianaOceny = { Piłkarz: string | null; teraz: number; wtedy: number; zmiana: number };

export type ProfilDruzyny = {
  klub: string | null;
  liga: string | null;
  kluby: number;
  mecze: number | null;
  tabela: { pozycja: number; mecze: number; wygrane: number; remisy: number; porazki: number; gole: number;
    stracone: number; punkty: number } | null;
  z_zapisu: boolean;
  sekcje: { nazwa: string; metryki: MetrykaProfilu[] }[];
  podsumowanie: { mocne: { nazwa: string; miejsce: number; n: number }[]; slabe: { nazwa: string; miejsce: number; n: number }[];
    mala_proba: boolean };
  atletyzm: {
    prog_minut: number;
    metryki: string[];
    zawodnicy: ZawodnikAtletyzmu[];
    kluby: { klub: string; wynik: number; zawodnicy: number; moj: boolean; miejsce: number }[];
    moj: { klub: string; wynik: number; zawodnicy: number; miejsce: number } | null;
  } | null;
  zmiany: {
    spadki: ZmianaScore[]; wzrosty: ZmianaScore[]; oceny_spadki: ZmianaOceny[]; oceny_wzrosty: ZmianaOceny[];
    historia: boolean; historia_ocen: boolean; oceny_z_zapisu: boolean;
    oceny_status: 'brak' | 'wczytywanie' | 'gotowe' | 'blad'; data_porownania: string | null; min_minut: number;
  };
};

export type ZapytanieKadry = {
  tylko_pierwsza?: boolean;
  wagi: Record<string, Record<string, number>>;
  ignoruj_mnoznik: boolean;
  k_baza: number;
  filtry: Filtry;
};

export type Wymiana = {
  pozycja: string;
  moj: Wiersz;
  przeplacenie: number;
  zastepca: Wiersz | null;
  cena_zastepcy: number | null;
  zysk: number | null;
};

export type SprzedajDrogo = { wymiany: Wymiana[]; prog: number; tolerancja: number; podobienstwo: number };

export type WyborOptymalizatora = {
  pozycja: string;
  zawodnik: Wiersz;
  zysk: number;
  cena: number;
  pensja: number;
  moj_score: number;
  poziom_zastepczy: boolean;
};

export type WynikOptymalizatora = {
  zestaw: WyborOptymalizatora[];
  zysk: number;
  wydane: number;
  pensje: number;
  zostalo: number;
  zostalo_plac: number;
  pozycje_bez_wzmocnienia: string[];
  jedna_gwiazda: WyborOptymalizatora | null;
  liczba_kandydatow: number;
  optimum_pewne: boolean;
  czas_ms: number;
  bazy: Record<string, { score: number; poziom_zastepczy: boolean }>;
};

export type Kraj = {
  id: number | null;
  nazwa: string | null;
  zrodlo: 'ręcznie' | 'liga' | 'kluby' | null;
  reczna: boolean;
  liczba: number;
  przyklady: string[];
};

export type SystemInfo = {
  wersja_programu: string;
  sprawdzono: boolean;
  dostepna: boolean;
  wersja: string | null;
  notatki: string | null;
  strona: string;
  rozmiar: number | null;
  mozna_instalowac: boolean;
  blad: string | null;
  sprawdzono_o: string | null;
  okno: boolean;
  postep: { etap: 'pobieranie' | 'instalacja' | 'blad'; proc?: number; komunikat?: string } | null;
};

export type ListaZyczen = { kolumny: Kolumna[]; wiersze: Wiersz[]; nieznalezieni: string[] };

async function zadanie<T>(url: string, init?: RequestInit): Promise<T> {
  const odp = await fetch(url, init);
  if (!odp.ok) {
    let tresc = `${odp.status} ${odp.statusText}`;
    try {
      const json = await odp.json();
      if (json?.detail) tresc = typeof json.detail === 'string' ? json.detail : JSON.stringify(json.detail);
    } catch {
      /* odpowiedz bez JSON */
    }
    throw new Error(tresc);
  }
  return odp.json() as Promise<T>;
}

const post = <T,>(url: string, body: unknown) =>
  zadanie<T>(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });

export type LigaKontroli = {
  competition_id: number; klucz: number | null; nazwa: string; kluby: number; nieporownywalne: number;
  gole_niezgodne: number; gole_xg: number | null; status: string;
};
export type Kontrola = {
  ligi: LigaKontroli[]; pola: { nazwa: string; opis: string; status: string; liczba: number }[]; blad: string | null;
};

export const api = {
  kontrola: () => zadanie<Kontrola>('/api/kontrola'),
  system: () => zadanie<SystemInfo>('/api/system'),
  sprawdzAktualizacje: () => post<SystemInfo>('/api/aktualizacja/sprawdz', {}),
  instalujAktualizacje: () => post<SystemInfo>('/api/aktualizacja/instaluj', {}),
  przeniesZPrzegladarki: () => post<{ ok: boolean }>('/api/przenies-z-przegladarki', {}),
  stan: () => zadanie<Stan>('/api/stan'),
  zapisy: (folder?: string | null) =>
    zadanie<Zapisy>('/api/zapisy' + (folder ? `?folder=${encodeURIComponent(folder)}` : '')),
  ustawZrodlo: (body: {
    typ: string;
    folder?: string | null;
    plik?: string | null;
    sledz?: boolean;
    wczytaj_przy_starcie?: boolean;
    opcje?: Opcje;
  }) => post<Stan>('/api/zrodlo', body),
  mojKlub: (uid: number) => post<Stan>('/api/moj-klub', { uid }),
  ligi: () => zadanie<Ligi>('/api/ligi'),
  zmienLige: (klucz: number, nazwa: string, mnoznik: number | null) =>
    zadanie<Ligi>(`/api/ligi/${klucz}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nazwa, mnoznik }),
    }),
  zmienMnoznikRezerw: (mnoznik: number | null) =>
    zadanie<Ligi>('/api/mnoznik-rezerw', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mnoznik }),
    }),
  kraje: () => zadanie<{ kraje: Kraj[] }>('/api/kraje'),
  zmienKraj: (id: number, nazwa: string) =>
    zadanie<{ kraje: Kraj[] }>(`/api/kraje/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nazwa }),
    }),
  listaZyczen: (body: {
    wpisy: { klucz: string; pozycja: string; pilkarz: string }[];
    pozycja?: string; // kolumny jak w Rankingu tej pozycji
    wagi: Record<string, Record<string, number>>;
    ignoruj_mnoznik: boolean;
    k_baza: number;
  }) => post<ListaZyczen>('/api/lista-zyczen', body),
  mojaKadra: (body: { wagi: Record<string, Record<string, number>>; ignoruj_mnoznik: boolean; k_baza: number;
    tylko_pierwsza?: boolean }) =>
    post<Kadra>('/api/moja-kadra', body),
  zawodnik: (body: { pozycja: string; id: string; wagi: Record<string, number> | null; ignoruj_mnoznik: boolean;
    k_baza: number; silnik_fm?: boolean }) => post<Wiersz>('/api/zawodnik', body),
  rozbicie: (body: { pozycja: string; id: string; wagi: Record<string, number> | null; ignoruj_mnoznik: boolean;
    k_baza: number }) => post<RozbicieWyniku>('/api/rozbicie', body),
  sklad: (body: { wagi: Record<string, Record<string, number>>; ignoruj_mnoznik: boolean; k_baza: number;
    tylko_pierwsza: boolean }) => post<{ zawodnicy: ZawodnikSkladu[]; pozycje: string[] }>('/api/sklad', body),
  mecze: () => zadanie<{ mecze: Mecz[]; najblizsze: Mecz[]; podsumowanie: PodsumowanieMeczow; ma_dane: boolean;
    prog_szczescia: number }>('/api/mecze'),
  finanse: () => zadanie<Finanse>('/api/finanse'),
  personel: () => zadanie<Personel>('/api/personel'),
  szukajPersonelu: (body: ZapytanieSzukajPersonelu) => post<WynikSzukajPersonelu>('/api/personel/szukaj', body),
  rywal: (body: { uid: string; ignoruj_mnoznik: boolean; k_baza: number }) => post<RaportRywala>('/api/rywal', body),
  taktykaZGry: () => zadanie<{ taktyki: TaktykaZGry[]; uwaga: string }>('/api/taktyka-z-gry'),
  profilDruzyny: (body: { wagi: Record<string, Record<string, number>>; ignoruj_mnoznik: boolean; k_baza: number;
    tylko_pierwsza?: boolean }) =>
    post<ProfilDruzyny>('/api/profil-druzyny', body),
  sprzedajDrogo: (body: ZapytanieKadry) => post<SprzedajDrogo>('/api/sprzedaj-drogo', body),
  optymalizator: (body: ZapytanieKadry & { budzet: number; budzet_plac: number; pozycje: string[] }) =>
    post<WynikOptymalizatora>('/api/optymalizator', body),
  przeladuj: () => post<Stan>('/api/przeladuj', {}),
  metaPozycji: (pozycja: string) => zadanie<MetaPozycji>(`/api/pozycja/${encodeURIComponent(pozycja)}`),
  ranking: (body: ZapytanieRankingu) => post<Ranking>('/api/ranking', body),
  nastepca: (body: ZapytanieRankingu & { id: string; n?: number }) =>
    post<{ kolumny: Kolumna[]; wiersze: Wiersz[]; liczba_po_filtrach: number }>('/api/nastepca', body),
  porownanieZMoim: (body: ZapytanieRankingu & { id: string }) => post<PorownanieZMoim>('/api/porownanie-z-moim', body),
  historia: (body: { pozycja: string; id: string; wagi: Record<string, number> | null; ignoruj_mnoznik: boolean;
    k_baza: number }) => post<Historia>('/api/historia', body),
  historiaWielu: (body: { pozycja: string; ids: string[]; wagi: Record<string, number> | null; ignoruj_mnoznik: boolean;
    k_baza: number }) => post<HistoriaWielu>('/api/historia-wielu', body),
  radar: (pozycja: string, ids: string[], kandydaci = false) => post<Radar>('/api/radar', { pozycja, ids, kandydaci }),
  podobni: (body: ZapytanieRankingu & { id: string; n: number }) => post<{ wiersze: Wiersz[] }>('/api/podobni', body),
  nazwyLig: async (pliki: File[]) => {
    const dane = new FormData();
    pliki.forEach((p) => dane.append('pliki', p));
    return zadanie<{ rozpoznane: Record<string, string> }>('/api/nazwy-lig', { method: 'POST', body: dane });
  },
};

// Wgrywanie duzego pliku .fm z postepem (fetch nie raportuje postepu wysylania).
// Plik idzie surowo w ciele zapytania - serwer zapisuje go strumieniowo, bez multipart.
export function wgrajZapis(plik: File, naPostep: (proc: number) => void): Promise<Stan> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `/api/wgraj?nazwa=${encodeURIComponent(plik.name)}`);
    xhr.upload.onprogress = (e) => e.lengthComputable && naPostep(Math.round((e.loaded / e.total) * 100));
    xhr.onload = () => {
      try {
        const json = JSON.parse(xhr.responseText);
        if (xhr.status >= 200 && xhr.status < 300) resolve(json);
        else reject(new Error(json?.detail ?? `Błąd ${xhr.status}`));
      } catch {
        reject(new Error(`Błąd ${xhr.status}`));
      }
    };
    xhr.onerror = () => reject(new Error('Błąd połączenia z serwerem'));
    xhr.setRequestHeader('Content-Type', 'application/octet-stream');
    xhr.send(plik);
  });
}
