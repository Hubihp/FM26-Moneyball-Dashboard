import { Alert, Card, Group, Loader, SimpleGrid, Stack, Table, Text, Title, Tooltip } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';

import { api, type MiesiacFinansow } from '../api';
import { eur, formatuj } from '../format';
import Wykres from './Wykres';

const KOLOR_STATUSU: Record<string, string> = { ok: 'teal', uwaga: 'yellow', 'błąd': 'red' };

function Liczba({ etykieta, wartosc, opis, kolor }: { etykieta: string; wartosc: string; opis?: string; kolor?: string }) {
  const tresc = (
    <Stack gap={0}>
      <Text size="xs" c="dimmed">{etykieta}</Text>
      <Text size="lg" fw={700} c={kolor}>{wartosc}</Text>
    </Stack>
  );
  return opis ? <Tooltip multiline w={320} label={opis}><div>{tresc}</div></Tooltip> : tresc;
}

const miesiac = (iso: string) => {
  const [r, m] = iso.split('-');
  return `${m}.${r}`;
};

// Kwoty na osiach i w podpowiedziach krotko: "12,3 mln €", "-850 tys. €"
const kwota = (v: number | null | undefined) => (v === null || v === undefined ? '–' : eur(v));

// Dwa panele ze wspolna osia miesiecy: u gory przeplywy miesiaca (przychody w gore, wydatki w dol, transfery netto
// osobno, wynik miesiaca linia), na dole saldo na koniec miesiaca (pole, czerwone ponizej zera)
function WykresFinansow({ miesiace }: { miesiace: MiesiacFinansow[] }) {
  const etykiety = miesiace.map((x) => miesiac(x.miesiac));
  const wynikOperacyjny = miesiace.map((x) => (x.przychody !== null && x.wydatki !== null ? x.przychody - x.wydatki : null));
  return (
    <Wykres
      wysokosc={460}
      opcje={{
        tooltip: {
          trigger: 'axis',
          axisPointer: { type: 'line' },
          formatter: (p: unknown) => {
            const lista = p as { dataIndex: number }[];
            const x = miesiace[lista[0]?.dataIndex ?? 0];
            if (!x) return '';
            const i = lista[0].dataIndex;
            return [`<b>${miesiac(x.miesiac)}</b>`,
              `Przychody: ${kwota(x.przychody)}`, `Wydatki: ${kwota(x.wydatki)}`,
              `w tym płace: ${kwota(x.place)}`,
              `Wynik bez transferów: <b>${kwota(wynikOperacyjny[i])}</b>`,
              `Transfery netto: ${kwota(x.transfery)}`,
              `Saldo na koniec miesiąca: <b>${kwota(x.saldo)}</b>`].join('<br/>');
          },
        },
        legend: { top: 0, data: ['Przychody', 'Wydatki', 'Transfery netto', 'Wynik bez transferów', 'Saldo'] },
        axisPointer: { link: [{ xAxisIndex: 'all' }] },
        grid: [
          { left: 90, right: 30, top: 40, height: '50%' },
          { left: 90, right: 30, top: '68%', bottom: 30 },
        ],
        xAxis: [
          { type: 'category', data: etykiety, gridIndex: 0, axisLabel: { show: false } },
          { type: 'category', data: etykiety, gridIndex: 1 },
        ],
        yAxis: [
          { type: 'value', gridIndex: 0, name: 'Przepływy w miesiącu', nameTextStyle: { align: 'left' },
            axisLabel: { formatter: (v: number) => kwota(v) } },
          { type: 'value', gridIndex: 1, name: 'Saldo', nameTextStyle: { align: 'left' },
            axisLabel: { formatter: (v: number) => kwota(v) }, splitNumber: 3 },
        ],
        series: [
          { name: 'Przychody', type: 'bar', stack: 'przeplyw', data: miesiace.map((x) => x.przychody),
            color: '#51cf66', barMaxWidth: 26 },
          { name: 'Wydatki', type: 'bar', stack: 'przeplyw', data: miesiace.map((x) => (x.wydatki === null ? null : -x.wydatki)),
            color: '#ff8787', barMaxWidth: 26 },
          { name: 'Transfery netto', type: 'bar', data: miesiace.map((x) => x.transfery), color: '#b197fc',
            barMaxWidth: 12 },
          { name: 'Wynik bez transferów', type: 'line', data: wynikOperacyjny, color: '#fcc419', symbolSize: 6,
            lineStyle: { width: 2 }, z: 5 },
          { name: 'Saldo', type: 'line', xAxisIndex: 1, yAxisIndex: 1, data: miesiace.map((x) => x.saldo),
            areaStyle: { opacity: 0.25 }, lineStyle: { width: 2 }, symbolSize: 5 },
        ],
      }}
    />
  );
}

