import { Alert, Box, Button, Chip, Group, Loader, Stack, Text } from '@mantine/core';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useMemo } from 'react';

import { api, type Kolumna, type Wiersz } from '../api';
import { kluczZawodnika, usePamiec, type WpisListy } from '../pamiec';
import type { Ustawienia } from './PanelBoczny';
import TabelaRankingu, { type EdycjaTagow } from './TabelaRankingu';

type Props = {
  lista: WpisListy[];
  setLista: (lista: WpisListy[]) => void;
  wersja: number;
  wagi: Record<string, Record<string, number>>;
  ustawienia: Ustawienia;
  mojKlubUid: number | null | undefined;
  naWybor: (pozycja: string, id: string, wiersz: Wiersz, kolejnosc?: Wiersz[]) => void;
  pozycja: string;
  zaznaczeni: string[];
  naZaznaczenie: (ids: string[], wszystkie: string[]) => void;
};

// Zawodnicy oznaczeni gwiazdka - z aktualnym wynikiem w pozycji, z ktorej zostali dodani
export default function ListaZyczen({ lista, setLista, wersja, wagi, ustawienia, mojKlubUid, naWybor, pozycja,
  zaznaczeni, naZaznaczenie }: Props) {
  const zapytanie = {
    wpisy: lista.map((w) => ({ klucz: w.klucz, pozycja: w.pozycja, pilkarz: w.pilkarz })),
    pozycja,
    wagi,
    ignoruj_mnoznik: ustawienia.ignoruj_mnoznik,
    k_baza: ustawienia.k_baza,
  };
  // filtr po tagach (zapamietany); pusty = wszyscy
  const [filtrTagow, setFiltrTagow] = usePamiec<string[]>('fm-lista-filtr-tagow', []);
  const dane = useQuery({
    queryKey: ['lista-zyczen', wersja, zapytanie],
    queryFn: () => api.listaZyczen(zapytanie),
    enabled: lista.length > 0,
    placeholderData: keepPreviousData,
  });

  // Tagi: zapisane we wpisach listy (pamiec programu); kolumna "Tagi" po nazwisku, filtr nad tabela
  const tagiWg = new Map(lista.map((w) => [w.klucz, w.tagi ?? []]));
  const wszystkieTagi = [...new Set(lista.flatMap((w) => w.tagi ?? []))].sort((a, b) => a.localeCompare(b, 'pl'));
  const aktywneFiltry = filtrTagow.filter((t) => wszystkieTagi.includes(t));
  const edycjaTagow: EdycjaTagow = {
    tagi: (w) => tagiWg.get(kluczZawodnika(w)) ?? [],
    podpowiedzi: wszystkieTagi,
    ustaw: (w, tagi) => {
      const klucz = kluczZawodnika(w);
      const czyste = [...new Set(tagi.map((t) => t.trim()).filter(Boolean))];
      setLista(lista.map((x) => (x.klucz === klucz ? { ...x, tagi: czyste } : x)));
    },
  };
  // wiersze i kolumny zapamietane: nowa tablica przy kazdym renderze kazalaby tabeli przeliczac wiersze
  const kluczFiltra = aktywneFiltry.join('|');
  const wiersze: Wiersz[] = useMemo(() => (dane.data?.wiersze ?? [])
    .map((w) => ({ ...w, Tagi: (tagiWg.get(kluczZawodnika(w)) ?? []).join(', ') }))
    .filter((w) => !kluczFiltra
      || (tagiWg.get(kluczZawodnika(w)) ?? []).some((t) => kluczFiltra.split('|').includes(t))),
  // eslint-disable-next-line react-hooks/exhaustive-deps
  [dane.data, lista, kluczFiltra]);
  const kolumny: Kolumna[] = useMemo(() => {
    if (!dane.data) return [];
    const k = [...dane.data.kolumny];
    const po = k.findIndex((x) => x.pole === 'Piłkarz');
    k.splice(po + 1, 0, { naglowek: 'Tagi', pole: 'Tagi', format: 'tekst', statystyka: false, nizsze_lepsze: false });
    return k;
  }, [dane.data]);


  if (lista.length === 0) {
    return (
      <Alert color="gray" title="Lista życzeń jest pusta">
        Kliknij gwiazdkę przy zawodniku w rankingu albo w karcie zawodnika, aby dodać go do listy.
        Lista jest zapamiętywana w tej przeglądarce, także po zamknięciu aplikacji.
      </Alert>
    );
  }

  const nieznalezieni = lista.filter((w) => dane.data?.nieznalezieni.includes(w.klucz));
  const ulubione = new Set(lista.map((w) => w.klucz));

  return (
    <Stack h="100%" gap="xs">
      <Group justify="space-between">
        <Text size="sm">
          Zawodników na liście: {lista.length}. Wynik liczony w pozycji, z której zawodnik został dodany, z bieżącymi
          wagami. Kolumny jak w Rankingu pozycji {pozycja} (wybranej na boisku). Gwiazdka usuwa z listy. Kliknij
          komórkę „Tagi”, aby dodać tagi (np. obserwować, za drogi, styczeń). Zaznacz do 4 zawodników do porównania.
        </Text>
        <Group gap="xs">
          {dane.isFetching && <Loader size="xs" />}
          <Button variant="subtle" color="red" onClick={() => setLista([])}>Wyczyść listę</Button>
        </Group>
      </Group>
      {dane.error && <Alert color="red">{(dane.error as Error).message}</Alert>}
      {nieznalezieni.length > 0 && (
        <Alert color="yellow" title="Nie znaleziono w obecnych danych">
          <Text size="sm">
            {nieznalezieni.map((w) => `${w.pilkarz} (${w.klub}, ${w.pozycja})`).join(', ')} - np. po wczytaniu innego
            zapisu albo gdy zawodnik nie spełnia już progu minut.
          </Text>
          <Button mt="xs" variant="light" color="yellow"
            onClick={() => setLista(lista.filter((w) => !nieznalezieni.includes(w)))}>
            Usuń nieznalezionych z listy
          </Button>
        </Alert>
      )}
      {wszystkieTagi.length > 0 && (
        <Group gap="xs">
          <Text size="sm" fw={500}>Tagi:</Text>
          <Chip.Group multiple value={aktywneFiltry} onChange={setFiltrTagow}>
            <Group gap={6}>
              {wszystkieTagi.map((t) => (
                <Chip key={t} value={t} size="xs" color="grape">
                  {t} ({lista.filter((w) => (w.tagi ?? []).includes(t)).length})
                </Chip>
              ))}
            </Group>
          </Chip.Group>
          {aktywneFiltry.length > 0 && (
            <Button size="compact-xs" variant="subtle" onClick={() => setFiltrTagow([])}>pokaż wszystkich</Button>
          )}
        </Group>
      )}
      {dane.data && (
        <Box style={{ flex: 1, minHeight: 300 }}>
          <TabelaRankingu
            kolumny={kolumny}
            wiersze={wiersze}
            edycjaTagow={edycjaTagow}
            mojKlubUid={mojKlubUid}
            naWybor={(id, w, kolejnosc) => w && naWybor(String(w['Pozycja na liście']), id, w, kolejnosc)}
            ulubione={ulubione}
            przelaczUlubione={(w) => setLista(lista.filter((x) => x.klucz !== kluczZawodnika(w)))}
            zaznaczeni={zaznaczeni}
            naZaznaczenie={naZaznaczenie}
            kluczUkladu="lista"
          />
        </Box>
      )}
    </Stack>
  );
}
