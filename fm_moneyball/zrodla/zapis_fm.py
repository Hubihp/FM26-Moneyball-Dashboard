"""
Zrodlo: plik zapisu kariery FM27 (.fm), czytany biblioteka `fmsave`.

Plik .fm to kontener z sekcjami skompresowanymi Zstandardem (bez szyfrowania); fmsave
rozpakowuje go i dekoduje rekordy gry. Z jednego zapisu powstaja od razu ramki dla
wszystkich siedmiu pozycji - bez eksportow CSV i recznego przypisywania plikow.

Funkcje budujace ramki przyjmuja zwykle obiekty z atrybutami (rekordy fmsave), wiec mozna je
testowac bez prawdziwego zapisu. Zapis nie zawiera nazw lig (gra bierze je z wlasnej bazy),
dlatego nazwy pochodza z mapy `dane/nazwy_rozgrywek.csv` (id rozgrywek w bazie -> nazwa),
ktora mozna zbudowac automatycznie ze starych eksportow CSV (`zbuduj_mape_nazw_lig`).
"""
import json
import logging
from types import SimpleNamespace
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

import numpy as np
import pandas as pd

from fm_moneyball.kontrola import kontrola
from fm_moneyball.finanse import miesiace_klubu
from fm_moneyball.mecze import zbierz_mecze
from fm_moneyball.kraje import kraj_z_licznika, kraje_z_kotwic, narodowosci_lig, nazwy_z_bazy
from fm_moneyball.mapy import KATALOG_DANYCH, KATALOG_DOMOWY, wczytaj_mape, zapisz_mape
from fm_moneyball.parsery import fmt_eur
from fm_moneyball.schemat import dopelnij_schemat
from fm_moneyball.taktyka_gry import taktyki_klubu
from fm_moneyball.stale import MAPOWANIE_NAZW_LIG, POZYCJE, SKROT_POZYCJI_APLIKACJI, kolumna_oceny

log = logging.getLogger("fm_moneyball")

PLIK_NAZW_ROZGRYWEK = KATALOG_DANYCH / "nazwy_rozgrywek.csv"
PLIK_NAZW_UZYTKOWNIKA = KATALOG_DOMOWY / "nazwy_rozgrywek.csv"

# Waluta bazowa zapisu nie jest waluta wyswietlana w grze. Autor fmsave zmierzyl, ze ekran gry
# pokazuje kwoty ok. 1,157 razy wieksze niz zapisane (to odpowiada kursowi GBP -> EUR).
KURS_DOMYSLNY = 1.157

# Kod pozycji z fmsave -> pozycja (pula) w aplikacji: 1:1, libero liczy sie jako srodkowy obronca
POZYCJA_Z_KODU = {
    "gk": "Bramkarz", "dc": "Środkowy Obrońca", "sw": "Środkowy Obrońca",
    "dl": "Lewy Obrońca", "dr": "Prawy Obrońca", "wbl": "Lewy Wahadłowy", "wbr": "Prawy Wahadłowy",
    "dm": "Defensywny Pomocnik", "mc": "Środkowy Pomocnik", "ml": "Lewy Pomocnik", "mr": "Prawy Pomocnik",
    "amc": "Ofensywny Pomocnik", "aml": "Lewy Skrzydłowy", "amr": "Prawy Skrzydłowy", "stc": "Napastnik",
}
# Kod pozycji z fmsave -> polski skrot (jak na boisku w aplikacji)
SKROT_POZYCJI = {"gk": "BR", "dc": "ŚO", "sw": "ŚO", "dl": "LO", "dr": "PO", "wbl": "LWAH", "wbr": "PWAH",
                 "dm": "DP", "mc": "ŚP", "amc": "OP", "ml": "LP", "mr": "PP", "aml": "LS", "amr": "PS",
                 "stc": "N"}
# Kolejnosc rozstrzygania remisow w ocenach pozycji (przy remisie wygrywa pozycja klasyczna:
# DL/DR przed WB, MC przed AMC - do pul Wahadlowy i Ofensywny Pomocnik trafiaja specjalisci)
KOLEJNOSC_KODOW = ("gk", "dc", "sw", "dr", "dl", "wbr", "wbl", "dm", "mc", "amc", "mr", "ml", "amr", "aml", "stc")
OCENA_NATURALNA = 18   # pozycja "naturalna" w FM to ocena 18-20
MAKS_KLUBOW_W_LIDZE = 40   # wieksza "tabela" to nie liga (np. zbiorcza tabela towarzyska)
MIN_KLUBOW_W_LIDZE = 6     # mniejsze tabele to fragmenty (1 klub = "100% z jednego kraju")
MAKS_KLUBOW_W_TERMINARZU = 80
OKNO_SEZONU_WSTECZ = timedelta(days=240)    # od poczatku biezacego sezonu...
OKNO_SEZONU_NAPRZOD = timedelta(days=300)   # ...do jego konca (wlacznie z nierozegranymi kolejkami)

# Liczniki sezonowe potrzebne do statystyk per 90 i odsetkow
POLA_LICZNIKOW = (
    "minutes", "goals", "expected_goals", "non_penalty_expected_goals", "expected_assists", "shots",
    "shots_on_target", "open_play_key_passes", "pressures_completed", "interceptions", "possession_won",
    "possession_lost", "passes_attempted", "progressive_passes", "aerial_challenges_attempted",
    "headers_won", "dribbles", "expected_goals_prevented", "saves_held", "saves_parried", "saves_tipped",
    "shots_on_target_faced", "crosses_completed", "clear_cut_chances_created", "high_intensity_sprints",
    "distance_km", "assists", "passes_completed", "tackles_completed", "yellow_cards", "red_cards",
    "mistakes_leading_to_goal",
)
# Poziom szczegolowosci wiersza statystyk zalezy od rozgrywek (np. druzyny rezerw graja w ligach bez
# szczegolowych statystyk). Pola, ktorych rozgrywki nie licza, zapis podaje jako 0 (a nie brak danych),
# wiec trzeba je rozpoznac po wierszu:
#  - pelny: wszystkie statystyki; rozpoznawany po przebiegnietym dystansie (zawodnik z pola ~10 km/90,
#    bramkarz ~5 km/90). Wiersz z dystansem, ale duzo mniejszym, obejmuje tylko czesc meczow ze
#    szczegolowymi statystykami - liczony jak podstawowy, bo jego "zera" zanizalyby wynik,
#  - posredni: bez dystansu, z podaniami i odbiorami, ktore wygladaja na generowane przez gre (mediana
#    rowno 20 podan/90, odbiorow dwa razy wiecej niz w pelnych) - wiarygodne sa tylko gole, xG, xA, strzaly,
#  - podstawowy: jak posredni, plus odzyskane/stracone pilki, kartki i 100% sytuacje.
# Kluczowe podania i dosrodkowania w niepelnych wierszach sa mocno zanizone - tylko z pelnych.
PELNY, POSREDNI, PODSTAWOWY = "pełny", "pośredni", "podstawowy"
MIN_KM_PELNEGO = 7.0            # km na 90 min (zawodnik z pola); bramkarz - polowa
MIN_PODAN_POSREDNICH = 10       # podan na 90 min: mniej to pojedyncze podania z niepelnego wiersza
POZIOMY_POLA = {
    **{p: {PELNY} for p in ("progressive_passes", "dribbles", "distance_km", "high_intensity_sprints",
                            "aerial_challenges_attempted", "headers_won", "interceptions", "pressures_completed",
                            "saves_held", "saves_parried", "saves_tipped", "shots_on_target_faced",
                            "expected_goals_prevented", "passes_attempted", "passes_completed", "tackles_completed",
                            "open_play_key_passes", "crosses_completed", "mistakes_leading_to_goal")},
    **{p: {PELNY, PODSTAWOWY} for p in ("possession_won", "possession_lost", "yellow_cards", "red_cards",
                                        "clear_cut_chances_created")},
}   # pozostale pola (gole, xG, xA, strzaly, asysty): wszystkie poziomy
MIN_MINUT_POLA = 270            # ponizej (i ponizej 25% minut zawodnika) pole niepelne = brak danych
UDZIAL_PELNYCH_OSTRZEZENIE = 0.75   # mniej minut z pelnymi statystykami -> "Statystyki_niepełne"
# Liczniki sum druzyn (profil druzyny na tle ligi) - sumy po wierszach sezonu zawodnikow danego klubu
POLA_DRUZYNY = (
    "minutes", "goals", "expected_goals", "shots", "shots_on_target", "passes_attempted", "passes_completed",
    "progressive_passes", "key_passes", "clear_cut_chances_created", "crosses_attempted", "crosses_completed",
    "dribbles", "tackles_attempted", "tackles_completed", "aerial_challenges_attempted", "headers_won",
    "interceptions", "possession_won", "possession_lost", "pressures_attempted", "pressures_completed", "blocks",
    "clearances", "fouls_made", "yellow_cards", "red_cards", "mistakes_leading_to_goal", "distance_km",
    "high_intensity_sprints",
)

# Kolumna w aplikacji -> licznik per 90
PER_90 = {
    "Oczekiwane asysty/90": "expected_assists",
    "Kluczowe podania z gry/90": "open_play_key_passes",
    "Liczba goli na 90 min": "goals",
    "Oczekiwane gole bez karnych/90": "non_penalty_expected_goals",
    "Udane próby pressingu/90": "pressures_completed",
    "Przechwyty/90": "interceptions",
    "Odzyskane piłki/90": "possession_won",
    "Stracone piłki/90": "possession_lost",
    "Próby podań/90": "passes_attempted",
    "Podania progresywne/90": "progressive_passes",
    "Liczba dryblingów/90": "dribbles",
    "Uniknięte oczekiwane gole/90": "expected_goals_prevented",
    "Udane dośrodkowania/90": "crosses_completed",
    "Stworzone 100% sytuacje/90": "clear_cut_chances_created",
    "Sprinty/90": "high_intensity_sprints",
    "Dystans (km)/90": "distance_km",
    "Udane odbiory/90": "tackles_completed",
    "Wygrane główki/90": "headers_won",
    "Asysty/90": "assists",
    "Błędy prowadzące do gola/90": "mistakes_leading_to_goal",
}