type Place = NonNullable<NonNullable<Awaited<ReturnType<typeof api.finanse>>>['place']>;

// Pensje: wydatki teraz, po wygasnieciu kontraktow, wobec salda i na tle ligi
function Pensje({ pl }: { pl: Place }) {
  const liga = pl.liga;
  const roznica = pl.rocznie - pl.po_wygasnieciu_rocznie;
  return (
    <Card withBorder>
      <Title order={6} mb="xs">Pensje</Title>
      <SimpleGrid cols={{ base: 2, md: 4 }}>
        <Liczba etykieta="Wydatki na pensje (rocznie)" wartosc={eur(pl.rocznie)}
          opis={`${eur(pl.tygodniowo)} / tydz. Źródło: ${pl.zrodlo}${pl.zrodlo === 'lista płac klubu'
            ? ` (sama suma pensji zawodników: ${eur(pl.zawodnicy_rocznie)})` : ''}.`} />
        <Liczba etykieta="Po wygaśnięciu kontraktów (rocznie)" wartosc={eur(pl.po_wygasnieciu_rocznie)}
          kolor="teal"
          opis={`Gdy nie przedłużysz kontraktów kończących się w ciągu 12 miesięcy: o ${eur(roznica)} rocznie mniej (${eur(roznica / 52)} / tydz.).`} />
        <Liczba etykieta="Pensje / saldo klubu" wartosc={pl.procent_salda === null ? '–' : `${Math.round(pl.procent_salda * 100)}%`}
          kolor={pl.procent_salda !== null && pl.procent_salda > 1 ? 'red' : undefined}
          opis={`Roczne wydatki na pensje wobec obecnego salda (${eur(pl.saldo)}). Powyżej 100% - roczne pensje przekraczają pieniądze na koncie.`} />
        <Liczba etykieta="Na tle ligi" wartosc={liga ? `${liga.miejsce}. z ${liga.klubow}` : '–'}
          opis={liga ? `${liga.nazwa}: roczne pensje zawodników pierwszej drużyny (${eur(liga.moje)}) wobec innych klubów ligi; mediana ligi ${eur(liga.mediana)}.` : 'Brak danych ligi.'} />
      </SimpleGrid>
      {liga && (
        <Wykres
          wysokosc={Math.max(220, liga.kluby.length * 22 + 40)}
          opcje={{
            grid: { left: 170, right: 70, top: 10, bottom: 20 },
            tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' },
              valueFormatter: (v: unknown) => eur(Number(v)) },
            xAxis: { type: 'value', axisLabel: { formatter: (v: number) => eur(v) } },
            yAxis: { type: 'category', inverse: true, data: liga.kluby.map((k) => k.klub ?? '?'),
              axisLabel: { fontSize: 11 } },
            series: [{
              type: 'bar', name: 'Pensje zawodników (rocznie)',
              data: liga.kluby.map((k) => ({ value: k.rocznie, itemStyle: { color: k.moj ? '#fcc419' : '#4dabf7' } })),
              label: { show: true, position: 'right', fontSize: 10, color: '#adb5bd',
                formatter: (x: { value?: unknown }) => eur(Number(x.value)) },
            }, {
              type: 'line', name: 'Mediana ligi', data: [], markLine: { symbol: 'none', silent: true,
                lineStyle: { color: '#adb5bd', type: 'dashed' }, label: { formatter: 'mediana', color: '#adb5bd' },
                data: [{ xAxis: liga.mediana }] },
            }],
          }}
        />
      )}
      <Text size="xs" c="dimmed" mt={4}>
        Na tle ligi: roczne pensje zawodników pierwszej drużyny każdego klubu ligi (z danych zapisu); Twój klub na żółto, linia przerywana - mediana ligi.
      </Text>
    </Card>
  );
}

