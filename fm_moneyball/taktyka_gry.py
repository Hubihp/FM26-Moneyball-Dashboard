"""
Taktyka z zapisu gry (FM27): formacja z pilka i bez pilki, mentalnosc, wybrana XI i rezerwowi.

fmsave czyta `tactics()` (sloty z pozycjami zapisanymi jako bity) i `selections()` (wybor zawodnikow do
slotow). Potwierdzone sa pozycje i mentalnosc; role i instrukcje zapis trzyma jako surowe liczby bez
potwierdzonego znaczenia, wiec ich nie tlumaczymy (lepiej nic niz zgadywanie).
Bity pozycji (fmsave.TacticPosition): 0 BR, 2 D(P), 3 D(L), 4 D(Ś), 7 DP, 8 P(P), 9 P(L), 11 OP(P), 12 OP(L),
13 OP(Ś), 14 N. Bity 1, 5, 6 i 10 fmsave oznacza jako nieznane; z ukladu (miedzy sasiednimi pozycjami)
przyjmujemy: 1 = libero, 5/6 = wahadlowy prawy/lewy, 10 = srodkowy pomocnik. Bity 6 i 10 potwierdza zapis
z asymetryczna taktyka: zawodnik z bitem 6 bez pilki jest lewym obronca, a z bitem 10 zostaje w srodku pomocy.
Pozycje bez pilki sa przypisane do slotow przez indeks bloku - patrz bloki_bez_pilki.
Instrukcji druzynowych (19 bajtow, m.in. linia obrony i pressing) nie da sie nazwac - nie sa pokazywane.
"""

# bit pozycji -> (pozycja aplikacji, linia formacji, y w % boiska, x dla pozycji bocznych)
POZYCJE_BITOW = {
    0: ("Bramkarz", None, 91, 50),
    1: ("Środkowy Obrońca", "obrona", 82, None),
    2: ("Prawy Obrońca", "obrona", 72, 86),
    3: ("Lewy Obrońca", "obrona", 72, 14),
    4: ("Środkowy Obrońca", "obrona", 76, None),
    5: ("Prawy Wahadłowy", "obrona", 62, 90),
    6: ("Lewy Wahadłowy", "obrona", 62, 10),
    7: ("Defensywny Pomocnik", "dp", 61, None),
    8: ("Prawy Pomocnik", "pomoc", 46, 87),
    9: ("Lewy Pomocnik", "pomoc", 46, 13),
    10: ("Środkowy Pomocnik", "pomoc", 50, None),
    11: ("Prawy Skrzydłowy", "atak", 28, 84),
    12: ("Lewy Skrzydłowy", "atak", 28, 16),
    13: ("Ofensywny Pomocnik", "atak", 36, None),
    14: ("Napastnik", "napad", 15, None),
}
LINIE = ("obrona", "dp", "pomoc", "atak", "napad")
MENTALNOSCI = {1: "bardzo defensywna", 2: "defensywna", 3: "ostrożna", 4: "zrównoważona", 5: "pozytywna",
               6: "ofensywna", 7: "bardzo ofensywna"}
SZEROKOSC_SRODKA = {1: [50], 2: [63, 37], 3: [73, 50, 27], 4: [80, 60, 40, 20], 5: [84, 67, 50, 33, 16]}


def _bit(pozycje):
    """Pierwsza pozycja slotu -> numer bitu (surowa wartosc fmsave) albo None."""
    for p in pozycje or ():
        raw = p.get("raw") if isinstance(p, dict) else getattr(p, "raw", None)
        if raw is not None and raw in POZYCJE_BITOW:
            return raw
    return None


def formacja(bity):
    """
    Bity pozycji 11 slotow -> zapis formacji, np. '4-2-3-1' (linie od obrony do napadu, bez bramkarza).
    Skrzydlowi bez ofensywnego pomocnika naleza do linii ataku z napastnikami (jak w grze: 4-3-3, nie 4-3-2-1).
    """
    liczby = {linia: 0 for linia in LINIE}
    bity = [b for b in bity if b is not None]
    for b in bity:
        if POZYCJE_BITOW[b][1]:
            liczby[POZYCJE_BITOW[b][1]] += 1
    if 13 not in bity and liczby["napad"]:
        liczby["napad"] += liczby["atak"]
        liczby["atak"] = 0
    return "-".join(str(liczby[linia]) for linia in LINIE if liczby[linia])