@dataclass(frozen=True)
class OpcjeZapisu:
    rodzaj_statystyk: str = "league"      # "league" (liga) albo "overall" (wszystkie rozgrywki)
    min_minut: int = 300
    kurs_waluty: float = KURS_DOMYSLNY
    wszystkie_naturalne_pozycje: bool = True   # zawodnik w kazdej puli, w ktorej jest naturalny (ocena >= 18)
    tylko_kluby_w_lidze: bool = True
    wolni_agenci: bool = True             # zawodnicy bez klubu (z minutami w sezonie) w puli
    # sezon statystyk: "auto" (biezacy; na poczatku sezonu ostatni zakonczony dla zawodnikow bez minut),
    # "biezacy" (tylko biezacy), "ostatni" / "przedostatni" (zakonczone sezony z archiwum gry, dla wszystkich)
    sezon_statystyk: str = "auto"


@dataclass(frozen=True)
class Liga:
    competition_id: int
    database_id: int | None
    nazwa: str | None

    @property
    def etykieta(self):
        if self.nazwa:
            return self.nazwa
        if self.database_id is not None and self.database_id < 0:
            return f"Liga krajowa #{-self.database_id}"
        return f"Rozgrywki #{self.database_id if self.database_id is not None else self.competition_id}"


@dataclass
class WynikZapisu:
    dane: dict
    data_gry: date | None = None
    moj_klub: str | None = None
    moj_klub_uid: int | None = None
    nazwa_zapisu: str = ""
    build: str = ""
    ostrzezenia: list = field(default_factory=list)
    liczniki: dict = field(default_factory=dict)
    moje_kluby: list = field(default_factory=list)     # [{"uid", "nazwa"}] - wszystkie prowadzone druzyny
    ligi: list = field(default_factory=list)           # podsumowanie lig: klucz, domyslna, liczba, kluby, kraj
    druzyny: dict = field(default_factory=dict)        # club_uid -> sumy licznikow sezonu (profil druzyny)
    tabele: dict = field(default_factory=dict)         # club_uid prowadzonego klubu -> tabela jego ligi
    budzety: dict = field(default_factory=dict)        # club_uid prowadzonego klubu -> budzet z finansow
    kraje_auto: dict = field(default_factory=dict)     # nation_id -> nazwa kraju z klubow-kotwic
    kraje_baza: dict = field(default_factory=dict)     # nation_id -> nazwa z tabeli po numerze bazy gry
    menedzer: str | None = None                        # czlowiek prowadzacy kariere (klucz historii)
    menedzer_nazwa: str | None = None                  # imie i nazwisko menedzera (naglowek aplikacji)
    taktyki: dict = field(default_factory=dict)        # club_uid prowadzonego klubu -> taktyki pierwszej druzyny
    kontrola: dict = field(default_factory=dict)       # kontrola jakosci odczytu (fm_moneyball/kontrola.py)
    mecze: dict = field(default_factory=dict)          # club_uid (tekst) -> mecze moich klubow i ich rywali (mecze.py)
    finanse: dict = field(default_factory=dict)        # club_uid (tekst) -> miesiace finansow (finanse.py)
    sezony_statystyk: dict = field(default_factory=dict)  # "2027/28" -> liczba zawodnikow z tym sezonem statystyk


# =============================================================================
# CZYSTE FUNKCJE (testowalne bez pliku zapisu)
# =============================================================================
def oceny_pozycji(pozycje):
    """Rekord Positions -> {kod: ocena}."""
    return {kod: int(getattr(pozycje, kod, 0) or 0) for kod in KOLEJNOSC_KODOW}


def glowna_pozycja(pozycje):
    """Kod pozycji z najwyzsza ocena (remis rozstrzyga KOLEJNOSC_KODOW) albo None."""
    oceny = oceny_pozycji(pozycje)
    najlepsza = max(oceny.values(), default=0)
    if najlepsza <= 0:
        return None
    return next(kod for kod in KOLEJNOSC_KODOW if oceny[kod] == najlepsza)


def grupy_pozycji(pozycje, wszystkie_naturalne=False, naturalne=None):
    """
    Lista pozycji (pul) zawodnika: glowna, a opcjonalnie wszystkie naturalne. Naturalne bierzemy
    z `naturalne` (kody z natural_positions - to samo zrodlo co kolumna "Pozycje"), a bez nich
    z ocen (>= 18).
    """
    glowna = glowna_pozycja(pozycje)
    if glowna is None:
        return []
    grupy = [POZYCJA_Z_KODU[glowna]]
    if wszystkie_naturalne:
        if naturalne:
            kody = [str(k).lower() for k in naturalne]
        else:
            kody = [kod for kod, ocena in oceny_pozycji(pozycje).items() if ocena >= OCENA_NATURALNA]
        for kod in kody:
            grupa = POZYCJA_Z_KODU.get(kod)
            if grupa and grupa not in grupy:
                grupy.append(grupa)
    return grupy


def preferowana_noga(lewa, prawa):
    """
    Sila nog (1-20) -> etykieta jak w FM. Progi sa przyblizeniem: slabsza noga >= 15 to
    'Obunożny', <= 5 to 'Wyłącznie ...', pomiedzy - zwykla przewaga jednej nogi.
    """
    if not lewa and not prawa:
        return None
    slabsza, mocniejsza_lewa = min(lewa, prawa), lewa > prawa
    if slabsza >= 15:
        return "Obunożny"
    if slabsza <= 5:
        return "Wyłącznie lewonożny" if mocniejsza_lewa else "Wyłącznie prawonożny"
    return "Lewonożny" if mocniejsza_lewa else "Prawonożny"


def poziom_wiersza(w):
    """Poziom szczegolowosci wiersza statystyk (patrz POZIOMY_POLA)."""
    minuty = getattr(w, "minutes", None) or 0
    if minuty <= 0:
        return PODSTAWOWY
    km = getattr(w, "distance_km", None) or 0
    bramkarz = getattr(w, "saves_held", None) is not None
    if km * 90 >= MIN_KM_PELNEGO * (0.5 if bramkarz else 1.0) * minuty:
        return PELNY
    podania = getattr(w, "passes_attempted", None) or 0
    return POSREDNI if km == 0 and podania * 90 >= MIN_PODAN_POSREDNICH * minuty else PODSTAWOWY


def sumuj_statystyki(wiersze, rodzaj):
    """Wiersze PlayerSeasonStats -> {player_uid: {licznik: suma}} dla wybranego rodzaju rozgrywek
    (zawodnik ma osobny wiersz dla kazdej druzyny, w ktorej gral w tym sezonie).
    Pola z POZIOMY_POLA sumowane sa tylko z wierszy, ktore je licza; ich minuty sa w "minuty_pol"."""
    sumy = defaultdict(lambda: defaultdict(float))
    obecne = defaultdict(set)
    minuty_pol = defaultdict(lambda: defaultdict(float))
    druzyny = defaultdict(lambda: defaultdict(float))      # (club_uid, team_slot) -> minuty
    oceny = defaultdict(lambda: [0.0, 0.0])      # srednia ocena wazona liczba ocenionych meczow
    for w in wiersze:
        if str(getattr(w, "kind", "")) != rodzaj:
            continue
        uid = w.player_uid
        poziom = poziom_wiersza(w)
        minuty = float(getattr(w, "minutes", None) or 0)
        if minuty:
            druzyny[uid][(getattr(w, "club_uid", None), getattr(w, "team_slot", None) or 0)] += minuty
        for pole in POLA_LICZNIKOW:
            poziomy = POZIOMY_POLA.get(pole)
            if poziomy is not None:
                if poziom not in poziomy:
                    continue
                minuty_pol[uid][pole] += minuty
            wartosc = getattr(w, pole, None)
            if wartosc is not None:
                sumy[uid][pole] += float(wartosc)
                obecne[uid].add(pole)
        ocena, mecze = getattr(w, "average_rating", None), getattr(w, "rated_appearances", None)
        if ocena is not None and mecze:
            oceny[uid][0] += float(ocena) * mecze
            oceny[uid][1] += mecze
    # Pola, ktorych zawodnik nie ma wcale (np. obrony u zawodnika z pola), zostaja None
    wynik = {uid: {p: (s[p] if p in obecne[uid] else None) for p in POLA_LICZNIKOW} for uid, s in sumy.items()}
    for uid in wynik:
        wynik[uid]["minuty_pol"] = {p: minuty_pol[uid].get(p, 0.0) for p in POZIOMY_POLA}
        wynik[uid]["druzyny"] = dict(druzyny[uid])
    for uid, (suma, mecze) in oceny.items():
        if uid in wynik and mecze:
            wynik[uid]["srednia_ocena"] = suma / mecze
    return wynik


# --- Sezon statystyk: biezacy sezon i archiwum gry --------------------------------------------------
# Gra archiwizuje zakonczone sezony (player_season_history: te same pola co biezacy sezon, season_year = rok
# rozpoczecia sezonu), ale kazda liga w innym dniu: 7 lipca Serie A ma juz nowy sezon 2028/29 (2027/28 w archiwum),
# a LaLiga wciaz ma 2027/28 jako biezacy. Dlatego rok biezacego sezonu jest ustalany osobno dla kazdej ligi
# (ostatni rok w archiwum jej zawodnikow + 1), a sezon statystyk wybiera sie po roku, nie "ostatni zakonczony".
# Tryb automatyczny: kazdy zawodnik ma swoj ostatni sezon z minutami - biezacy, gdy rozegral w nim co najmniej
# PROG_MINUT_SEZONU minut, inaczej ostatni zakonczony (z archiwum), jesli ma w nim wiecej minut.
PROG_MINUT_SEZONU = 450
# liga, w ktorej mniej niz tyle zawodnikow ma PROG_MINUT_SEZONU minut, dopiero zaczela sezon (w trakcie sezonu
# ok. 50%) - wtedy tryb automatyczny czyta archiwum (ok. 25 s)
UDZIAL_GRAJACYCH_POCZATKU = 0.30
MIN_ZAWODNIKOW_LIGI_POCZATKU = 40
RODZAJE_ARCHIWUM = {"league": {"league"}, "overall": {"league", "cup", "continental"}}