function Finanse({ wersja }: { wersja: number }) {
  const dane = useQuery({ queryKey: ['finanse', wersja], queryFn: api.finanse });
  if (dane.isLoading) return <Loader />;
  if (dane.error) return <Alert color="red">{(dane.error as Error).message}</Alert>;
  const f = dane.data;
  if (!f?.ma_dane || !f.podsumowanie) {
    return <Alert color="gray">Finanse wymagają zapisu gry z Twoim klubem (przy CSV i danych demo ich nie ma).</Alert>;
  }
  const p = f.podsumowanie;
  const m = f.miesiace;
  return (
    <Stack gap="md">
      <Card withBorder>
        <SimpleGrid cols={{ base: 2, md: 6 }}>
          <Liczba etykieta="Saldo" wartosc={eur(p.saldo)} kolor={(p.saldo ?? 0) < 0 ? 'red' : undefined} />
          <Liczba etykieta={`Przychody (${p.miesiecy} mies.)`} wartosc={eur(p.przychody)}
            opis="Bez transferów: bilety, prawa telewizyjne, sponsorzy, nagrody i inne." />
          <Liczba etykieta={`Wydatki (${p.miesiecy} mies.)`} wartosc={eur(p.wydatki)} opis="Bez transferów, z płacami." />
          <Liczba etykieta="Wynik bez transferów / mies." wartosc={eur(p.wynik_operacyjny_miesiac)}
            kolor={(p.wynik_operacyjny_miesiac ?? 0) < 0 ? 'red' : 'teal'} />
          <Liczba etykieta="Prognoza salda za 12 mies." wartosc={eur(p.prognoza_salda_12)}
            kolor={(p.prognoza_salda_12 ?? 0) < 0 ? 'red' : undefined}
            opis="Saldo dziś + 12 × średni miesięczny wynik bez transferów z ostatnich 12 miesięcy. Sprzedaże i zakupy zawodników zmienią ten wynik." />
          <Liczba etykieta="Płace / przychody" wartosc={p.udzial_plac === null ? '–' : `${Math.round(p.udzial_plac * 100)}%`}
            kolor={p.status_plac ? KOLOR_STATUSU[p.status_plac] : undefined}
            opis={`Roczne płace zawodników (${eur(p.place_rocznie)}: tygodniowa lista płac × 52) wobec rocznych przychodów bez transferów (${eur(p.przychody_rocznie)}). Powyżej ${Math.round(p.prog_plac * 100)}% klub zwykle traci pieniądze; UEFA dopuszcza koszty kadry do 70% przychodów.`} />
        </SimpleGrid>
        <Group gap="xl" mt="sm">
          <Text size="sm">Płace: <b>{eur(p.place_tydzien)}</b> / tydz. z budżetu <b>{eur(p.budzet_plac_tydzien)}</b>
            {p.place_tydzien !== null && p.budzet_plac_tydzien !== null
              ? ` (wolne ${eur(Math.max(0, p.budzet_plac_tydzien - p.place_tydzien))})` : ''}</Text>
          <Text size="sm">Budżet transferowy: <b>{eur(p.budzet_transferowy)}</b></Text>
          <Text size="sm">Transfery ({p.miesiecy} mies.): <b style={{ color: (p.transfery ?? 0) < 0 ? '#ff8787' : '#69db7c' }}>
            {(p.transfery ?? 0) > 0 ? '+' : ''}{eur(p.transfery)}</b></Text>
        </Group>
      </Card>
      {f.place && <Pensje pl={f.place} />}
      <WykresFinansow miesiace={m} />
      {f.wygasajace.length > 0 && (
        <>
          <Title order={6}>Kontrakty wygasające w ciągu 12 miesięcy</Title>
          <Text size="xs" c="dimmed">
            Ich płace ({eur(f.wygasajace.reduce((a, x) => a + (x.Płaca_tydzien ?? 0), 0))} / tydz.) zwolnią się
            z budżetu, jeśli nie przedłużysz umów. Koszt 3 lat - ile kosztowałoby przedłużenie o 3 lata przy obecnej
            pensji (razem {eur(f.wygasajace.reduce((a, x) => a + (x.Koszt_3_lata ?? 0), 0))}).
          </Text>
          <Table striped maw={820}>
            <Table.Thead>
              <Table.Tr><Table.Th>Piłkarz</Table.Th><Table.Th ta="right">Wiek</Table.Th><Table.Th>Wygasa</Table.Th>
                <Table.Th ta="right">Płaca / tydz.</Table.Th><Table.Th ta="right">Koszt pensji (3 lata)</Table.Th></Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {f.wygasajace.map((x) => (
                <Table.Tr key={x.Piłkarz + x.Wygasa}>
                  <Table.Td>{x.Piłkarz}</Table.Td><Table.Td ta="right">{x.Wiek ?? '–'}</Table.Td>
                  <Table.Td>{formatuj(x.Wygasa, 'data')}</Table.Td><Table.Td ta="right">{eur(x.Płaca_tydzien)}</Table.Td>
                  <Table.Td ta="right">{eur(x.Koszt_3_lata)}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        </>
      )}
      <Text size="xs" c="dimmed">
        Dane miesięczne z zapisu gry. Znaczenie części pól (przychody, wydatki, płace, transfery) biblioteka fmsave
        oznacza jako niepotwierdzone; saldo, lista płac i budżety są potwierdzone.
      </Text>
    </Stack>
  );
}

export default function Klub({ wersja }: { wersja: number }) {
  return <Finanse wersja={wersja} />;
}
