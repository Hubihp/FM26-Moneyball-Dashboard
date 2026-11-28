// Wykres "pizza" jak w FM27: kazda statystyka to wycinek kola, jego dlugosc = percentyl w pozycji (0-100),
// kolor = kategoria (wykonczenie, kreowanie, podania, obrona, bramkarz). Przy porownaniu wycinek statystyki dzieli
// sie na slupki zawodnikow (kolory zawodnikow), a kategorie pokazuje wewnetrzny pierscien. Rysowany w SVG -
// skaluje sie razem z powiekszeniem interfejsu i nie wymaga przeliczania kursora.
import { Group, Text } from '@mantine/core';
import { useState } from 'react';

export const KOLORY_KATEGORII: Record<string, string> = {
  'Wykończenie': '#e8665f',
  'Kreowanie': '#f59f00',
  'Podania': '#7c6cf2',
  'Obrona': '#f0609e',
  'Bramkarz': '#22b8cf',
  'Inne': '#868e96',
};
const KOLEJNOSC_KATEGORII = ['Wykończenie', 'Kreowanie', 'Podania', 'Obrona', 'Bramkarz', 'Inne'];
export const KOLORY_ZAWODNIKOW = ['#fcc419', '#ff8a3d', '#4dabf7', '#69db7c'];

export type SeriaPizzy = { nazwa: string; percentyle: (number | null)[]; wartosci: (number | null)[] };

type Props = {
  etykiety: string[];          // nazwy statystyk
  kategorie?: string[];
  serie: SeriaPizzy[];         // 1 zawodnik: wycinki w kolorach kategorii; 2-4: slupki w kolorach zawodnikow
  maksSzerokosc?: number;
  skalaTekstu?: number;        // >1: wieksze napisy (karta zawodnika), kolo odpowiednio mniejsze
};

const ROZMIAR = 640;           // viewBox (kwadrat); wykres skaluje sie do szerokosci kontenera
const C = ROZMIAR / 2;
const R_BAZOWY = 196;          // promien percentyla 100 (przy skali tekstu 1)
const R0 = 34;                 // srodek (pusty)
const PIERSCIEN = 10;          // pierscien kategorii przy porownaniu
const ODSTEP = 0.012;          // odstep miedzy wycinkami (radiany, z kazdej strony)

let R = R_BAZOWY;

const pkt = (r: number, a: number) => [C + r * Math.cos(a), C + r * Math.sin(a)];

function wycinek(r1: number, r2: number, a1: number, a2: number) {
  const [x1, y1] = pkt(r2, a1);
  const [x2, y2] = pkt(r2, a2);
  const [x3, y3] = pkt(r1, a2);
  const [x4, y4] = pkt(r1, a1);
  const duzy = a2 - a1 > Math.PI ? 1 : 0;
  return `M${x1},${y1} A${r2},${r2} 0 ${duzy} 1 ${x2},${y2} L${x3},${y3} A${r1},${r1} 0 ${duzy} 0 ${x4},${y4} Z`;
}

// wartosc jak w grze: procenty bez miejsc po przecinku, reszta z dwoma
export function wartoscStatystyki(nazwa: string, v: number | null): string {
  if (v === null || v === undefined || Number.isNaN(v)) return '–';
  if (nazwa.includes('(%)') || nazwa.startsWith('%')) return `${Math.round(v)}%`;
  return v.toFixed(2).replace('.', ',');
}

// nazwa w najwyzej dwoch wierszach
function wiersze(nazwa: string, maks = 18): string[] {
  const slowa = nazwa.split(' ');
  const out: string[] = [''];
  for (const s of slowa) {
    const ost = out[out.length - 1];
    if (ost && (ost + ' ' + s).length > maks && out.length < 2) out.push(s);
    else out[out.length - 1] = ost ? `${ost} ${s}` : s;
  }
  return out;
}

