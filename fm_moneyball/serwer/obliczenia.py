"""
Liczenie wyniku dla API: pula pozycji, SCORE + wycena + kolumny Moneyball, filtry.
Policzone pule sa trzymane w pamieci, wiec zmiana samych filtrow, sortowania czy karta zawodnika
nie przeliczaja modelu.
"""
import json
import threading
from collections import OrderedDict
from dataclasses import replace
from datetime import date

import pandas as pd
from fastapi import HTTPException

from fm_moneyball import analiza, fm_gra, historia, model
from fm_moneyball.serwer.modele import RankingModel
from fm_moneyball.stale import POZYCJE
from fm_moneyball.wycena import wycen

ILE_POLICZONYCH = 24        # tyle policzonych pul (pozycja x ustawienia) trzymamy w pamieci


def wynik_na_wspolnych_cechach(df, wagi, wtedy, ignoruj_mnoznik, k_baza, odniesienie=None):
    """
    SCORE i percentyl biezacej puli liczone tylko na cechach, ktore ma tez migawka `wtedy` (starsza migawka
    nie ma statystyk dodanych w nowszej wersji programu) - wtedy Δ SCORE pokazuje rozwoj zawodnika, a nie
    zmiane modelu. None, gdy migawka ma wszystkie cechy (porownanie wprost).
    """
    if wtedy is None or wtedy.empty:
        return None
    wspolne = {k: v for k, v in wagi.items() if k in wtedy.columns}
    if len(wspolne) == len(wagi) or not wspolne:
        return None
    wynik, _ = analiza.policz_wynik(df, wspolne, ignoruj_mnoznik, k_baza, odniesienie)
    return wynik[['SCORE', 'Percentyl']]


