from types import SimpleNamespace

import numpy as np
import pandas as pd

from fm_moneyball import analiza, fm_gra
from fm_moneyball.zrodla.zapis_fm import dane_fm


def _atrybuty(**wartosci):
    baza = {k: 10 for k in fm_gra.ATRYBUTY}
    baza.update(wartosci)
    return {fm_gra.PREFIKS_ATRYBUTU + k: v for k, v in baza.items()}


def test_ocena_roli_skala_atrybutow_i_najlepsza_rola():
    df = pd.DataFrame([_atrybuty(), _atrybuty(heading=20, jumping_reach=20, strength=20, bravery=20, teamwork=20,
                                              balance=20)])
    wynik = fm_gra.dolicz_role(df, "Napastnik")
    # same dziesiatki: bez testow silnika 10; z ocena przedzialowa wyzej (np. pracowitosc 10 jest warta prawie
    # tyle co 18), ale w skali atrybutow
    assert fm_gra.dolicz_role(df, "Napastnik", silnik=False).loc[0, "Ocena roli"] == 10.0
    assert 10.0 < wynik.loc[0, "Ocena roli"] < 13.0
    assert wynik.loc[1, "Rola FM"] == "Target man"            # silny w powietrzu
    assert wynik.loc[1, "Ocena roli"] == wynik.loc[1, "Rola|Target man"]
    wybrana = fm_gra.dolicz_role(df, "Napastnik", rola="Snajper")
    assert (wybrana["Rola FM"] == "Snajper").all()


def test_wagi_silnika_premiuja_szybkosc():
    df = pd.DataFrame([_atrybuty(pace=20, acceleration=20), _atrybuty(technique=20, first_touch=20)])
    rola = fm_gra.ROLE_FM["Lewy Skrzydłowy"][0]
    z_silnikiem = fm_gra.ocena_roli(df, rola, silnik=True)
    bez = fm_gra.ocena_roli(df, rola, silnik=False)
    assert z_silnikiem[0] - z_silnikiem[1] > bez[0] - bez[1]
    # bramkarz bez wag silnika
    assert fm_gra.wagi_roli(fm_gra.ROLE_FM["Bramkarz"][0], True, bramkarz=True)["agility"] == 1.0


def test_bez_atrybutow_bez_zmian():
    df = pd.DataFrame({"SCORE": [50.0]})
    assert fm_gra.dolicz_role(df, "Napastnik") is df


def test_klauzula_wg_kraju_i_daty():
    df = pd.DataFrame({
        "Klub_kraj_ID": [1, 2, 1, 1],
        "Klauzula_ogolna": [np.nan, np.nan, 5e6, np.nan],
        "Klauzula_zagraniczna": [9e6, 9e6, np.nan, np.nan],
        "Klauzula_krajowa": [np.nan, 4e6, 3e6, 2e6],
        "Klauzula_krajowa_do": [pd.NaT, pd.NaT, pd.NaT, pd.Timestamp("2027-01-01")],
    })
    wynik = fm_gra.klauzula_dla_klubu(df, kraj_mojego_klubu=1, data_gry="2028-01-01")
    assert np.isnan(wynik[0])          # klub z mojego kraju: zagraniczna nie obowiazuje
    assert wynik[1] == 9e6             # zagraniczny klub: krajowa nie obowiazuje
    assert wynik[2] == 3e6             # najnizsza z obowiazujacych
    assert np.isnan(wynik[3])          # krajowa wygasla


def test_home_grown_i_filtr():
    df = pd.DataFrame({"HG_kraje": ["1;2", "3", None], "HG_kluby": ["77", "88", None], "SCORE": [1.0, 2.0, 3.0]})
    hg = fm_gra.home_grown(df, 1, 77)
    assert list(hg.fillna("-")) == ["klub", "-", "-"]
    df["HG"] = fm_gra.home_grown(df, 3, 99)
    assert list(df["HG"].fillna("-")) == ["-", "kraj", "-"]
    widoczni = analiza.filtruj(df, analiza.Filtry(home_grown="kraj"))
    assert list(widoczni["SCORE"]) == [2.0]