export default function Pizza({ etykiety, kategorie, serie, maksSzerokosc = 620, skalaTekstu = 1 }: Props) {
  const [aktywna, setAktywna] = useState<number | null>(null);
  // wieksze napisy potrzebuja wiecej miejsca na zewnatrz kola
  R = Math.round(R_BAZOWY - (skalaTekstu - 1) * 90);
  const f = (rozmiar: number) => rozmiar * skalaTekstu;
  const n = etykiety.length;
  if (!n || !serie.length) return null;
  const kat = (i: number) => kategorie?.[i] ?? 'Inne';
  // statystyki zgrupowane wg kategorii (kolejnosc jak w FM), w kategorii kolejnosc z serwera
  const kolejnosc = [...Array(n).keys()].sort((a, b) =>
    (KOLEJNOSC_KATEGORII.indexOf(kat(a)) - KOLEJNOSC_KATEGORII.indexOf(kat(b))) || a - b);
  const porownanie = serie.length > 1;
  const krok = (2 * Math.PI) / n;
  const start = -Math.PI / 2;
  const rWew = porownanie ? R0 + PIERSCIEN + 3 : R0;
  const promien = (p: number | null) => rWew + ((R - rWew) * Math.max(0, Math.min(100, p ?? 0))) / 100;
  const obecneKategorie = KOLEJNOSC_KATEGORII.filter((k) => kolejnosc.some((i) => kat(i) === k));

  // Etykiety na zewnatrz kola: pozycja z kata wycinka, potem rozsuwanie nachodzacych na siebie (szacowane
  // prostokaty tekstu) - przy wiekszej czcionce sasiednie etykiety u gory i u dolu kola zachodzily na siebie.
  const SZER_ZNAKU = 0.56;
  const etykietyPoz = kolejnosc.map((i, k) => {
    const nazwa = etykiety[i];
    const am = start + (k + 0.5) * krok;
    const cos = Math.cos(am);
    const sin = Math.sin(am);
    const kotwica: 'start' | 'middle' | 'end' = Math.abs(cos) < 0.08 ? 'middle' : cos > 0 ? 'start' : 'end';
    const linie = wiersze(nazwa, Math.round(18 / Math.sqrt(skalaTekstu)) + 2);
    const tekstWartosci = serie.map((s) => wartoscStatystyki(nazwa, s.wartosci[i])).join('  ')
      + (porownanie ? '' : ' 100%');
    const szer = Math.max(tekstWartosci.length * f(15) * SZER_ZNAKU, ...linie.map((l) => l.length * f(11.5) * SZER_ZNAKU));
    const wys = f(15) + linie.length * f(13);
    return { i, am, cos, sin, kotwica, linie, szer, wys, r: R + 22 + 4 * skalaTekstu };
  });
  const prostokat = (e: (typeof etykietyPoz)[number]) => {
    const [x, y] = pkt(e.r, e.am);
    const gora = e.sin < -0.3 ? y - e.linie.length * f(13) - f(13) : y - f(13);
    const lewo = e.kotwica === 'start' ? x : e.kotwica === 'end' ? x - e.szer : x - e.szer / 2;
    return { x, y, lewo, prawo: lewo + e.szer, gora, dol: gora + e.wys };
  };
  for (let proba = 0; proba < 12; proba++) {
    let zmiana = false;
    for (let a = 0; a < etykietyPoz.length; a++) {
      const b = (a + 1) % etykietyPoz.length;
      if (a === b) continue;
      const pa = prostokat(etykietyPoz[a]);
      const pb = prostokat(etykietyPoz[b]);
      const M = 6;      // minimalny odstep miedzy etykietami
      const nachodza = pa.lewo < pb.prawo + M && pb.lewo < pa.prawo + M && pa.gora < pb.dol + M && pb.gora < pa.dol + M;
      if (nachodza) {
        // dalej od kola odsuwamy etykiete blizsza pionu (u gory i u dolu brakuje miejsca w poziomie)
        const ktora = Math.abs(etykietyPoz[a].cos) < Math.abs(etykietyPoz[b].cos) ? a : b;
        etykietyPoz[ktora].r += 8;
        zmiana = true;
      }
    }
    if (!zmiana) break;
  }
  const poz = new Map(etykietyPoz.map((e) => [e.i, e]));

  return (
    <div style={{ width: '100%', maxWidth: maksSzerokosc, margin: '0 auto' }}>
      <svg viewBox={`0 0 ${ROZMIAR} ${ROZMIAR}`} width="100%" role="img" aria-label="Profil statystyk - wykres pizza"
        style={{ display: 'block', overflow: 'visible' }}>
        {/* pierscienie co 20 percentyli i linie podzialu - przerywane jak w grze */}
        {[20, 40, 60, 80, 100].map((p) => (
          <circle key={p} cx={C} cy={C} r={promien(p)} fill="none" stroke="#5c5f66" strokeOpacity={p === 100 ? 0.8 : 0.5}
            strokeDasharray={p === 100 ? undefined : '3 4'} strokeWidth={1} />
        ))}
        {kolejnosc.map((_, k) => {
          const [x1, y1] = pkt(rWew, start + k * krok);
          const [x2, y2] = pkt(R, start + k * krok);
          return <line key={k} x1={x1} y1={y1} x2={x2} y2={y2} stroke="#5c5f66" strokeOpacity={0.6} strokeDasharray="3 4" />;
        })}

        {kolejnosc.map((i, k) => {
          const a1 = start + k * krok;
          const a2 = a1 + krok;
          const nazwa = etykiety[i];
          const przygaszony = aktywna !== null && aktywna !== i;
          const elementy = [];
          if (porownanie) {
            // pierscien kategorii
            elementy.push(<path key="k" d={wycinek(R0, R0 + PIERSCIEN, a1 + ODSTEP, a2 - ODSTEP)} fill={KOLORY_KATEGORII[kat(i)]} />);
            const szer = (a2 - a1 - 2 * ODSTEP) / serie.length;
            serie.forEach((s, j) => {
              const p = s.percentyle[i];
              if (p === null || s.wartosci[i] === null) return;
              const b1 = a1 + ODSTEP + j * szer + 0.004;
              const b2 = b1 + szer - 0.008;
              elementy.push(
                <path key={j} d={wycinek(rWew, promien(p), b1, b2)} fill={KOLORY_ZAWODNIKOW[j % KOLORY_ZAWODNIKOW.length]}>
                  <title>{`${s.nazwa} - ${nazwa}: ${wartoscStatystyki(nazwa, s.wartosci[i])} (percentyl ${Math.round(p)})`}</title>
                </path>,
              );
            });
          } else {
            const s = serie[0];
            const p = s.percentyle[i];
            if (p !== null && s.wartosci[i] !== null) {
              elementy.push(
                <path key="w" d={wycinek(rWew, promien(p), a1 + ODSTEP, a2 - ODSTEP)} fill={KOLORY_KATEGORII[kat(i)]}>
                  <title>{`${nazwa}: ${wartoscStatystyki(nazwa, s.wartosci[i])} (percentyl ${Math.round(p)})`}</title>
                </path>,
              );
            }
          }
          // etykieta na zewnatrz: wartosci (kolor zawodnika przy porownaniu) i nazwa
          const e = poz.get(i)!;
          const [lx, ly] = pkt(e.r, e.am);
          const { kotwica, linie } = e;
          // nad kolem (sin < 0) tekst rosnie do gory, pod kolem w dol
          const yWartosci = e.sin < -0.3 ? ly - linie.length * f(13) : ly;
          return (
            <g key={i} opacity={przygaszony ? 0.35 : 1} onMouseEnter={() => setAktywna(i)} onMouseLeave={() => setAktywna(null)}
              style={{ transition: 'opacity 120ms' }}>
              {elementy}
              <text x={lx} y={yWartosci} textAnchor={kotwica} fontSize={f(15)} fontWeight={700} fill="#f1f3f5">
                {serie.map((s, j) => (
                  <tspan key={j} dx={j ? 8 : 0} fill={porownanie ? KOLORY_ZAWODNIKOW[j % KOLORY_ZAWODNIKOW.length] : '#f1f3f5'}>
                    {wartoscStatystyki(nazwa, s.wartosci[i])}
                    {!porownanie && s.percentyle[i] !== null && s.wartosci[i] !== null && (
                      <tspan fontSize={f(11)} fontWeight={600} fill="#909296" dx={4}>{Math.round(s.percentyle[i]!)}%</tspan>
                    )}
                  </tspan>
                ))}
              </text>
              <text x={lx} y={yWartosci + f(15)} textAnchor={kotwica} fontSize={f(11.5)} fill="#adb5bd">
                {linie.map((l, j) => <tspan key={j} x={lx} dy={j ? f(13) : 0}>{l}</tspan>)}
              </text>
            </g>
          );
        })}
        <circle cx={C} cy={C} r={R0 - 2} fill="#141517" stroke="#373a40" />
      </svg>
      <Group gap="md" justify="center" mt={4}>
        {obecneKategorie.map((k) => (
          <Group key={k} gap={6}>
            <span style={{ width: 11, height: 11, borderRadius: 2, background: KOLORY_KATEGORII[k], display: 'inline-block' }} />
            <Text size={skalaTekstu > 1 ? 'sm' : 'xs'}>{k}</Text>
          </Group>
        ))}
      </Group>
      {porownanie && (
        <Group gap="md" justify="center" mt={6}>
          {serie.map((s, j) => (
            <Group key={j} gap={6}>
              <span style={{ width: 18, height: 6, borderRadius: 2, background: KOLORY_ZAWODNIKOW[j % KOLORY_ZAWODNIKOW.length], display: 'inline-block' }} />
              <Text size="sm" fw={600}>{s.nazwa}</Text>
            </Group>
          ))}
        </Group>
      )}
    </div>
  );
}