class _WierszArchiwum:
    """Wiersz archiwum widziany jak wiersz biezacego sezonu wybranego rodzaju (overall = liga + puchary)."""
    __slots__ = ("_w", "kind")

    def __init__(self, wiersz, rodzaj):
        self._w, self.kind = wiersz, rodzaj

    def __getattr__(self, nazwa):
        return getattr(self._w, nazwa)


def etykieta_sezonu(rok):
    return f"{rok}/{(rok + 1) % 100:02d}"


def rok_sezonu(data):
    """Rok rozpoczecia sezonu (od lipca) dla daty w grze."""
    return data.year if data.month >= 7 else data.year - 1


def _liga_zawodnika(zawodnik, liga_klubu):
    liga = (liga_klubu or {}).get(zawodnik.club_uid)
    return liga.competition_id if liga is not None else None


def poczatek_sezonu(liczniki, zawodnicy, liga_klubu=None, prog=PROG_MINUT_SEZONU):
    """Czy ktoras liga (z co najmniej MIN_ZAWODNIKOW_LIGI_POCZATKU zawodnikami) dopiero zaczela sezon - wiekszosc
    jej zawodnikow nie ma jeszcze PROG minut. Bez mapy lig - wszyscy zawodnicy z klubem jako jedna liga."""
    grupy = defaultdict(lambda: [0, 0])
    for z in zawodnicy:
        if z.club_uid is None:
            continue
        g = grupy[_liga_zawodnika(z, liga_klubu) if liga_klubu else 0]
        g[0] += 1
        g[1] += ((liczniki.get(z.uid) or {}).get("minutes") or 0) >= prog
    return any(n >= (MIN_ZAWODNIKOW_LIGI_POCZATKU if liga_klubu else 1) and grajacy / n < UDZIAL_GRAJACYCH_POCZATKU
               for n, grajacy in grupy.values())


def lata_biezace(archiwum_po_zawodniku, zawodnicy, liga_klubu):
    """{competition_id: rok biezacego sezonu ligi} = najczestszy (ostatni rok w archiwum + 1) wsrod jej zawodnikow."""
    po_lidze = defaultdict(Counter)
    for z in zawodnicy:
        wiersze = archiwum_po_zawodniku.get(z.uid)
        if wiersze:
            po_lidze[_liga_zawodnika(z, liga_klubu)][max(w.season_year for w in wiersze) + 1] += 1
    return {liga: c.most_common(1)[0][0] for liga, c in po_lidze.items()}


def wybierz_sezony(liczniki, archiwum, zawodnicy, liga_klubu, rodzaj, rok=None, data_gry=None,
                   prog=PROG_MINUT_SEZONU):
    """
    Liczniki biezacego sezonu + archiwum -> (liczniki, {player_uid: rok sezonu}).
    rok=None (automatycznie): zawodnik z mniej niz `prog` minutami bierze ostatni zakonczony sezon, w ktorym ma
    wiecej minut. rok=R: kazdy zawodnik ma sezon R - biezacy, gdy biezacy sezon jego ligi to R, inaczej z archiwum
    (bez sezonu R - bez statystyk).
    """
    rodzaje = RODZAJE_ARCHIWUM.get(rodzaj, {rodzaj})
    po_zawodniku = defaultdict(list)
    for w in archiwum:
        if str(getattr(w, "kind", "")) in rodzaje and (getattr(w, "minutes", None) or 0) > 0:
            po_zawodniku[w.player_uid].append(w)
    biezace = lata_biezace(po_zawodniku, zawodnicy, liga_klubu)
    domyslny = rok_sezonu(data_gry) if data_gry is not None else (max(biezace.values()) if biezace else None)
    wynik, sezony, wybrane = {}, {}, []
    for z in zawodnicy:
        wiersze = po_zawodniku.get(z.uid, [])
        biezacy_rok = biezace.get(_liga_zawodnika(z, liga_klubu))
        if biezacy_rok is None:
            biezacy_rok = max((w.season_year for w in wiersze), default=(domyslny or 0) - 1) + 1
        teraz = liczniki.get(z.uid)
        minuty = (teraz or {}).get("minutes") or 0
        if rok is None:
            cel = biezacy_rok
            if minuty < prog and wiersze:
                ostatni = max(w.season_year for w in wiersze)
                if sum(w.minutes or 0 for w in wiersze if w.season_year == ostatni) > minuty:
                    cel = ostatni
        else:
            cel = rok
        if cel == biezacy_rok:
            if teraz is not None:
                wynik[z.uid] = teraz
                sezony[z.uid] = cel
            continue
        z_roku = [w for w in wiersze if w.season_year == cel]
        if z_roku:
            wybrane += [_WierszArchiwum(w, rodzaj) for w in z_roku]
            sezony[z.uid] = cel
    wynik.update(sumuj_statystyki(wybrane, rodzaj))
    return wynik, sezony


def statystyki_z_archiwum(archiwum, liczniki, rodzaj, prog=PROG_MINUT_SEZONU, ktory=None):
    """Zgodnosc wsteczna (testy): tryb automatyczny bez mapy lig - tylko zawodnicy, ktorzy dostali archiwum."""
    uidy = set(liczniki) | {w.player_uid for w in archiwum}
    zawodnicy = [SimpleNamespace(uid=u, club_uid=None) for u in uidy]
    wynik, sezony = wybierz_sezony(liczniki, archiwum, zawodnicy, {}, rodzaj, prog=prog)
    if ktory:
        po = defaultdict(set)
        for w in archiwum:
            if str(getattr(w, "kind", "")) in RODZAJE_ARCHIWUM.get(rodzaj, {rodzaj}) and (w.minutes or 0) > 0:
                po[w.player_uid].add(w.season_year)
        wynik, sezony, wybrane = {}, {}, []
        for uid, lata in po.items():
            if len(lata) >= ktory:
                r = sorted(lata, reverse=True)[ktory - 1]
                wybrane += [_WierszArchiwum(w, rodzaj) for w in archiwum if w.player_uid == uid and w.season_year == r
                            and str(w.kind) in RODZAJE_ARCHIWUM.get(rodzaj, {rodzaj})]
                sezony[uid] = r
        return sumuj_statystyki(wybrane, rodzaj), sezony
    z_archiwum = {u: wynik[u] for u, r in sezony.items() if u in wynik and wynik[u] is not liczniki.get(u)}
    return z_archiwum, {u: sezony[u] for u in z_archiwum}


def sumuj_druzyny(wiersze, rodzaj):
    """Wiersze PlayerSeasonStats -> {club_uid: {licznik: suma, "nazwa", "ocena", "sklad": {player_uid: minuty}}}
    - statystyki pierwszych druzyn (wiersz zawodnika liczy sie dla klubu, w ktorym gral, takze po transferze
    w trakcie sezonu; rezerwy i druzyny mlodziezowe klubu sa pomijane)."""
    sumy = defaultdict(lambda: defaultdict(float))
    sklady = defaultdict(lambda: defaultdict(float))
    nazwy = {}
    obecne = set()        # pola, ktore zapis w ogole podaje (np. FM27 nie ma pressingu)
    for w in wiersze:
        if str(getattr(w, "kind", "")) != rodzaj or w.club_uid is None or (getattr(w, "team_slot", 0) or 0) != 0:
            continue
        s = sumy[w.club_uid]
        if w.minutes:
            sklady[w.club_uid][w.player_uid] += float(w.minutes)
        nazwy[w.club_uid] = w.club_name
        for pole in POLA_DRUZYNY:
            wartosc = getattr(w, pole, None)
            if wartosc is not None:
                s[pole] += float(wartosc)
                obecne.add(pole)
        ocena, mecze = getattr(w, "average_rating", None), getattr(w, "rated_appearances", None)
        if ocena is not None and mecze:
            s["_ocena_suma"] += float(ocena) * mecze
            s["_ocena_mecze"] += mecze
    wynik = {}
    for uid, s in sumy.items():
        # pole nieobecne w calym zapisie = brak danych (a nie 0 u kazdego klubu)
        d = {p: s.get(p, 0.0) if p in obecne else None for p in POLA_DRUZYNY}
        d["nazwa"] = nazwy.get(uid)
        d["ocena"] = s["_ocena_suma"] / s["_ocena_mecze"] if s.get("_ocena_mecze") else None
        d["sklad"] = dict(sklady[uid])
        wynik[uid] = d
    return wynik


def oceny_sezonu(wiersze):
    """Wiersze historii sezonu -> {player_uid: (srednia ocena wazona ocenionymi meczami, minuty)}."""
    sumy = defaultdict(lambda: [0.0, 0.0, 0.0])
    for w in wiersze:
        s = sumy[w.player_uid]
        s[2] += float(w.minutes or 0)
        if w.average_rating is not None and w.rated_appearances:
            s[0] += float(w.average_rating) * w.rated_appearances
            s[1] += w.rated_appearances
    return {uid: (s[0] / s[1], s[2]) for uid, s in sumy.items() if s[1]}


def oceny_poprzedniego_sezonu(sciezka, gracze, data_gry, rodzaj="league"):
    """
    Srednia ocena i minuty podanych zawodnikow w poprzednim sezonie (od 1 lipca) z historii sezonow zapisu.
    Osobne otwarcie pliku: pierwsze zapytanie dekoduje cala historie (ok. minuty), wiec serwer robi to w tle.
    """
    import fmsave
    poprzedni = (data_gry.year if data_gry.month >= 7 else data_gry.year - 1) - 1
    with _otworz(sciezka) as zapis:
        wiersze = zapis.player_season_history().where(season_year=poprzedni, kind=fmsave.SeasonStatsKind(rodzaj))
        return oceny_sezonu(w for w in wiersze if w.player_uid in gracze)