def test_okazja_klauzuli():
    df = pd.DataFrame({"SCORE": [60.0, 60.0], "Wygasa_Data": [pd.Timestamp("2031-01-01")] * 2,
                       "Wartość_Numeryczna": [10e6, 10e6], "Zarobki_Numeryczne": [1e5, 1e5], "Wiek": [25, 25],
                       "Klauzula": [8e6, 15e6]})
    wynik = analiza.wzbogac(df, "2028-01-01")
    assert "klauzula ≤ wartość" in wynik.loc[0, "Okazje"]
    assert "klauzula" not in wynik.loc[1, "Okazje"]


def test_dane_fm_z_rekordu_zapisu():
    klauzule = [SimpleNamespace(kind=SimpleNamespace(raw=0x12), parameter=365, value=1000),
                SimpleNamespace(kind=SimpleNamespace(raw=0x00), parameter=None, value=3000),
                SimpleNamespace(kind=SimpleNamespace(raw=0x20), parameter=None, value=50)]
    zawodnik = SimpleNamespace(
        attributes=SimpleNamespace(pace=15, acceleration=0), reputation=SimpleNamespace(current=4000),
        club_reputation=5000, club_nation_id=137, home_grown_nation_ids=(137, 150), home_grown_club_uids=(5,),
        contract=SimpleNamespace(clauses=klauzule, start=pd.Timestamp("2027-01-01").date()))
    d = dane_fm(zawodnik, kurs=2.0)
    assert d["Atr|pace"] == 15 and d["Atr|acceleration"] is None and d["Atr|finishing"] is None
    assert d["HG_kraje"] == "137;150" and d["HG_kluby"] == "5"
    assert d["Klauzula_krajowa"] == 2000.0 and d["Klauzula_ogolna"] == 6000.0
    assert d["Klauzula_krajowa_do"] == pd.Timestamp("2028-01-01")


def test_wagi_silnika_z_testu_fm27():
    from fm_moneyball.fm_gra import WAGI_SILNIKA, WPLYW_FM27
    assert WAGI_SILNIKA["pace"] == 2.0 and WAGI_SILNIKA["acceleration"] == 1.81 and WAGI_SILNIKA["stamina"] == 1.73
    assert all(WAGI_SILNIKA[a] > WAGI_SILNIKA[b] for a, b in [("jumping_reach", "anticipation"), ("work_rate", "agility")])
    assert "technique" not in WAGI_SILNIKA and "tackling" not in WAGI_SILNIKA      # wplyw ~0 lub ujemny: bez zmian
    assert min(WPLYW_FM27.values()) >= 6


def test_ocena_przedzialowa_i_wady():
    import pandas as pd
    from fm_moneyball.fm_gra import PREFIKS_ATRYBUTU as P, wady, wartosc_efektywna
    # pracowitosc: caly zysk do 12, powyzej nic (tabele 6-8)
    wr = wartosc_efektywna("work_rate", pd.Series([1, 6, 12, 18, 20]))
    assert wr[0] == 1 and wr[2] == 18 and wr[3] == 18 and wr[4] == 18 and 12 < wr[1] < 14
    # szybkosc: 1 -> 1, 18 -> 18, rosnie przez caly zakres
    sz = wartosc_efektywna("pace", pd.Series([1, 6, 12, 18]))
    assert sz[0] == 1 and abs(sz[3] - 18) < 1e-9 and sz[1] < sz[2] < sz[3]
    # atrybut bez danych z testu - bez zmian
    assert list(wartosc_efektywna("passing", pd.Series([7, 15]))) == [7, 15]
    df = pd.DataFrame({P + "pace": [4, 12], P + "work_rate": [5, 3], P + "stamina": [10, 14]})
    w = wady(df)
    assert w[0] == "Szybkość 4, Pracowitość 5" or w[0] == "Pracowitość 5, Szybkość 4"
    assert w[1] == "Pracowitość 3"


def test_wady_tylko_z_testami_silnika():
    import pandas as pd
    from fm_moneyball.fm_gra import PREFIKS_ATRYBUTU as P, ATRYBUTY, dolicz_role
    df = pd.DataFrame({P + a: [10, 4] for a in ATRYBUTY})
    z = dolicz_role(df, "Napastnik", silnik=True)
    assert "Wady" in z.columns and z.loc[1, "Wady"] != "" and z.loc[0, "Wady"] == ""
    bez = dolicz_role(z, "Napastnik", silnik=False)
    assert "Wady" not in bez.columns
    assert "Wady" not in dolicz_role(df, "Bramkarz", silnik=True).columns