class Obliczenia:
    def __init__(self, stan):
        self.stan = stan
        # klucz zawiera wersje danych, wiec po przeladowaniu zrodla stare wpisy nie sa uzywane
        self._policzone = OrderedDict()
        self._odpowiedzi = OrderedDict()     # gotowe odpowiedzi tras po (wersja danych, trasa, parametry)
        self._blokada = threading.Lock()

    MAKS_ODPOWIEDZI = 64

    def zapamietane(self, trasa, parametry, policz):
        """
        Odpowiedz trasy z pamieci, gdy dane (wersja) i parametry sie nie zmienily - powrot na karte nie liczy
        niczego od nowa. parametry: tekst (np. model zapytania w JSON).
        """
        klucz = (self.stan.wersja, trasa, parametry)
        with self._blokada:
            if klucz in self._odpowiedzi:
                self._odpowiedzi.move_to_end(klucz)
                return self._odpowiedzi[klucz]
        wynik = policz()
        with self._blokada:
            self._odpowiedzi[klucz] = wynik
            while len(self._odpowiedzi) > self.MAKS_ODPOWIEDZI:
                self._odpowiedzi.popitem(last=False)
        return wynik

    def rozgrzej(self, wersja):
        """
        Po wczytaniu danych (watek w tle): SCORE wszystkich pozycji z domyslnymi ustawieniami, zeby pierwsze wejscie
        w Ranking, Moja kadre czy Taktyke nie liczylo 14 pul od zera. Przerywa, gdy w miedzyczasie wczytano nowe dane.
        """
        domyslne = RankingModel(pozycja=POZYCJE[0])
        for pozycja in POZYCJE:
            if self.stan.wersja != wersja:
                return
            df = self.stan.pula(pozycja)
            if df is None or df.empty:
                continue
            try:
                self.policz(pozycja, None, domyslne.ignoruj_mnoznik, domyslne.k_baza)
            except Exception:   # rozgrzewanie to tylko przyspieszenie - blad pokaze sie przy zwyklym zapytaniu
                continue

    def pula(self, pozycja):
        if pozycja not in POZYCJE:
            raise HTTPException(404, f"Nieznana pozycja: {pozycja}")
        df = self.stan.pula(pozycja)
        if df is None or df.empty:
            raise HTTPException(409, "Brak danych dla tej pozycji - wybierz lub poczekaj na wczytanie źródła.")
        return df

    def data_gry(self):
        tekst = self.stan.migawka()["meta"].get("data_gry")
        return date.fromisoformat(tekst) if tekst else None

    def kraj_mojego_klubu(self):
        """Kraj mojego klubu z wszystkich zawodnikow - pula pozycji moze nie miec moich."""
        wersja = self.stan.wersja
        if getattr(self, "_kraj_fm", (None,))[0] != wersja:
            moj_klub = self.stan.migawka()["meta"].get("moj_klub_uid")
            self._kraj_fm = (wersja, fm_gra.kraj_mojego_klubu(self.stan.wszyscy_zawodnicy(), moj_klub))
        return self._kraj_fm[1]

    def policz(self, pozycja, wagi, ignoruj_mnoznik, k_baza, kandydaci=False, kandydaci_z=()):
        """-> (policzona pula, pominiete cechy, opis modelu wyceny)"""
        df = self.pula(pozycja)
        wagi = wagi if wagi is not None else analiza.wagi_domyslne(pozycja, df)
        wagi = {k: v for k, v in wagi.items() if k in df.columns}
        kandydaci_z = tuple(sorted(kandydaci_z)) if kandydaci else ()
        klucz = (self.stan.wersja, pozycja, json.dumps(wagi, sort_keys=True), ignoruj_mnoznik, k_baza, kandydaci,
                 kandydaci_z)
        with self._blokada:
            if klucz in self._policzone:
                self._policzone.move_to_end(klucz)
                return self._policzone[klucz]
        odniesienie = None
        if kandydaci:
            df, odniesienie = analiza.dolacz_kandydatow(df, self.stan.wszyscy_zawodnicy(), pozycja, kandydaci_z)
        policzona, pominiete = analiza.policz_wynik(df, wagi, ignoruj_mnoznik, k_baza, odniesienie)
        policzona, model_wyceny = wycen(policzona, odniesienie, self.data_gry())
        porownanie = historia.migawka_porownania(historia.migawki(self.stan.katalog_kariery()), self.data_gry())
        if porownanie is not None:
            wtedy = self.pula_migawki(porownanie[0], pozycja, wagi, ignoruj_mnoznik, k_baza)
            porownywalna = wynik_na_wspolnych_cechach(df, wagi, wtedy, ignoruj_mnoznik, k_baza, odniesienie)
            policzona = historia.dolicz_rozwoj(policzona, wtedy, teraz_porownywalna=porownywalna)
        korekta = None if ignoruj_mnoznik or 'Mnożnik_Ligi' not in policzona.columns else \
            50.0 * (policzona['Mnożnik_Ligi'] - 1.0)
        policzona = historia.prognoza(policzona, korekta)
        # funkcje FM: klauzula, home-grown, status w kadrze i ocena w najlepszej roli (z wagami silnika)
        moj_klub = self.stan.migawka()["meta"].get("moj_klub_uid")
        policzona = fm_gra.dolicz_fm(policzona, moj_klub, self.data_gry(), self.kraj_mojego_klubu())
        policzona = fm_gra.dolicz_role(policzona, pozycja)
        wynik = (analiza.wzbogac(policzona, self.data_gry()), pominiete, model_wyceny)
        with self._blokada:
            self._policzone[klucz] = wynik
            while len(self._policzone) > ILE_POLICZONYCH:
                self._policzone.popitem(last=False)
        return wynik

    def rozbicie(self, pozycja, id_, wagi, ignoruj_mnoznik, k_baza):
        """SCORE zawodnika rozbity na wklady cech (ta sama pula i skala co w policz: pozycja, potem kandydaci)."""
        baza = self.pula(pozycja)
        wagi = wagi if wagi is not None else analiza.wagi_domyslne(pozycja, baza)
        wagi = {k: v for k, v in wagi.items() if k in baza.columns}
        for kandydaci in (False, True):
            df, odniesienie = baza, None
            if kandydaci:
                df, odniesienie = analiza.dolacz_kandydatow(baza, self.stan.wszyscy_zawodnicy(), pozycja, ())
            trafienia = df.index[df['ID'] == id_]
            if len(trafienia):
                return model.rozbicie_score(df, wagi, ignoruj_mnoznik, k_baza, odniesienie, trafienia[0])
        raise HTTPException(404, "Nie znaleziono zawodnika.")

    def pula_migawki(self, sciezka, pozycja, wagi, ignoruj_mnoznik, k_baza):
        """
        Zawodnicy migawki historii z SCORE i percentylem pozycji liczonymi tymi samymi wagami (wagi None =
        domyslne pozycji, jak w policz). Skala wyniku to zawodnicy, ktorzy wtedy mieli te pozycje; pozostali
        (np. przed przekwalifikowaniem) sa oceniani na tej skali jak kandydaci z innych pozycji
        ('Na_pozycji_wtedy' = False) - dzieki temu maja SCORE w historii i Δ SCORE.
        """
        if wagi is None:
            wagi = analiza.wagi_domyslne(pozycja, self.pula(pozycja))
        klucz = ("migawka", str(sciezka), sciezka.stat().st_mtime, pozycja, json.dumps(wagi, sort_keys=True),
                 ignoruj_mnoznik, k_baza)
        with self._blokada:
            if klucz in self._policzone:
                self._policzone.move_to_end(klucz)
                return self._policzone[klucz]
        wszyscy = historia.wczytaj(sciezka)
        nominalni = historia.pula_migawki(wszyscy, pozycja)
        wynik = None
        if not nominalni.empty and 'UID' in wszyscy.columns:
            df = wszyscy.drop_duplicates('UID').reset_index(drop=True)
            na_pozycji = df['UID'].isin(set(nominalni['UID']))
            wynik, _ = analiza.policz_wynik(df, {k: v for k, v in wagi.items() if k in df.columns},
                                            ignoruj_mnoznik, k_baza, odniesienie=na_pozycji)
            wynik['Na_pozycji_wtedy'] = na_pozycji
        with self._blokada:
            self._policzone[klucz] = wynik
            while len(self._policzone) > ILE_POLICZONYCH:
                self._policzone.popitem(last=False)
        return wynik

    def historia_zawodnika(self, pozycja, uid, pilkarz, wagi, ignoruj_mnoznik, k_baza):
        """
        Zawodnik w kolejnych migawkach: data, sezon, SCORE i percentyl w pozycji (gdy ja wtedy mial),
        minuty (z oznaczeniem malej proby ponizej MIN_MINUT), wartosc i statystyki /90 pozycji.
        Plus daty migawek bez zawodnika i zmiana SCORE wzgledem ostatniej migawki z wczesniejszego sezonu.
        """
        df = self.pula(pozycja)
        wagi = wagi if wagi is not None else analiza.wagi_domyslne(pozycja, df)
        wagi = {k: v for k, v in wagi.items() if k in df.columns}
        statystyki = analiza.kolumny_statystyk(pozycja, df)
        punkty, brak = [], []
        liczba = lambda x: None if x is None or pd.isna(x) else float(x)  # noqa: E731
        for sciezka, dzien in historia.migawki(self.stan.katalog_kariery()):
            wszyscy = historia.wczytaj(sciezka)
            wiersz = wszyscy[(wszyscy['UID'] == uid) & (wszyscy['Piłkarz'] == pilkarz)]
            if wiersz.empty:
                brak.append(dzien.isoformat())
                continue
            wiersz = wiersz.iloc[0]
            pula = self.pula_migawki(sciezka, pozycja, wagi, ignoruj_mnoznik, k_baza)
            w_puli = pula[pula['UID'] == uid] if pula is not None else None
            jest = w_puli is not None and not w_puli.empty
            minuty = liczba(wiersz.get('Minuty'))
            punkty.append({
                "data": dzien.isoformat(), "sezon": historia.sezon(dzien),
                # wtedy bez tej pozycji: oceniony wg jej kryteriow (jak kandydat z innej pozycji)
                "inna_pozycja": bool(jest and not w_puli['Na_pozycji_wtedy'].iloc[0]),
                "pozycje_wtedy": None if pd.isna(wiersz.get('Pozycja')) else wiersz.get('Pozycja'),
                "SCORE": liczba(w_puli['SCORE'].iloc[0]) if jest else None,
                "Percentyl": liczba(w_puli['Percentyl'].iloc[0]) if jest else None,
                "Minuty": minuty, "mala_proba": minuty is None or minuty < historia.MIN_MINUT,
                "Wartość": liczba(wiersz.get('Wartość_Numeryczna')),
                "statystyki": {k: liczba(wiersz.get(k)) for k in statystyki},
                # atrybuty 1-20 (migawki od wersji 2.3; starsze sa uzupelniane z folderu zapisow)
                "atrybuty": {k[len(fm_gra.PREFIKS_ATRYBUTU):]: liczba(wiersz.get(k)) for k in wiersz.index
                             if str(k).startswith(fm_gra.PREFIKS_ATRYBUTU) and liczba(wiersz.get(k)) is not None},
            })
        # kluczowe atrybuty rol pozycji - domyslnie na wykresie rozwoju atrybutow
        kluczowe = list(dict.fromkeys(a for r in fm_gra.ROLE_FM.get(pozycja, []) for a in r["kluczowe"]))
        return {"punkty": punkty, "statystyki": statystyki, "min_minut": historia.MIN_MINUT, "brak": brak,
                "delta": _zmiana_sezonowa(punkty), "nazwy_atrybutow": fm_gra.ATRYBUTY,
                "atrybuty_kluczowe": kluczowe}

    def wynik_i_filtr(self, z: RankingModel):
        """-> (policzona pula, widoczni po filtrach z Pareto, pominiete, model wyceny,
        {"moj_klub": ukryci z mojego klubu, "wady": ukryci przez wady})"""
        policzona, pominiete, model_wyceny = self.policz(z.pozycja, z.wagi, z.ignoruj_mnoznik, z.k_baza,
                                                         z.filtry.kandydaci, z.filtry.kandydaci_z)
        filtry = analiza.Filtry(**z.filtry.model_dump())
        if filtry.rola_fm or not filtry.silnik_fm:
            policzona = fm_gra.dolicz_role(policzona, z.pozycja, filtry.rola_fm, filtry.silnik_fm)
        moj_klub = self.stan.migawka()["meta"].get("moj_klub_uid")
        widoczni = analiza.filtruj(policzona, filtry, self.data_gry(), moj_klub)
        # ilu zawodnikow ukryly wady (testy silnika) przy pozostalych filtrach - interfejs mowi o tym wprost
        ukryci_wady = 0
        if filtry.silnik_fm and 'Wady' in policzona.columns:
            bez_wad = replace(filtry, silnik_fm=False)
            ukryci_wady = len(analiza.filtruj(policzona, bez_wad, self.data_gry(), moj_klub)) - len(widoczni)
        ukryci_moi = 0
        if filtry.bez_mojego_klubu and moj_klub is not None:
            # ilu zawodnikow mojego klubu spelnia pozostale filtry - interfejs mowi o nich wprost
            filtry.bez_mojego_klubu = False
            ukryci_moi = len(analiza.filtruj(policzona, filtry, self.data_gry(), moj_klub)) - len(widoczni)
        return (policzona, analiza.oznacz_pareto(widoczni), pominiete, model_wyceny,
                {"moj_klub": ukryci_moi, "wady": ukryci_wady})


def kandydat(ramka):
    """Maska kandydatow do przekwalifikowania (zawodnicy z innych pozycji)."""
    if 'Kandydat' not in ramka.columns:
        return pd.Series(False, index=ramka.index)
    return ramka['Kandydat'].fillna(False).astype(bool)


def _zmiana_sezonowa(punkty):
    """
    SCORE ostatniej migawki minus SCORE ostatniej migawki z wczesniejszego sezonu (z SCORE).
    Liczona takze przy malej probie - wtedy z flaga `mala_proba` (kolumna rankingu wymaga progu minut).
    """
    if not punkty or punkty[-1]["SCORE"] is None:
        return None
    teraz = punkty[-1]
    wczesniej = [p for p in punkty if p["sezon"] < teraz["sezon"] and p["SCORE"] is not None]
    if not wczesniej:
        return None
    wtedy = wczesniej[-1]
    return {"wartosc": teraz["SCORE"] - wtedy["SCORE"], "wzgledem": wtedy["data"],
            "minuty_wtedy": wtedy["Minuty"], "minuty_teraz": teraz["Minuty"],
            "mala_proba": teraz["mala_proba"] or wtedy["mala_proba"]}