def budzet_klubu(miesiace, club_uid, kurs):
    """
    Ostatni miesiac finansow klubu -> {transfer (pozostaly budzet transferowy), place_wolne (budzet placowy
    minus obecne place, na tydzien), place_budzet, place_wydatki, miesiac} w EUR albo None.
    """
    klubu = [m for m in miesiace if m.club_uid == club_uid and m.month is not None]
    if not klubu:
        return None
    m = max(klubu, key=lambda m: m.month)
    eur = lambda x: None if x is None else float(x) * kurs   # noqa: E731
    budzet, wydatki = eur(m.wage_budget_weekly), eur(m.wage_payroll_weekly)
    return {"transfer": eur(m.transfer_budget_remaining), "transfer_przydzielony": eur(m.transfer_budget_allocated),
            "place_budzet": budzet, "place_wydatki": wydatki,
            "place_wolne": max(0.0, budzet - wydatki) if budzet is not None and wydatki is not None else None,
            "miesiac": m.month.isoformat()}


PIERWSZA_DRUZYNA = "Pierwsza drużyna"
INNA_DRUZYNA = "Rezerwy / juniorzy"


def etykiety_druzyn(mecze, rozgrywki, kluby, nazwy=None):
    """
    {club_uid: {slot: nazwa rozgrywek}} dla druzyn (slot > 0) podanych klubow - najczestsze rozgrywki
    w terminarzu danej druzyny klubu (np. liga mlodziezowa). Druzyna bez meczow nie ma wpisu.
    """
    nazwy = nazwy or {}
    baza = {r.id: r.database_id for r in rozgrywki}
    nazwa_rozgrywek = {r.id: r.name for r in rozgrywki}
    licznik = defaultdict(Counter)
    for m in mecze:
        for uid, slot in ((m.home_club_uid, m.home_team_slot), (m.away_club_uid, m.away_team_slot)):
            if uid in kluby and slot:
                licznik[(uid, slot)][m.competition_id] += 1
    wynik = defaultdict(dict)
    for (uid, slot), c in licznik.items():
        comp = c.most_common(1)[0][0]
        wynik[uid][slot] = nazwy.get(baza.get(comp)) or nazwa_rozgrywek.get(comp)
    return dict(wynik)


def dopisz_druzyny(dane, etykiety):
    """Kolumna 'Drużyna': pierwsza druzyna (slot 0) albo rezerwy/juniorzy (z nazwa rozgrywek, gdy znana)."""
    for df in dane.values():
        if df.empty or 'Drużyna_slot' not in df.columns:
            continue
        def etykieta(wiersz):
            slot = wiersz['Drużyna_slot']
            if pd.isna(slot) or int(slot) == 0:
                return PIERWSZA_DRUZYNA
            nazwa = etykiety.get(wiersz['Klub_UID'], {}).get(int(slot))
            return f"{INNA_DRUZYNA} ({nazwa})" if nazwa else INNA_DRUZYNA
        df['Drużyna'] = df[['Drużyna_slot', 'Klub_UID']].apply(etykieta, axis=1)
    return dane


def tabela_ligi(tabele, competition_id, club_uid):
    """
    Tabela ligi klubu -> slownik do profilu druzyny albo None. Rozgrywki moga miec w zapisie kilka tabel
    (np. inne etapy) - wybierana jest najwieksza tabela tych rozgrywek, w ktorej jest klub.
    """
    pasujace = [t for t in tabele if t.competition_id == competition_id
                and any(r.club_uid == club_uid for r in t.rows)]
    for t in sorted(pasujace, key=lambda t: -len(t.rows))[:1]:
        return {"competition_id": t.competition_id, "wiersze": [
                {"club_uid": r.club_uid, "klub": r.club_name, "pozycja": r.position, "mecze": r.played,
                 "wygrane": r.won, "remisy": r.drawn, "porazki": r.lost, "gole": r.goals_for,
                 "stracone": r.goals_against, "punkty": r.points} for r in t.rows]}
    return None


def _iloraz(licznik, mianownik, mnoznik=1.0):
    if licznik is None or not mianownik:
        return np.nan
    return licznik / mianownik * mnoznik


def statystyki_kanoniczne(liczniki):
    """Sumy licznikow -> kolumny aplikacji (per 90 i odsetki). Pole liczone tylko w czesci rozgrywek
    zawodnika jest dzielone przez minuty tych rozgrywek; gdy bylo ich za malo - brak danych (model wstawia
    wtedy srednia puli zamiast kary za "zero", ktorego rozgrywki nie mierza)."""
    liczniki = dict(liczniki or {})
    minuty = liczniki.get("minutes") or 0
    minuty_pol = liczniki.get("minuty_pol") or {}
    for pole, m in minuty_pol.items():
        if m < minuty and m < max(MIN_MINUT_POLA, 0.25 * minuty):
            liczniki[pole] = None
    wynik = {"Minuty": minuty}
    for kolumna, pole in PER_90.items():
        wynik[kolumna] = _iloraz(liczniki.get(pole), minuty_pol.get(pole, minuty), 90.0)
    pelne = minuty_pol.get("interceptions", minuty)
    wynik["Statystyki_niepełne"] = bool(minuty) and pelne < UDZIAL_PELNYCH_OSTRZEZENIE * minuty
    wynik["Celność podań (%)"] = _iloraz(liczniki.get("passes_completed"), liczniki.get("passes_attempted"), 100.0)
    kartki = None if liczniki.get("yellow_cards") is None else \
        liczniki["yellow_cards"] + 3 * (liczniki.get("red_cards") or 0)
    wynik["Kartki/90"] = _iloraz(kartki, minuty_pol.get("yellow_cards", minuty), 90.0)
    strzaly = liczniki.get("shots")
    wynik["Oczekiwane gole na strzał"] = _iloraz(liczniki.get("expected_goals"), strzaly)
    wynik["Średnia ocena"] = liczniki.get("srednia_ocena", np.nan)
    # "Skut (%)" w FM to skutecznosc (gole / strzaly) - potwierdzone na zapisie; celnosc osobno
    wynik["Skuteczność strzałów (%)"] = _iloraz(liczniki.get("goals"), strzaly, 100.0)
    wynik["Celność strzałów (%)"] = _iloraz(liczniki.get("shots_on_target"), strzaly, 100.0)
    wynik["% wygranych pojedynków główkowych"] = _iloraz(
        liczniki.get("headers_won"), liczniki.get("aerial_challenges_attempted"), 100.0)
    # Pola bramkarskie sa tylko u bramkarzy (u reszty None); bez nich xG zapobiegniete nie ma sensu
    obrony = [liczniki.get(p) for p in ("saves_held", "saves_parried", "saves_tipped")]
    bramkarz = all(o is not None for o in obrony)
    wynik["Skuteczność obron (%)"] = (
        _iloraz(sum(obrony), liczniki.get("shots_on_target_faced"), 100.0) if bramkarz else np.nan)
    wynik["Obrony chwytem (%)"] = _iloraz(obrony[0], sum(obrony), 100.0) if bramkarz else np.nan
    if not bramkarz:
        wynik["Uniknięte oczekiwane gole/90"] = np.nan
    return wynik


WOLNY_AGENT = "Wolny agent"


def minuty_lig(druzyny, liga_klubu):
    """
    {(club_uid, team_slot): minuty} -> JSON [[liga_klucz, liga_domyslna, minuty], ...] - gdzie zawodnik grał.
    Pierwsza druzyna klubu z wykryta liga -> ta liga; rezerwy, mlodziez (inny slot albo osobny klub, np.
    "U23", "B") i ligi niewykryte -> wpis [None, None, minuty] ("rezerwy i inne rozgrywki").
    """
    sumy = defaultdict(float)
    for (klub, slot), minuty in (druzyny or {}).items():
        liga = liga_klubu.get(klub) if not slot else None
        klucz = (liga.database_id, Liga(liga.competition_id, liga.database_id, None).etykieta) if liga else (None, None)
        sumy[klucz] += minuty
    if not sumy:
        return None
    return json.dumps([[k, d, round(m)] for (k, d), m in sorted(sumy.items(), key=lambda kv: -kv[1])])


def wiersz_zawodnika(zawodnik, liczniki, liga, opcje, kontuzje=0, liga_klubu=None):
    """Rekord Player (+ jego liczniki sezonowe, liga klubu, liczba kontuzji) -> slownik kolumn aplikacji."""
    kurs = opcje.kurs_waluty
    wolny = zawodnik.club_uid is None
    wartosc = None
    if wolny:
        wartosc = 0.0       # wolny agent: bez kwoty odstepnego
    elif str(getattr(zawodnik, "transfer_value_state", "ok")) == "ok" and zawodnik.transfer_value is not None:
        wartosc = zawodnik.transfer_value * kurs
    kontrakt = getattr(zawodnik, "contract", None)
    tygodniowka = kontrakt.wage * kurs if kontrakt is not None and kontrakt.wage is not None else None
    koniec = kontrakt.end if kontrakt is not None else None
    koniec_wyp = getattr(zawodnik, "loan_end", None) if getattr(zawodnik, "on_loan", False) else None
    domyslna = WOLNY_AGENT if wolny else (Liga(liga.competition_id, liga.database_id, None).etykieta if liga else None)

    wiersz = {
        "Piłkarz": zawodnik.name,
        "Wiek": zawodnik.age,
        "Klub": WOLNY_AGENT if wolny else zawodnik.club_name,
        "Liga": WOLNY_AGENT if wolny else (liga.etykieta if liga else None),
        "Liga_klucz": liga.database_id if liga and not wolny else None,
        "Liga_domyslna": domyslna,
        "Wolny_agent": wolny,
        "Wypożyczenie_do": pd.Timestamp(koniec_wyp) if koniec_wyp else pd.NaT,
        "Kontuzje_2_lata": kontuzje,
        # fmsave podaje kody wielkimi literami ("DC", "WBL") - stad .lower()
        "Pozycja": ", ".join(dict.fromkeys(SKROT_POZYCJI.get(k.lower(), k.upper())
                                           for k in (zawodnik.natural_positions or ()))) or None,
        "Kraj_ID": getattr(zawodnik, "nation_id", None),
        "Preferowana noga": preferowana_noga(zawodnik.left_foot, zawodnik.right_foot),
        "Cena": fmt_eur(wartosc),
        "Wartość_Numeryczna": np.nan if wartosc is None else float(wartosc),
        "Płaca": None if tygodniowka is None else f"{fmt_eur(tygodniowka)} tyg.",
        "Zarobki_Numeryczne": np.nan if tygodniowka is None else float(tygodniowka) * 52,
        "Wygasa": f"{koniec.day}.{koniec.month}.{koniec.year}" if koniec else None,
        "Wygasa_Data": pd.Timestamp(koniec) if koniec else pd.NaT,
        "Wypożyczony": bool(getattr(zawodnik, "on_loan", False)),
        # druzyna w klubie: 0 = pierwsza, inne = rezerwy, druzyny B i mlodziezowe
        "Drużyna_slot": getattr(zawodnik, "team_slot", None),
        "UID": zawodnik.uid,
        "Klub_UID": zawodnik.club_uid,
        "Minuty_lig": minuty_lig((liczniki or {}).get("druzyny"), liga_klubu) if liga_klubu is not None else None,
    }
    # Ocena (1-20) na kazdej puli pozycji = najlepsza z jej kodow; pokazuje latwosc przekwalifikowania
    oceny = oceny_pozycji(zawodnik.positions) if getattr(zawodnik, "positions", None) is not None else {}
    for grupa in POZYCJE:
        kody = [k for k, g in POZYCJA_Z_KODU.items() if g == grupa]
        wiersz[kolumna_oceny(grupa)] = max((oceny.get(k, 0) for k in kody), default=None) if oceny else None
    wiersz.update(dane_fm(zawodnik, kurs))
    wiersz.update(statystyki_kanoniczne(liczniki))
    return wiersz