FLAGA_PRAWA, FLAGA_LEWA = 1 << 21, 1 << 20


def strona(maska):
    """Flagi maski slotu: 0 = prawa strona pary srodkowej, 1 = lewa, 0.5 = brak flagi (srodek albo nieznane)."""
    if maska & FLAGA_PRAWA:
        return 0
    if maska & FLAGA_LEWA:
        return 1
    return 0.5


def _rozstaw(wpisy):
    """
    [(numer slotu, bit pozycji, maska)] -> {numer: (pozycja, x, y)} we wspolrzednych tablicy (x od lewej, y od
    bramki rywala). Pozycje srodkowe tego samego rzedu rozstawione od prawej do lewej: wg flag strony w masce
    (na zapisie FM27 srodkowy obronca obok prawego obroncy ma flage 0x200000), a przy ich braku w kolejnosci
    numerow slotow (gra numeruje od prawej).
    """
    wynik, srodek = {}, {}
    for numer, bit, maska in sorted(wpisy, key=lambda w: w[0]):
        if bit is None:
            continue
        pozycja, _, y, x = POZYCJE_BITOW[bit]
        if x is None:
            srodek.setdefault((pozycja, y), []).append((strona(maska or 0), numer))
        wynik[numer] = (pozycja, x, y)
    for (pozycja, y), grupa in srodek.items():
        for (_, numer), x in zip(sorted(grupa), SZEROKOSC_SRODKA.get(len(grupa), [50] * len(grupa))):
            wynik[numer] = (pozycja, x, y)
    return wynik


def sloty_na_boisku(sloty):
    """
    [(numer slotu, bit z pilka, bit bez pilki[, maska z pilka[, maska bez pilki]])] ->
    [{numer, pozycja, x, y, pozycja_bez, x_bez, y_bez}]: dwa rozstawienia tej samej jedenastki - z pilka i bez
    pilki, kazde z wlasnych pozycji i flag strony. Slot bez pozycji bez pilki broni tam, gdzie gra z pilka.
    """
    sloty = [tuple(s) + (0,) * (5 - len(s)) for s in sloty]
    z_pilka = _rozstaw((numer, bit, maska) for numer, bit, _, maska, _ in sloty)
    bez_pilki = _rozstaw((numer, bit_bez if bit_bez is not None else bit, maska_bez if bit_bez is not None else maska)
                         for numer, bit, bit_bez, maska, maska_bez in sloty)
    wynik = []
    for numer in sorted(z_pilka):
        pozycja, x, y = z_pilka[numer]
        pozycja_bez, x_bez, y_bez = bez_pilki.get(numer, (pozycja, x, y))
        wynik.append({"numer": numer, "pozycja": pozycja, "x": x, "y": y,
                      "pozycja_bez": pozycja_bez, "x_bez": x_bez, "y_bez": y_bez})
    return wynik


def bloki_bez_pilki(sloty_taktyki):
    """
    Blok "bez pilki" kazdego slotu taktyki. Zapis trzyma pozycje bez pilki jako 11 blokow w osobnej kolejnosci,
    a slot `i` ma indeks swojego bloku (fmsave: unknown["out_of_possession_position_index"]) - zawodnik ze slotu
    `i` broni na pozycji bloku `indeks[i]`. Potwierdzone na zapisie FM27 z asymetryczna taktyka (permutacja
    z cyklem dluzszym niz 2): tylko ten kierunek daje 11 sensownych pozycji (lewy wahadlowy -> lewy obronca,
    prawy stoper -> prawy obronca); branie bloku o numerze slotu przypisywalo np. napastnika na skrzydlo.
    Gdy indeksy nie sa permutacja 0..n-1 (albo ich nie ma) - blok o numerze slotu.
    """
    sloty_taktyki = list(sloty_taktyki)
    indeksy = [(getattr(s, "unknown", None) or {}).get("out_of_possession_position_index") for s in sloty_taktyki]
    if sorted(i for i in indeksy if isinstance(i, int)) != list(range(len(sloty_taktyki))):
        return sloty_taktyki
    return [sloty_taktyki[i] for i in indeksy]


