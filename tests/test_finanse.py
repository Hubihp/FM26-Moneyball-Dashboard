"""Finanse klubu z zapisu gry."""
import pandas as pd

from fm_moneyball import finanse


def test_podsumowanie_finansow():
    miesiace = [{"miesiac": f"2027-{m:02d}-01", "saldo": 1000 * m, "przychody": 100, "wydatki": 80, "place": 60,
                 "transfery": 0, "place_tydzien": 10, "budzet_plac_tydzien": 12, "budzet_transferowy": 5}
                for m in range(1, 13)]
    p = finanse.podsumowanie(miesiace)
    assert p["wynik_operacyjny_miesiac"] == 20 and p["prognoza_salda_12"] == 12000 + 240
    assert p["udzial_plac"] == round(520 / 1200, 3) and p["status_plac"] == "ok"


def test_wygasajace_kontrakty_z_kosztem_3_lat():
    kadra = pd.DataFrame({"Piłkarz": ["A", "B"], "Zarobki_Numeryczne": [520000.0, 1040000.0], "Wiek": [30, 25],
                          "Wygasa_Data": pd.to_datetime(["2028-12-31", "2031-06-30"])})
    w = finanse.wygasajace_kontrakty(kadra, pd.Timestamp("2028-07-07").date())
    assert [x["Piłkarz"] for x in w] == ["A"]
    assert w[0]["Płaca_tydzien"] == 10000 and w[0]["Koszt_3_lata"] == 1560000