# kody klauzul odstepnego (fmsave ClauseKind): ogolna, dla klubow zagranicznych, krajowych z wyzszej ligi, krajowych
KLAUZULE_ODSTEPNEGO = {0x00: "Klauzula_ogolna", 0x10: "Klauzula_zagraniczna", 0x11: "Klauzula_wyzsza_liga",
                       0x12: "Klauzula_krajowa"}


def _liczba(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


def dane_fm(zawodnik, kurs):
    """
    Dane do funkcji FM (fm_gra): widoczne atrybuty 1-20 ('Atr|<atrybut>'), kraj klubu, status w kadrze,
    kraje i kluby wychowania (home-grown, tekst 'id;id') oraz klauzule odstepnego (kwoty w walucie aplikacji;
    krajowa z data wygasniecia - parametr klauzuli to dni od poczatku kontraktu).
    """
    wynik = {}
    atrybuty = getattr(zawodnik, "attributes", None)
    if atrybuty is not None:
        from fm_moneyball.fm_gra import ATRYBUTY, PREFIKS_ATRYBUTU
        for nazwa in ATRYBUTY:
            wartosc = _liczba(getattr(atrybuty, nazwa, None))
            wynik[PREFIKS_ATRYBUTU + nazwa] = wartosc if wartosc is not None and 1 <= wartosc <= 20 else None
    wynik["Klub_kraj_ID"] = _liczba(getattr(zawodnik, "club_nation_id", None))
    for kolumna, pole in (("HG_kraje", "home_grown_nation_ids"), ("HG_kluby", "home_grown_club_uids")):
        ids = [str(int(i)) for i in (getattr(zawodnik, pole, None) or ()) if _liczba(i) is not None]
        wynik[kolumna] = ";".join(ids) or None
    kontrakt = getattr(zawodnik, "contract", None)
    status = getattr(kontrakt, "squad_status", None) if kontrakt is not None else None
    wynik["Status_kadry"] = _liczba(getattr(status, "raw", None)) if status is not None else None
    for kolumna in KLAUZULE_ODSTEPNEGO.values():
        wynik[kolumna] = np.nan
    wynik["Klauzula_krajowa_do"] = pd.NaT
    for klauzula in (getattr(kontrakt, "clauses", None) or ()) if kontrakt is not None else ():
        kod = getattr(getattr(klauzula, "kind", None), "raw", None)
        kwota = _liczba(getattr(klauzula, "value", None))
        kolumna = KLAUZULE_ODSTEPNEGO.get(kod)
        if kolumna is None or not kwota or kwota <= 0:
            continue
        kwota = float(kwota) * kurs
        if np.isnan(wynik[kolumna]) or kwota < wynik[kolumna]:
            wynik[kolumna] = kwota
            if kolumna == "Klauzula_krajowa":
                dni, start = _liczba(getattr(klauzula, "parameter", None)), getattr(kontrakt, "start", None)
                wynik["Klauzula_krajowa_do"] = pd.Timestamp(start) + pd.Timedelta(days=dni) if dni and start else pd.NaT
    return wynik


def zbuduj_ramki(zawodnicy, liczniki_po_uid, liga_klubu, opcje, moje_kluby=(), kontuzje=None, sezon_archiwalny=None):
    """
    Zawodnicy + liczniki + liga kazdego klubu -> {pozycja: kanoniczny DataFrame}.
    Pomija zawodnikow bez wieku, ponizej progu minut i (opcjonalnie) z klubow, ktorych nie udalo
    sie przypisac do ligi krajowej. Wolni agenci trafiaja do puli, gdy opcje.wolni_agenci.
    Zawodnicy moich klubow (`moje_kluby`) trafiaja zawsze - potrzebni do analizy kadry.
    """
    moje_kluby = set(moje_kluby)
    kontuzje = kontuzje or {}
    wiersze = {p: [] for p in POZYCJE}
    for zawodnik in zawodnicy:
        if not zawodnik.age:
            continue
        moj = zawodnik.club_uid in moje_kluby
        if zawodnik.club_uid is None:
            if not opcje.wolni_agenci:
                continue
            liga = None
        else:
            liga = liga_klubu.get(zawodnik.club_uid)
            if liga is None and opcje.tylko_kluby_w_lidze and not moj:
                continue
        liczniki = liczniki_po_uid.get(zawodnik.uid)
        minuty = (liczniki or {}).get("minutes") or 0
        if minuty < opcje.min_minut and not moj:
            continue
        grupy = grupy_pozycji(zawodnik.positions, opcje.wszystkie_naturalne_pozycje,
                              getattr(zawodnik, "natural_positions", None))
        if not grupy:
            continue
        wiersz = wiersz_zawodnika(zawodnik, liczniki, liga, opcje, kontuzje.get(zawodnik.uid, 0), liga_klubu)
        rok = (sezon_archiwalny or {}).get(zawodnik.uid)
        wiersz["Sezon statystyk"] = etykieta_sezonu(rok) if rok is not None else None
        wiersz["Pula_główna"] = grupy[0]
        wiersz["Pule"] = "; ".join(grupy)
        # kolumna "Pozycje" zawiera kazda pule zawodnika (takze glowna, gdy nie jest naturalna)
        skroty = [s for s in (wiersz["Pozycja"] or "").split(", ") if s]
        for grupa in grupy:
            if SKROT_POZYCJI_APLIKACJI[grupa] not in skroty:
                skroty.append(SKROT_POZYCJI_APLIKACJI[grupa])
        wiersz["Pozycja"] = ", ".join(skroty) or None
        for grupa in grupy:
            wiersze[grupa].append(wiersz)
    return {p: dopelnij_schemat(pd.DataFrame(w)) for p, w in wiersze.items() if w}


@dataclass(frozen=True)
class KandydatLigi:
    rozmiar: int
    competition_id: int
    database_id: int | None
    kraj: int | None = None      # dominujacy kraj klubow w tabeli


def opis_tabeli(tabela, nacja):
    """(wiersze pierwszych druzyn, dominujacy kraj, jego udzial) - kluby bez kraju liczone jako obce."""
    wiersze = [w for w in tabela.rows
               if w.club_uid is not None and getattr(w, "team_slot", None) in (0, None)]
    znane = [nacja.get(w.club_uid) for w in wiersze if nacja.get(w.club_uid) is not None]
    if not znane:
        return wiersze, None, 0.0
    kraj, ile = Counter(znane).most_common(1)[0]
    return wiersze, kraj, ile / len(wiersze)


# Numery z nowszego fmsave -> klucz uzywany dotad w programie. Liga belgijska nie miala numeru (klucz zastepczy
# -131), a od fmsave 0.24 ma numer 1; stary klucz zostaje, zeby nie zgubic nazwy, korekty ligi i ustawien uzytkownika.
KLUCZE_ZGODNE = {1: -131}


def klucz_rozgrywek(baza, competition_id, kraj):
    """
    Klucz rozgrywek w mapie nazw: id z bazy gry, a gdy go brak (np. liga belgijska w FM26 ma
    database_id = None) - zastepczy klucz -kraj. Jest staly miedzy zapisami tej samej bazy, wiec
    taka lige tez mozna nazwac w dane/nazwy_rozgrywek.csv (np. "-131,Jupiler Pro League").
    """
    db_id = baza.get(competition_id)
    if db_id is None and kraj is not None:
        return -kraj
    return KLUCZE_ZGODNE.get(db_id, db_id)


def kluby_drugorzedne(kluby):
    """
    Kluby, dla ktorych istnieje inny klub o tej samej nazwie i kraju z nizszym uid. W FM26 to
    przede wszystkim druzyny kobiece (np. A.S. Roma 1100 i 2000209836, FC Twente 1009 i 37087234).
    """
    najstarszy = {}
    for klub in kluby:
        nazwa = (getattr(klub, "name", None) or "").strip().lower()
        if nazwa:
            klucz = (nazwa, getattr(klub, "nation_id", None))
            najstarszy[klucz] = min(najstarszy.get(klucz, klub.uid), klub.uid)
    return {k.uid for k in kluby
            if (getattr(k, "name", None) or "").strip()
            and najstarszy[((k.name or "").strip().lower(), getattr(k, "nation_id", None))] != k.uid}


def _czy_krajowe(uidy, nacja, drugorzedne, prog_krajowy, min_klubow, maks_klubow, statystyki=None):
    """Kraj rozgrywek albo None, gdy to nie liga krajowa (miedzynarodowe, za male/duze, kobiece)."""
    def odrzuc(powod):
        if statystyki is not None:
            statystyki[powod] += 1
        return None
    n = len(uidy)
    if not min_klubow <= n <= maks_klubow:
        return odrzuc("rozmiar")
    znane = [nacja.get(u) for u in uidy if nacja.get(u) is not None]
    if not znane:
        return odrzuc("bez_kraju")
    kraj, ile = Counter(znane).most_common(1)[0]
    if ile / n < prog_krajowy:
        return odrzuc("miedzynarodowe")
    if sum(u in drugorzedne for u in uidy) / n >= 0.5:
        return odrzuc("kobiece_lub_drugorzedne")
    return kraj


def kandydaci_lig_z_terminarza(mecze, rozgrywki, kluby, data_gry=None, prog_krajowy=0.8,
                               drugorzedne=None, statystyki=None):
    """
    Liga klubu z terminarza: rozgrywki, w ktorych pierwsza druzyna gra kolejki ligowe (mecz bez
    rundy) w biezacym sezonie - lacznie z kolejkami jeszcze nierozegranymi. Dziala takze, gdy tabela
    ligi nie istnieje (Belgia w play-offach, Serie A przed startem sezonu) i nie daje fragmentow.
    Rozgrywki sa krajowe, gdy >= `prog_krajowy` uczestnikow jest z jednego znanego kraju, maja
    MIN_KLUBOW_W_LIDZE..MAKS_KLUBOW_W_TERMINARZU klubow i nie sa rozgrywkami kobiecymi.
    Zwraca {club_uid: [KandydatLigi(rozmiar=liczba meczow, ...), ...]} od najwiekszej liczby meczow.
    """
    nacja = {k.uid: getattr(k, "nation_id", None) for k in kluby}
    baza = {r.id: r.database_id for r in rozgrywki}
    drugorzedne = kluby_drugorzedne(kluby) if drugorzedne is None else drugorzedne
    uczestnicy = defaultdict(set)
    mecze_klubu = defaultdict(Counter)
    for m in mecze:
        if m.round is not None or m.competition_id is None:
            continue
        if data_gry is not None:
            if m.date is None or not (data_gry - OKNO_SEZONU_WSTECZ <= m.date <= data_gry + OKNO_SEZONU_NAPRZOD):
                continue
        strony = ((m.home_club_uid, m.home_team_slot), (m.away_club_uid, m.away_team_slot))
        if any(uid is None or slot not in (0, None) for uid, slot in strony):
            continue
        for uid, _ in strony:
            uczestnicy[m.competition_id].add(uid)
            mecze_klubu[uid][m.competition_id] += 1
    krajowe = {}
    for comp, uidy in uczestnicy.items():
        kraj = _czy_krajowe(uidy, nacja, drugorzedne, prog_krajowy, MIN_KLUBOW_W_LIDZE,
                            MAKS_KLUBOW_W_TERMINARZU, statystyki)
        if kraj is not None:
            krajowe[comp] = kraj
    wynik = {}
    for uid, licznik in mecze_klubu.items():
        lista = [KandydatLigi(ile, comp, klucz_rozgrywek(baza, comp, krajowe[comp]), krajowe[comp])
                 for comp, ile in licznik.items() if comp in krajowe]
        if lista:
            wynik[uid] = sorted(lista, key=lambda k: (-k.rozmiar, k.competition_id))
    return wynik


def kandydaci_lig(tabele, rozgrywki, kluby, prog_krajowy=0.8, drugorzedne=None):
    """
    Wszystkie krajowe tabele ligowe, w ktorych wystepuje pierwsza druzyna klubu.
    Zapasowe zrodlo (gdy klub nie ma kandydata z terminarza). Tabela jest krajowa, gdy co
    najmniej `prog_krajowy` jej klubow pochodzi z jednego, znanego kraju (kluby bez kraju sie do
    niego nie licza), ma MIN_KLUBOW_W_LIDZE..MAKS_KLUBOW_W_LIDZE klubow i nie jest kobieca.
    Pomijane sa wiec rozgrywki miedzynarodowe, fragmenty tabel i zbiorcze tabele.
    Klub moze miec kilku kandydatow: np. w marcu kluby brazylijskie sa w tabeli ligi stanowej,
    a gdy rusza sezon - takze w tabeli Serie A.
    Zwraca {club_uid: [KandydatLigi, ...]} od najwiekszej tabeli.
    """
    nacja = {k.uid: getattr(k, "nation_id", None) for k in kluby}
    baza = {r.id: r.database_id for r in rozgrywki}
    drugorzedne = kluby_drugorzedne(kluby) if drugorzedne is None else drugorzedne
    rozmiary = defaultdict(dict)   # club_uid -> competition_id -> (rozmiar, kraj)
    for tabela in tabele:
        if tabela.competition_id is None:
            continue
        wiersze, _, _ = opis_tabeli(tabela, nacja)
        kraj = _czy_krajowe({w.club_uid for w in wiersze}, nacja, drugorzedne, prog_krajowy,
                            MIN_KLUBOW_W_LIDZE, MAKS_KLUBOW_W_LIDZE)
        if kraj is None:
            continue
        for w in wiersze:
            obecny = rozmiary[w.club_uid].get(tabela.competition_id, (0, kraj))
            rozmiary[w.club_uid][tabela.competition_id] = (max(obecny[0], len(wiersze)), kraj)
    return {
        uid: sorted((KandydatLigi(r, comp, klucz_rozgrywek(baza, comp, kraj), kraj)
                     for comp, (r, kraj) in per_comp.items()),
                    key=lambda k: (-k.rozmiar, k.competition_id))
        for uid, per_comp in rozmiary.items()
    }


def ligi_klubow(tabele, rozgrywki, kluby, nazwy=None, prog_krajowy=0.8, kandydaci=None):
    """
    Liga krajowa kazdego klubu. Sposrod kandydatow (`kandydaci_lig`) wygrywaja kolejno:
    tabele z krajem klubu (Club.nation_id), rozgrywki, ktorych nazwe znamy z mapy (liga stanowa
    przegrywa wtedy z Serie A), najwieksza tabela (grupa pucharu krajowego przegrywa z liga).
    Zwraca {club_uid: Liga}.
    """
    nazwy = nazwy or {}
    nacja = {k.uid: getattr(k, "nation_id", None) for k in kluby}
    if kandydaci is None:
        kandydaci = kandydaci_lig(tabele, rozgrywki, kluby, prog_krajowy)
    wynik = {}
    for uid, lista in kandydaci.items():
        swoje = [k for k in lista if k.kraj is not None and k.kraj == nacja.get(uid)]
        lista = swoje or lista
        nazwane = [k for k in lista if k.database_id in nazwy]
        wybrany = (nazwane or lista)[0]
        db_id = wybrany.database_id
        wynik[uid] = Liga(wybrany.competition_id, db_id, nazwy.get(db_id) if db_id is not None else None)
    return wynik


def surowa_nazwa_ligi(wyswietlana):
    """'Premier League (ANG 1)' -> 'Premier League' (klucz MNOZNIKI_LIG); nieznana - bez zmian."""
    for surowa, nazwa in MAPOWANIE_NAZW_LIG.items():
        if nazwa == wyswietlana:
            return surowa
    return wyswietlana


def mapa_nazw_z_csv(kandydaci, kluby, ramki_csv, min_glosow=2, min_udzial=0.6, min_pokrycie=0.5):
    """
    Uczy sie nazw lig ze starych eksportow CSV: klub z CSV -> klub w zapisie (po nazwie) ->
    rozgrywki, w ktorych klub teraz gra; nazwa ligi z CSV oddaje "glos" na kazde z nich.

    Przypisanie jest jeden do jednego (kazda nazwa -> jedno id, kazde id -> jedna nazwa),
    zachlannie od najwiekszej liczby glosow. Dzieki temu kilka klubow, ktore od czasu eksportu
    awansowaly lub spadly (albo graja tez w lidze stanowej), nie nada swojej starej nazwy
    innym rozgrywkom - te przegrywaja z rozgrywkami, w ktorych gra wiekszosc ligi.
    Warunki dla pary (id, nazwa): co najmniej `min_glosow` glosow, `min_udzial` glosow oddanych
    na to id oraz `min_pokrycie` klubow z CSV o tej nazwie ligi. Ostatni warunek odrzuca np. lige
    stanowa, w ktorej gra tylko czesc klubow Serie A (gdy sama Serie A jeszcze nie ruszyla).
    Zwraca {database_id: nazwa}.
    """
    po_nazwie = defaultdict(set)
    for klub in kluby:
        for nazwa in {klub.name, klub.short_name}:
            if nazwa:
                po_nazwie[nazwa.strip().lower()].add(klub.uid)

    pary = set()   # (club_uid, nazwa ligi) - klub glosuje raz, nawet gdy jest w kilku plikach CSV
    for ramka in ramki_csv:
        if 'Klub' not in ramka.columns or 'Liga' not in ramka.columns:
            continue
        for klub, liga in ramka[['Klub', 'Liga']].dropna().drop_duplicates().itertuples(index=False):
            uidy = po_nazwie.get(str(klub).strip().lower(), set())
            if len(uidy) == 1:   # brak lub niejednoznaczna nazwa klubu - pomijamy
                pary.add((next(iter(uidy)), surowa_nazwa_ligi(str(liga))))

    glosy = defaultdict(Counter)
    kluby_z_nazwa = Counter()   # ile klubow z CSV o danej nazwie ligi ma jakichkolwiek kandydatow
    for uid, nazwa in pary:
        lista = [k for k in kandydaci.get(uid, ()) if k.database_id is not None]
        if lista:
            kluby_z_nazwa[nazwa] += 1
        for kandydat in lista:
            glosy[kandydat.database_id][nazwa] += 1

    propozycje = sorted(
        ((ile, ile / sum(licznik.values()), db_id, nazwa)
         for db_id, licznik in glosy.items() for nazwa, ile in licznik.items()),
        key=lambda p: (-p[0], -p[1], p[2], p[3]))
    mapa, zajete_nazwy = {}, set()
    for ile, udzial, db_id, nazwa in propozycje:
        if (ile < min_glosow or udzial < min_udzial or ile / kluby_z_nazwa[nazwa] < min_pokrycie
                or db_id in mapa or nazwa in zajete_nazwy):
            continue
        mapa[db_id] = nazwa
        zajete_nazwy.add(nazwa)
    return mapa


def wczytaj_nazwy_rozgrywek(sciezka=PLIK_NAZW_UZYTKOWNIKA, domyslny=PLIK_NAZW_ROZGRYWEK):
    """
    Mapa {klucz rozgrywek: nazwa}: domyslna z repozytorium (dane/) nadpisana edycjami uzytkownika
    (~/.fm_moneyball). Pliki CSV `id,nazwa`; klucze ujemne (-kraj) sa dozwolone.
    """
    return {**wczytaj_mape(domyslny), **wczytaj_mape(sciezka)}


def zapisz_nazwy_rozgrywek(mapa, sciezka=PLIK_NAZW_UZYTKOWNIKA):
    """
    Dopisuje nazwy do pliku uzytkownika. Nowe wpisy wygrywaja: stary wpis z tym samym id
    albo z ta sama nazwa pod innym id (np. blednie nauczony wczesniej) jest usuwany.
    Zwraca zawartosc pliku uzytkownika po zapisie.
    """
    nowe_nazwy = set(mapa.values())
    stare = {db_id: nazwa for db_id, nazwa in wczytaj_mape(sciezka).items()
             if db_id not in mapa and nazwa not in nowe_nazwy}
    return zapisz_mape({**stare, **mapa}, sciezka, ("database_id", "nazwa"))


# =============================================================================
# ODCZYT PLIKU (fmsave)
# =============================================================================
def czytaj_czesciowo(zrodlo):
    """
    Rekordy z czytnika fmsave do pierwszego bledu -> (lista, opis bledu albo None). Czesc danych jest lepsza
    niz nic: np. zapis z nowszej wersji gry, w ktorym jeden rekord ma nieznany uklad.
    """
    wynik = []
    try:
        for rekord in zrodlo():
            wynik.append(rekord)
    except Exception as e:
        log.warning("Odczyt przerwany po %d rekordach: %s", len(wynik), e)
        return wynik, f"{type(e).__name__}: {e}"
    return wynik, None


def _otworz(sciezka):
    import warnings

    import fmsave
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", fmsave.FmsaveWarning)
        return fmsave.open(sciezka)


def polacz_kandydatow(z_terminarza, z_tabel):
    """Terminarz ma pierwszenstwo; tabele tylko dla klubow, ktorych terminarz nie przypisal."""
    wynik = dict(z_tabel)
    wynik.update({uid: lista for uid, lista in z_terminarza.items() if lista})
    return wynik


def kandydaci_lig_lacznie(zapis, kluby, data_gry, ostrzezenia=None, statystyki=None, terminarz=None):
    """Kandydaci lig z terminarza i (zapasowo) z tabel ligowych; bledy odczytu nie blokuja reszty."""
    ostrzezenia = [] if ostrzezenia is None else ostrzezenia
    drugorzedne = kluby_drugorzedne(kluby)
    rozgrywki = list(zapis.competitions())
    z_terminarza, z_tabel = {}, {}
    try:
        z_terminarza = kandydaci_lig_z_terminarza(terminarz if terminarz is not None else zapis.fixtures(), rozgrywki, kluby, data_gry,
                                                  drugorzedne=drugorzedne, statystyki=statystyki)
    except Exception as e:
        ostrzezenia.append(f"Nie udało się odczytać terminarza ({e}); liga z tabel ligowych.")
    try:
        z_tabel = kandydaci_lig(zapis.league_tables(), rozgrywki, kluby, drugorzedne=drugorzedne)
    except Exception as e:
        ostrzezenia.append(f"Nie udało się odczytać tabel ligowych ({e}).")
    return polacz_kandydatow(z_terminarza, z_tabel)


def policz_kontuzje(rekordy, data_gry, dni=730):
    """Liczba kontuzji kazdego zawodnika w ostatnich `dni` (z historii kontuzji w zapisie)."""
    od = data_gry - timedelta(days=dni) if data_gry else None
    licznik = Counter()
    for r in rekordy:
        if str(getattr(r, "kind", "")) != "history" or r.player_uid is None:
            continue
        if od is not None and (r.date is None or r.date < od):
            continue
        licznik[r.player_uid] += 1
    return licznik


def podsumuj_ligi(liga_klubu, kluby, limit=5, narodowosci=None):
    """
    [{klucz, domyslna, nazwa, liczba, kluby, kraj}] - do edycji nazw i mnoznikow w aplikacji.
    `kraj` to id kraju ligi, z ktorego aplikacja nazywa narodowosci zawodnikow: najczestsza
    narodowosc zawodnikow ligi (`narodowosci` = narodowosci_lig, ta sama numeracja co
    Player.nation_id), a bez nich dominujacy nation_id klubow.
    """
    nazwa_klubu = {k.uid: k.name for k in kluby}
    kraj_klubu = {k.uid: getattr(k, "nation_id", None) for k in kluby}
    reputacja_klubu = {k.uid: getattr(k, "reputation", None) for k in kluby}
    grupy = {}
    for uid, liga in liga_klubu.items():
        g = grupy.setdefault(liga.competition_id, {"klucz": liga.database_id,
                                                   "domyslna": Liga(liga.competition_id, liga.database_id, None).etykieta,
                                                   "nazwa": liga.nazwa, "kluby": [], "kraje": Counter(),
                                                   "competition_id": liga.competition_id, "reputacje": []})
        g["kluby"].append(nazwa_klubu.get(uid) or "?")
        if reputacja_klubu.get(uid):
            g["reputacje"].append(reputacja_klubu[uid])
        if kraj_klubu.get(uid) is not None:
            g["kraje"][kraj_klubu[uid]] += 1
    wynik = []
    for g in grupy.values():
        kraje = g.pop("kraje")
        competition_id = g.pop("competition_id")
        reputacje = sorted(g.pop("reputacje"))
        # sila ligi do korekty SCORE: mediana reputacji jej klubow (odporna na pojedyncze wielkie kluby)
        g["reputacja"] = float(reputacje[len(reputacje) // 2]) if reputacje else None
        if narodowosci is not None:
            kraj = kraj_z_licznika(narodowosci.get(competition_id))
        else:
            kraj = kraje.most_common(1)[0][0] if kraje else None
        wynik.append({**g, "liczba": len(g["kluby"]), "kluby": sorted(g["kluby"])[:limit], "kraj": kraj})
    return sorted(wynik, key=lambda g: -g["liczba"])


ETAPY_WCZYTYWANIA = ("Otwieranie zapisu", "Kluby i terminarz", "Zawodnicy", "Statystyki sezonu",
                     "Kontuzje", "Budowanie tabel")


OBSLUGIWANA_GRA = 27      # program czyta tylko zapisy FM27


class ZapisNieobslugiwany(Exception):
    """Zapis, ktorego program nie czyta (inna gra niz FM27) - komunikat dla uzytkownika po polsku."""


def komunikat_bledu(e):
    """Wyjatek odczytu zapisu -> zrozumialy komunikat po polsku (szczegoly zostaja w dzienniku)."""
    nazwa = type(e).__name__
    if isinstance(e, ZapisNieobslugiwany):
        return str(e)
    if nazwa == "NotAFmSaveError":
        return "Wybrany plik nie jest zapisem Football Managera. Wybierz plik .fm z folderu zapisów gry."
    if nazwa == "UnsupportedGameError":
        return ("Tego zapisu nie da się jeszcze odczytać - pochodzi z wersji gry, której biblioteka fmsave nie zna. "
                "Zaktualizuj program, gdy pojawi się nowa wersja.")
    if nazwa in ("ReaderCheckError", "CorruptSaveError"):
        return ("Zapis ma układ danych, którego program nie potrafi odczytać (np. nowa łatka gry albo uszkodzony plik). "
                "Spróbuj wczytać inny zapis lub zaktualizuj program.")
    if isinstance(e, PermissionError):
        return "Plik zapisu jest zablokowany - gra prawdopodobnie właśnie zapisuje. Spróbuj ponownie za chwilę."
    if isinstance(e, FileNotFoundError):
        return "Nie znaleziono pliku zapisu - mógł zostać przeniesiony albo usunięty."
    if isinstance(e, MemoryError):
        return "Za mało pamięci do odczytu zapisu. Zamknij inne programy i spróbuj ponownie."
    return f"Nie udało się wczytać zapisu ({nazwa}). Szczegóły są w dzienniku programu."


def menedzer_z_zapisu(zapis, zarzadzane):
    """
    Imie i nazwisko menedzera prowadzacego kariere: nazwa z podsumowania zapisu (managed_clubs), a gdy jej brak -
    rekord personelu po manager_staff_uid. Personel tylko zapasowo: jego odczyt trwa kilkanascie sekund.
    """
    for m in zarzadzane:
        if getattr(m, "manager_name", None):
            return m.manager_name
    for m in zarzadzane:
        uid = getattr(m, "manager_staff_uid", None)
        if uid is None:
            continue
        try:
            osoba = zapis.staff().get_by_uid(uid)
        except Exception:   # personel to dodatek - bez niego naglowek pokaze nazwe zapisu
            return None
        if osoba is not None:
            pelne = " ".join(x for x in (osoba.first_name, osoba.last_name) if x)
            return osoba.common_name or pelne or osoba.name or None
    return None


def wczytaj_zapis(sciezka, opcje=OpcjeZapisu(), nazwy=None, postep=None):
    """
    Plik .fm -> WynikZapisu (ramki dla wszystkich pozycji + metadane).
    `postep(nr, nazwa)` jest wywolywane przed kazdym etapem (ETAPY_WCZYTYWANIA); czasy etapow
    trafiaja do liczniki["czasy_s"].
    """
    import time
    import warnings

    import fmsave
    nazwy = wczytaj_nazwy_rozgrywek() if nazwy is None else nazwy
    ostrzezenia = []
    czasy = {}
    zegar = {"etap": None, "start": time.perf_counter()}

    def etap(nr):
        teraz = time.perf_counter()
        if zegar["etap"] is not None:
            czasy[zegar["etap"]] = round(teraz - zegar["start"], 1)
        zegar.update(etap=ETAPY_WCZYTYWANIA[nr] if nr is not None else None, start=teraz)
        if postep and nr is not None:
            postep(nr, ETAPY_WCZYTYWANIA[nr])

    with warnings.catch_warnings(record=True) as zlapane:
        warnings.simplefilter("always", fmsave.FmsaveWarning)
        etap(0)
        with fmsave.open(sciezka) as zapis:
            info = zapis.info
            gra = str(info.build).split(".")[0]
            if gra != str(OBSLUGIWANA_GRA):
                raise ZapisNieobslugiwany(f"To zapis FM{gra} - program obsługuje tylko zapisy Football Managera 27.")
            etap(1)
            kluby = list(zapis.clubs())
            try:     # terminarz czytany raz: ligi klubow, nazwy druzyn rezerw i mecze
                terminarz = list(zapis.fixtures())
            except Exception:
                terminarz = None
            kandydaci = kandydaci_lig_lacznie(zapis, kluby, info.game_date, ostrzezenia, terminarz=terminarz)
            liga_klubu = ligi_klubow([], [], kluby, nazwy, kandydaci=kandydaci)
            zarzadzane = list(zapis.managed_clubs())
            menedzer = menedzer_z_zapisu(zapis, zarzadzane)
            try:
                numery_krajow = {n.nation_id: n.database_id for n in zapis.nations()}
            except Exception as e:   # nazwy krajow to dodatek - zostaja heurystyki
                ostrzezenia.append(f"Nie udało się odczytać numerów krajów ({type(e).__name__}).")
                numery_krajow = {}
            etap(2)
            zawodnicy = list(zapis.players())
            etap(3)
            rodzaj = fmsave.SeasonStatsKind(opcje.rodzaj_statystyk)
            wiersze_sezonu = list(zapis.player_season_stats().where(kind=rodzaj))
            liczniki = sumuj_statystyki(wiersze_sezonu, opcje.rodzaj_statystyk)
            druzyny = sumuj_druzyny(wiersze_sezonu, opcje.rodzaj_statystyk)
            del wiersze_sezonu
            # sezon statystyk: kazdy zawodnik dostaje rok sezonu (kolumna "Sezon statystyk"); archiwum gry czytane
            # przy wybranym roku albo w trybie automatycznym, gdy ktoras liga dopiero zaczela sezon
            sezon_archiwalny = {}
            wybor = str(opcje.sezon_statystyk or "auto")
            rok_wyboru = int(wybor) if wybor.isdigit() else \
                {"ostatni": 1, "przedostatni": 2}.get(wybor) and rok_sezonu(info.game_date) - {"ostatni": 1, "przedostatni": 2}[wybor]
            if rok_wyboru or (wybor != "biezacy" and poczatek_sezonu(liczniki, zawodnicy, liga_klubu)):
                try:
                    liczniki, sezon_archiwalny = wybierz_sezony(
                        liczniki, zapis.player_season_history(), zawodnicy, liga_klubu, opcje.rodzaj_statystyk,
                        rok=rok_wyboru or None, data_gry=info.game_date)
                    if rok_wyboru:
                        ostrzezenia.append(f"Statystyki z sezonu {etykieta_sezonu(rok_wyboru)} (wybór „Sezon statystyk” "
                                           "w panelu bocznym): bieżący sezon ligi albo archiwum gry.")
                except Exception as e:   # archiwum to dodatek
                    ostrzezenia.append(f"Nie udało się odczytać archiwum sezonów ({type(e).__name__}).")
            sezony_statystyk = dict(Counter(etykieta_sezonu(r) for r in sezon_archiwalny.values()).most_common())
            moje_uidy = {m.club_uid for m in zarzadzane}
            try:
                miesiace = list(zapis.finances())
                budzety = {uid: budzet_klubu(miesiace, uid, opcje.kurs_waluty) for uid in moje_uidy}
                finanse = {str(uid): miesiace_klubu(miesiace, uid, opcje.kurs_waluty) for uid in moje_uidy}
            except Exception as e:
                ostrzezenia.append(f"Nie udało się odczytać finansów klubu ({e}).")
                budzety, finanse = {}, {}
            try:
                etykiety = etykiety_druzyn(terminarz if terminarz is not None else zapis.fixtures(),
                                           list(zapis.competitions()),
                                           {m.club_uid for m in zarzadzane}, nazwy)
            except Exception as e:   # nazwy druzyn rezerw to dodatek
                ostrzezenia.append(f"Nie udało się ustalić nazw drużyn rezerw ({e}).")
                etykiety = {}
            try:
                wszystkie_tabele = list(zapis.league_tables())
                tabele = {m.club_uid: tabela_ligi(wszystkie_tabele, liga_klubu[m.club_uid].competition_id, m.club_uid)
                          for m in zarzadzane if m.club_uid in liga_klubu}
            except Exception as e:   # tabela to dodatek (profil druzyny) - jej brak nie blokuje reszty
                ostrzezenia.append(f"Nie udało się odczytać tabel lig ({e}).")
                tabele, wszystkie_tabele = {}, []
            try:
                kontrola_odczytu = kontrola(wszystkie_tabele, druzyny, liga_klubu, liczniki)
            except Exception as e:   # kontrola to dodatek
                kontrola_odczytu = {"blad": f"{type(e).__name__}: {e}"}
            try:
                # oceny pozycji wszystkich zawodnikow (w XI moga byc wypozyczeni z innego klubu)
                oceny_xi = {z.uid: oceny_pozycji(z.positions) for z in zawodnicy
                            if getattr(z, "positions", None) is not None}
                taktyki = {uid: taktyki_klubu(zapis, uid, oceny_xi) for uid in moje_uidy}
            except Exception as e:   # taktyka to dodatek (tablica taktyczna)
                ostrzezenia.append(f"Nie udało się odczytać taktyki z gry ({type(e).__name__}).")
                taktyki = {}
            try:
                ligi_rozgrywek = {liga.competition_id: liga.etykieta for liga in liga_klubu.values()}
                # statystyki druzyn (xG, strzaly) osobno: ich blad nie ukrywa meczow (wyniki sa w terminarzu)
                statystyki_druzyn, blad = czytaj_czesciowo(zapis.team_match_stats)
                if blad:
                    ostrzezenia.append("Nie udało się odczytać wszystkich statystyk meczów (xG, strzały, posiadanie)"
                                       f" - mecze bez nich mają puste pola ({blad}).")
                mecze = zbierz_mecze(terminarz if terminarz is not None else list(zapis.fixtures()),
                                     statystyki_druzyn, moje_uidy, info.game_date,
                                     {k.uid: k.nation_id for k in kluby}, ligi_rozgrywek)
            except Exception as e:   # analiza meczow to dodatek
                log.exception("Odczyt meczów nie powiódł się")
                ostrzezenia.append(f"Nie udało się odczytać meczów ({type(e).__name__}: {e}).")
                mecze = {}
            del terminarz
            etap(4)
            try:
                kontuzje = policz_kontuzje(zapis.injuries(), info.game_date)
            except Exception as e:   # historia kontuzji jest dodatkiem - jej brak nie blokuje reszty
                ostrzezenia.append(f"Nie udało się odczytać historii kontuzji ({e}).")
                kontuzje = {}
    # jedno ostrzezenie o wiarygodnosci odczytu FM27 (fmsave nie potwierdzil jeszcze znaczenia czesci pol)
    zweryfikowana = not any(issubclass(w.category, fmsave.UnknownBuildWarning) for w in zlapane)
    ostrzezenia.append(
        f"Odczyt zapisu FM27 jest wstępny: wersja gry {info.build} "
        f"{'jest' if zweryfikowana else 'nie jest jeszcze'} sprawdzona przez bibliotekę fmsave, a znaczenie części "
        "pól nie jest potwierdzone. Pojedyncze statystyki mogą być błędne - przy ważnej decyzji sprawdź je w grze.")

    etap(5)
    moje = [{"uid": m.club_uid, "nazwa": m.club_name} for m in zarzadzane]
    dane = zbuduj_ramki(zawodnicy, liczniki, liga_klubu, opcje, [m["uid"] for m in moje], kontuzje, sezon_archiwalny)
    dane = dopisz_druzyny(dane, etykiety)
    etap(None)
    return WynikZapisu(
        dane=dane,
        data_gry=info.game_date,
        moj_klub=moje[0]["nazwa"] if moje else None,
        moj_klub_uid=moje[0]["uid"] if moje else None,
        nazwa_zapisu=info.save_name,
        build=info.build,
        ostrzezenia=ostrzezenia,
        liczniki={"zawodnicy_w_zapisie": len(zawodnicy), "z_statystykami": len(liczniki),
                  "kluby_z_liga": len(liga_klubu), "w_aplikacji": sum(len(d) for d in dane.values()),
                  "czasy_s": czasy},
        moje_kluby=moje,
        menedzer=next((str(m.manager_name or m.manager_staff_uid) for m in zarzadzane
                       if getattr(m, "manager_name", None) or getattr(m, "manager_staff_uid", None)), None),
        menedzer_nazwa=menedzer,
        ligi=podsumuj_ligi(liga_klubu, kluby, narodowosci=narodowosci_lig(zawodnicy, liga_klubu)),
        kraje_auto=kraje_z_kotwic(kluby, zawodnicy),
        kraje_baza=nazwy_z_bazy(numery_krajow),
        druzyny=druzyny,
        tabele={uid: t for uid, t in tabele.items() if t is not None},
        budzety={uid: b for uid, b in budzety.items() if b is not None},
        taktyki={uid: t for uid, t in taktyki.items() if t},
        kontrola=kontrola_odczytu,
        mecze=mecze,
        finanse=finanse,
        sezony_statystyk=sezony_statystyk,
    )


def zbuduj_mape_nazw_lig(sciezka, ramki_csv):
    """Plik .fm + ramki ze starych eksportow CSV -> {database_id: nazwa ligi}."""
    with _otworz(sciezka) as zapis:
        kluby = list(zapis.clubs())
        kandydaci = kandydaci_lig_lacznie(zapis, kluby, zapis.info.game_date)
    return mapa_nazw_z_csv(kandydaci, kluby, ramki_csv)