# bit pozycji -> kod pozycji w ocenach zawodnika z zapisu (Positions: gk, dc, ...)
KOD_BITU = {0: "gk", 1: "sw", 2: "dr", 3: "dl", 4: "dc", 5: "wbr", 6: "wbl", 7: "dm", 8: "mr", 9: "ml", 10: "mc",
            11: "amr", 12: "aml", 13: "amc", 14: "stc"}


def dopasowanie(sloty, wybor, oceny):
    """Suma ocen (1-20) wybranych zawodnikow na pozycjach slotow taktyki - im wyzsza, tym lepiej XI pasuje."""
    suma = 0
    for numer, bit, *_ in sloty:
        uid = (wybor.get(numer) or {}).get("uid")
        if uid is not None and bit is not None:
            suma += (oceny.get(int(uid)) or {}).get(KOD_BITU[bit], 0)
    return suma


def taktyki_klubu(zapis, club_uid, oceny=None):
    """
    Taktyki pierwszej druzyny prowadzonego klubu: [{nazwa, mentalnosc, formacja, formacja_bez, sloty, rezerwowi,
    aktywna}]. Zapis trzyma jeden wybor XI (dla taktyki wybranej w grze), ale nie mowi, ktora to taktyka - przy
    kilku taktykach aktywna jest ta, na ktorej pozycjach wybrani zawodnicy maja najwyzsze oceny pozycji
    (oceny: {player_uid: {kod pozycji: ocena 1-20}}); remis albo brak ocen - najnizszy indeks. Tylko aktywna ma
    zawodnikow w slotach (uid tekstem i nazwisko) i jest pierwsza na liscie. Rezerwowi to zapisana lista gry
    (moze byc dluzsza niz lawka w meczu).

    Gra trzyma osobna kopie taktyki dla kazdej druzyny klubu. Gdy kopii pierwszej druzyny nie da sie odczytac
    (gra 27.2), brana jest kopia z pierwszej kolejnej druzyny, ktora ja ma - z oznaczeniem z_kopii.
    """
    wybor, rezerwowi = {}, []
    for s in zapis.selections():
        if s.club_uid != club_uid or (s.team_slot or 0) != 0 or s.player_uid is None:
            continue
        zawodnik = {"uid": str(s.player_uid), "nazwa": s.player_name}
        if s.substitute:
            rezerwowi.append((s.slot, zawodnik))
        else:
            wybor[s.slot] = zawodnik
    taktyki = []
    klubu = [t for t in zapis.tactics() if t.club_uid == club_uid and len(t.slots) == 11]
    druzyna = min((t.team_slot or 0 for t in klubu), default=0)
    for t in sorted((t for t in klubu if (t.team_slot or 0) == druzyna), key=lambda t: t.index):
        sloty = [(s.number, _bit(s.in_possession_positions), _bit(blok.out_of_possession_positions),
                  s.in_possession_mask or 0, blok.out_of_possession_mask or 0)
                 for s, blok in zip(t.slots, bloki_bez_pilki(t.slots))]
        taktyki.append((t, sloty))
    if not taktyki:
        return []
    aktywna = max(range(len(taktyki)), key=lambda i: (dopasowanie(taktyki[i][1], wybor, oceny or {}), -i))
    wynik = []
    for i, (t, sloty) in enumerate(taktyki):
        na_boisku = sloty_na_boisku(sloty)
        for wpis in na_boisku:
            zawodnik = (wybor.get(wpis["numer"]) or {}) if i == aktywna else {}
            wpis["uid"], wpis["nazwa"] = zawodnik.get("uid"), zawodnik.get("nazwa")
        mentalnosc = getattr(t.mentality, "raw", None) if t.mentality is not None else None
        wynik.append({
            "nazwa": t.name, "styl": t.style_name, "mentalnosc": MENTALNOSCI.get(mentalnosc),
            "formacja": formacja(s[1] for s in sloty), "formacja_bez": formacja(s[2] for s in sloty),
            "sloty": na_boisku, "rezerwowi": [z for _, z in sorted(rezerwowi, key=lambda r: r[0])],
            "aktywna": i == aktywna, "z_kopii": druzyna != 0,
        })
    return [wynik[aktywna]] + [w for i, w in enumerate(wynik) if i != aktywna]
