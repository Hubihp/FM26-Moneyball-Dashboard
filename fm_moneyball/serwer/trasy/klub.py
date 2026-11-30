"""Trasy klubu: finanse mojego klubu (z odczytu zapisu)."""
from fastapi import APIRouter, HTTPException

from fm_moneyball import finanse as fin
from fm_moneyball.analiza import moi_zawodnicy


def utworz(stan, obl):
    router = APIRouter(prefix="/api")

    def _moj_klub():
        uid = stan.migawka()["meta"].get("moj_klub_uid")
        if uid is None:
            raise HTTPException(409, "Nie wiem, którym klubem grasz - wczytaj zapis kariery.")
        return uid

    @router.get("/finanse")
    def finanse():
        """Miesieczne finanse mojego klubu, wskazniki z ostatnich 12 miesiecy i wygasajace kontrakty."""
        uid = _moj_klub()
        miesiace = stan.finanse.get(str(uid)) or []
        wszyscy = stan.wszyscy_zawodnicy()
        kadra = moi_zawodnicy(wszyscy, uid, tylko_pierwsza=True) if wszyscy is not None else None
        podsumowanie = fin.podsumowanie(miesiace)
        return {"miesiace": miesiace, "podsumowanie": podsumowanie,
                "wygasajace": fin.wygasajace_kontrakty(kadra, obl.data_gry()), "ma_dane": bool(miesiace),
                "place": fin.place_klubu(wszyscy, uid, obl.data_gry(), podsumowanie)}

    return router
