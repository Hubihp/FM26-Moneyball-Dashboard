import { ActionIcon, Badge, Button, Drawer, Group, Loader, Select, SimpleGrid, Stack, Table, Text, Title, Tooltip } from '@mantine/core';
import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { api, type Wiersz, type ZapytanieRankingu } from '../api';
import { eur, formatuj, kolorWyniku } from '../format';
import HistoriaZawodnika from './HistoriaZawodnika';
import RozbicieWyniku from './RozbicieWyniku';
import { useMenuZawodnika } from './MenuZawodnika';
import Pizza from './Pizza';

type Props = {
  id: string | null;
  wiersz: Wiersz | undefined;
  zapytanie: ZapytanieRankingu;
  wersja: number;
  mojKlubUid: number | null | undefined;
  ulubiona: boolean;
  przelaczUlubiona: () => void;
  zamknij: () => void;
  otworz: (id: string) => void;
  dodajDoPorownania: (id: string) => void;
  // nawigacja po tabeli, z ktorej otwarto karte (strzalki w lewo / prawo)
  poprzedni?: () => void;
  nastepny?: () => void;
  licznik?: string;
};

const zmiana = (x: unknown) => (typeof x === 'number' ? `${x >= 0 ? '+' : '−'}${Math.abs(x).toFixed(1).replace('.', ',')}` : '–');

function Pole({ etykieta, wartosc }: { etykieta: string; wartosc: string }) {
  return (
    <Stack gap={0}>
      <Text size="sm" c="dimmed">{etykieta}</Text>
      <Text size="md" fw={600}>{wartosc}</Text>
    </Stack>
  );
}

// Funkcje FM z zapisu gry: oceny we wszystkich rolach pozycji (atrybuty 1-20), klauzula, HG, status w kadrze
function SekcjaFM({ id, w, zapytanie, wersja }: { id: string; w: Wiersz; zapytanie: ZapytanieRankingu; wersja: number }) {
  const silnik = zapytanie.filtry.silnik_fm ?? true;
  const dane = useQuery({
    queryKey: ['zawodnik-fm', wersja, zapytanie.pozycja, id, zapytanie.wagi, zapytanie.k_baza,
      zapytanie.ignoruj_mnoznik, silnik],
    queryFn: () => api.zawodnik({ pozycja: zapytanie.pozycja, id, wagi: zapytanie.wagi,
      ignoruj_mnoznik: zapytanie.ignoruj_mnoznik, k_baza: zapytanie.k_baza, silnik_fm: silnik }),
    retry: false,
  });
  const d = dane.data ?? {};
  const rolePrefiksu = (prefiks: string) => Object.entries(d)
    .filter(([k, v]) => k.startsWith(prefiks) && typeof v === 'number')
    .map(([k, v]) => [k.slice(prefiks.length), v as number] as const).sort((a, b) => b[1] - a[1]);
  const role = rolePrefiksu('Rola|');
  const roleBez = rolePrefiksu('RolaBez|');
  const x: Wiersz = { ...w, ...d };
  const klauzula = typeof x['Klauzula'] === 'number' ? x['Klauzula'] as number : null;
  const hg = x['HG'] === 'klub' ? 'wychowanek mojego klubu' : x['HG'] === 'kraj' ? 'wychowanek kraju mojego klubu' : null;
  if (!role.length && !roleBez.length && klauzula === null && !hg && !x['Status w kadrze']) return null;
  return (
    <Stack gap={6}>
      <Text fw={600} size="sm">Według gry (atrybuty i kontrakt z zapisu)</Text>
      {[['Z piłką', role], ['Bez piłki', roleBez]].map(([tytul, lista]) => (lista as typeof role).length > 0 && (
        <Group key={tytul as string} gap={6}>
          <Text size="sm" c="dimmed" w={70}>{tytul as string}</Text>
          {(lista as typeof role).map(([nazwa, ocena], i) => (
            <Tooltip key={nazwa} label={`Średnia ważona atrybutów roli w skali 1-20${silnik ? ', z wagami silnika' : ''}`}>
              <Badge variant={i === 0 ? 'filled' : 'light'} color="gray"
                styles={{ root: { textTransform: 'none' } }}
                leftSection={<span style={{ display: 'inline-block', width: 8, height: 8, borderRadius: 4,
                  background: kolorWyniku(30 + (ocena - 6) * 4) }} />}>
                {nazwa}: {formatuj(ocena, 'dec1')}
              </Badge>
            </Tooltip>
          ))}
        </Group>
      ))}
      <Group gap="lg">
        {x['Status w kadrze'] ? <Pole etykieta="Status w kadrze" wartosc={String(x['Status w kadrze'])} /> : null}
        {klauzula !== null && (
          <Pole etykieta={`Klauzula odstępnego${x['Klauzula_krajowa_do'] ? ` (krajowa do ${formatuj(x['Klauzula_krajowa_do'], 'data')})` : ''}`}
            wartosc={eur(klauzula)} />
        )}
        {hg && <Pole etykieta="Home-grown" wartosc={hg} />}
      </Group>
    </Stack>
  );
}

const PROG_WZMOCNIENIA = 3;     // jak analiza.PROG_WZMOCNIENIA

export default function KartaZawodnika({ id, wiersz, zapytanie, wersja, mojKlubUid, ulubiona, przelaczUlubiona, zamknij,
  otworz, dodajDoPorownania, poprzedni, nastepny, licznik }: Props) {
  const menu = useMenuZawodnika();
  // strzalki w lewo / prawo: poprzedni i nastepny zawodnik z tabeli (nie w polach tekstowych)
  useEffect(() => {
    if (!id) return undefined;
    const klawisz = (e: KeyboardEvent) => {
      if (e.ctrlKey || e.altKey || e.metaKey) return;
      const cel = e.target as HTMLElement | null;
      if (cel && (cel.tagName === 'INPUT' || cel.tagName === 'TEXTAREA' || cel.isContentEditable)) return;
      if (e.key === 'ArrowLeft' && poprzedni) { e.preventDefault(); poprzedni(); }
      if (e.key === 'ArrowRight' && nastepny) { e.preventDefault(); nastepny(); }
    };
    window.addEventListener('keydown', klawisz);
    return () => window.removeEventListener('keydown', klawisz);
  }, [id, poprzedni, nastepny]);
  // porownanie na wykresie pizza z wybranym zawodnikiem mojego klubu (ta sama pozycja); lista z porownania z moim
  const [porownanyZ, setPorownanyZ] = useState<string | null>(null);
  useEffect(() => setPorownanyZ(null), [id]);
  const zMoim = useQuery({
    queryKey: ['porownanie-z-moim', wersja, zapytanie.pozycja, id, zapytanie.wagi, zapytanie.k_baza,
      zapytanie.ignoruj_mnoznik],
    queryFn: () => api.porownanieZMoim({ ...zapytanie, id: id! }),
    enabled: !!id && mojKlubUid !== null && mojKlubUid !== undefined,
  });
  const moiNaPozycji = zMoim.data?.moi ?? [];
  const idsRadaru = porownanyZ ? [id!, porownanyZ] : [id!];
  // werdykt wobec wybranego zawodnika mojego klubu: wzmocnienie przy SCORE wyzszym o co najmniej 3 (jak dawniej
  // wobec najlepszego), podobny poziom w granicach 3, inaczej nie wzmacnia
  const wybranyMoj = moiNaPozycji.find((m) => String(m['ID']) === porownanyZ);
  const werdykt = (() => {
    const ja = wiersz?.['SCORE'];
    const jego = wybranyMoj?.['SCORE'];
    if (!wybranyMoj || typeof ja !== 'number' || typeof jego !== 'number') return null;
    const roznica = ja - jego;
    const [tekst, kolor] = roznica >= PROG_WZMOCNIENIA ? ['Wzmocnienie', 'teal']
      : roznica > -PROG_WZMOCNIENIA ? ['Podobny poziom', 'yellow'] : ['Nie wzmacnia', 'red'];
    return { tekst, kolor, roznica, jego, nazwa: wybranyMoj['Piłkarz'] };
  })();
  const radar = useQuery({
    queryKey: ['radar', wersja, zapytanie.pozycja, idsRadaru, zapytanie.filtry.kandydaci],
    queryFn: () => api.radar(zapytanie.pozycja, idsRadaru, true),
    enabled: !!id,
    placeholderData: (poprzednie) => poprzednie,
  });
  const podobni = useQuery({
    queryKey: ['podobni', wersja, zapytanie, id],
    queryFn: () => api.podobni({ ...zapytanie, id: id!, n: 8 }),
    enabled: !!id,
  });

  const w = wiersz ?? {};
  const seria = radar.data?.seria.find((s) => s.id === id);
  const moj = (x: Wiersz) => mojKlubUid !== null && mojKlubUid !== undefined && x['Klub_UID'] === mojKlubUid;
  const okazje = typeof w['Okazje'] === 'string' && w['Okazje'] ? (w['Okazje'] as string).split('; ') : [];

  return (
    <Drawer opened={!!id} onClose={zamknij} position="right" size="min(1400px, 78%)"
      title={(
        <Group gap="sm" wrap="nowrap">
          <Title order={4}>{String(w['Piłkarz'] ?? id ?? '')}</Title>
          {licznik && (
            <Group gap={4} wrap="nowrap">
              <ActionIcon variant="default" disabled={!poprzedni} onClick={poprzedni} aria-label="Poprzedni zawodnik"
                title="Poprzedni zawodnik (strzałka w lewo)">‹</ActionIcon>
              <Text size="xs" c="dimmed" style={{ whiteSpace: 'nowrap' }}>{licznik}</Text>
              <ActionIcon variant="default" disabled={!nastepny} onClick={nastepny} aria-label="Następny zawodnik"
                title="Następny zawodnik (strzałka w prawo)">›</ActionIcon>
            </Group>
          )}
        </Group>
      )}>
      {id && (
        <Stack>
          <Group gap="xs">
            {moj(w) && <Badge color="yellow" variant="filled">Twój zawodnik</Badge>}
            <Badge variant="light">{String(w['Klub'] ?? '–')}</Badge>
            <Badge variant="light" color="gray">{String(w['Liga'] ?? '–')}</Badge>
            {w['Pozycja'] ? <Badge variant="outline">pozycje: {String(w['Pozycja'])}</Badge> : null}
            {w['Wypożyczony'] ? (
              <Badge color="orange">wypożyczony{w['Wypożyczenie_do'] ? ` do ${formatuj(w['Wypożyczenie_do'], 'data')}` : ''}</Badge>
            ) : null}
            {w['Statystyki_niepełne'] ? (
              <Tooltip multiline w={320} label={'Część minut zawodnik rozegrał w rozgrywkach, w których gra nie liczy '
                + 'szczegółowych statystyk (pressing, przechwyty, dryblingi, główki, sprinty). Te statystyki liczone są '
                + 'tylko z pozostałych minut, a gdy ich za mało - wynik przyjmuje średnią pozycji (bez kary za brak danych).'}>
                <Badge color="orange" variant="light">⚠ niepełne statystyki</Badge>
              </Tooltip>
            ) : null}
            {w['Pareto'] ? (
              <Tooltip label="Nikt w tabeli nie ma jednocześnie wyższego SCORE i niższego kosztu">
                <Badge color="teal" variant="outline">granica wynik/koszt</Badge>
              </Tooltip>
            ) : null}
            {okazje.map((o) => <Badge key={o} color="grape" variant="light">{o}</Badge>)}
            {w['Kandydat'] ? (
              <Tooltip label="Gra nominalnie na innej pozycji - wynik według kryteriów wybranej pozycji">
                <Badge color="grape" variant="outline">
                  kandydat do przekwalifikowania: z {String(w['Kandydat z pozycji'] ?? '?')}
                  {typeof w['Ocena na pozycji'] === 'number' ? ` · ocena na pozycji ${w['Ocena na pozycji']}/20` : ''}
                </Badge>
              </Tooltip>
            ) : null}
          </Group>
          <SimpleGrid cols={{ base: 3, lg: 5 }}>
            <Pole etykieta="SCORE" wartosc={formatuj(w['SCORE'], 'score')} />
            <Pole etykieta="Percentyl" wartosc={formatuj(w['Percentyl'], 'pasek')} />
            <Pole etykieta="Wiek" wartosc={formatuj(w['Wiek'], 'int')} />
            <Pole etykieta="Wartość" wartosc={eur(w['Wartość_Numeryczna'] as number | null)} />
            <Pole etykieta="Płaca" wartosc={formatuj(w['Zarobki_Numeryczne'], 'eur_tyg')} />
            <Pole etykieta="Kontrakt do" wartosc={formatuj(w['Wygasa_Data'], 'data')} />
            <Pole etykieta="Minuty" wartosc={formatuj(w['Minuty'], 'int')} />
            <Pole etykieta="Noga" wartosc={String(w['Preferowana noga'] ?? '–')} />
            <Pole etykieta="Koszt (cena + 3 lata pensji)" wartosc={eur(w['Koszt'] as number | null)} />
            <Pole etykieta={w['Wycena_ograniczona'] ? 'Wycena wg wyniku (ograniczona)' : 'Wycena wg wyniku'}
              wartosc={eur(w['Wycena wg wyniku'] as number | null)} />
            <Pole etykieta={w['U21'] ? 'Niedowartościowanie (U21)' : 'Niedowartościowanie'}
              wartosc={formatuj(w['Niedowartościowanie'], 'mnoznik')} />
            {w['Kontuzje_2_lata'] !== undefined ? (
              <Pole etykieta="Kontuzje (2 lata)" wartosc={formatuj(w['Kontuzje_2_lata'], 'int')} />
            ) : null}
            {typeof w['Prognoza SCORE'] === 'number' ? (
              <Tooltip multiline w={330} label={`Wiek ${formatuj(w['Wiek'], 'int')} → ${zmiana(w['Prognoza_wiek'])} pkt `
                + `(krzywa wieku); powrót w stronę średniej pozycji ${zmiana(w['Prognoza_regresja'])} pkt (część wyniku `
                + 'z jednego sezonu to szczęście i mała próba).'}>
                <div><Pole etykieta="Prognoza SCORE za rok" wartosc={formatuj(w['Prognoza SCORE'], 'score')} /></div>
              </Tooltip>
            ) : null}
            {typeof w['Wady'] === 'string' && w['Wady'] ? (
              <Tooltip multiline w={330} label="Atrybuty poniżej 6, które wg testu silnika FM27 najbardziej obniżają odsetek wygranych.">
                <div><Pole etykieta="Wady (atrybuty < 6)" wartosc={String(w['Wady'])} /></div>
              </Tooltip>
            ) : null}
          </SimpleGrid>
          {w['Ligi_gry'] ? (
            <Text size="xs" c="dimmed">
              Gdzie grał w tym sezonie: {String(w['Ligi_gry'])}. Mnożnik ligi w SCORE ważony minutami:{' '}
              {formatuj(w['Mnożnik_Ligi'], 'dec2')} (liga klubu {formatuj(w['Mnożnik_ligi_klubu'], 'dec2')}).
            </Text>
          ) : null}
          {w['Wycena_ograniczona'] ? (
            <Text size="xs" c="dimmed">
              Wycena ograniczona do zakresu danych modelu: zawodnik ma wynik lub wiek poza zakresem zawodników tej
              pozycji, na których model się uczy, więc wycena nie jest ekstrapolowana i nie przekracza najwyższej ceny w puli.
            </Text>
          ) : null}
          {w['U21'] ? (
            <Text size="xs" c="dimmed">
              U21: cena młodego zawodnika zawiera potencjał, którego model wyceny nie widzi (zna tylko wynik, wiek i
              kontrakt), więc niedowartościowanie jest zaniżone - zawodnik może być tańszy, niż wynika z tej liczby.
            </Text>
          ) : null}

          <SekcjaFM id={id} w={w} zapytanie={zapytanie} wersja={wersja} />

          {id && <RozbicieWyniku id={id} zapytanie={zapytanie} wersja={wersja} />}



          <Group grow>
            <Button variant="light" onClick={() => dodajDoPorownania(id)}>Dodaj do porównania</Button>
            <Button variant={ulubiona ? 'filled' : 'light'} color="yellow" onClick={przelaczUlubiona} disabled={!wiersz}>
              {ulubiona ? 'Usuń z listy życzeń' : 'Dodaj do listy życzeń'}
            </Button>
          </Group>

          {wiersz && <HistoriaZawodnika id={id} wiersz={wiersz} zapytanie={zapytanie} wersja={wersja} />}

          <Group justify="space-between" align="flex-end">
            <Title order={5}>Profil statystyk (percentyl w pozycji)</Title>
            {moiNaPozycji.length > 0 && (
              <Select w={320} clearable searchable placeholder="Bez porównania" label="Porównaj z zawodnikiem mojego klubu"
                value={porownanyZ} onChange={setPorownanyZ}
                data={moiNaPozycji.map((m) => ({ value: String(m['ID']),
                  label: `${String(m['Piłkarz'])} (SCORE ${formatuj(m['SCORE'], 'score')})` }))} />
            )}
          </Group>
          {werdykt && (
            <Group gap="sm">
              <Badge size="lg" variant="light" color={werdykt.kolor}>{werdykt.tekst}</Badge>
              <Text size="sm">
                SCORE: <b>{formatuj(w['SCORE'], 'score')}</b> wobec <b>{formatuj(werdykt.jego, 'score')}</b>
                {' '}({String(werdykt.nazwa)}) - różnica{' '}
                <b style={{ color: werdykt.roznica >= 0 ? '#69db7c' : '#ff8787' }}>
                  {werdykt.roznica > 0 ? '+' : ''}{formatuj(werdykt.roznica, 'dec1')}
                </b>
              </Text>
            </Group>
          )}
          {radar.isLoading && <Loader size="sm" />}
          {seria && radar.data && (
            <Pizza etykiety={radar.data.nazwy ?? radar.data.etykiety} kategorie={radar.data.kategorie}
              skalaTekstu={porownanyZ ? 1.15 : 1.3} maksSzerokosc={porownanyZ ? 760 : 680}
              serie={radar.data.seria.map((s) => ({
                nazwa: s.id === id ? String(w['Piłkarz'] ?? id) : String(s.pilkarz ?? s.id),
                percentyle: s.percentyle, wartosci: s.wartosci }))} />
          )}

          <Title order={5}>Podobni zawodnicy (spośród widocznych w tabeli)</Title>
          {podobni.isLoading && <Loader size="sm" />}
          {podobni.data && (
            <Table striped>
              <Table.Thead>
                <Table.Tr>
                  <Table.Th>Piłkarz</Table.Th><Table.Th>Klub</Table.Th><Table.Th>Wiek</Table.Th>
                  <Table.Th>SCORE</Table.Th><Table.Th>Wartość</Table.Th><Table.Th>Zgodność</Table.Th>
                </Table.Tr>
              </Table.Thead>
              <Table.Tbody>
                {podobni.data.wiersze.map((p) => (
                  <Table.Tr key={String(p['ID'])} style={{ cursor: 'pointer' }} onClick={() => otworz(String(p['ID']))}
                    onContextMenu={(e) => menu.otworzMenu(e, { id: String(p['ID']), pozycja: zapytanie.pozycja,
                      pilkarz: String(p['Piłkarz'] ?? ''), wiersz: p })}
                    className={moj(p) ? 'wiersz-moj-klub' : undefined}>
                    <Table.Td fw={moj(p) ? 700 : undefined} c={moj(p) ? 'yellow' : undefined}>{String(p['Piłkarz'])}</Table.Td>
                    <Table.Td>{String(p['Klub'] ?? '–')}</Table.Td>
                    <Table.Td>{formatuj(p['Wiek'], 'int')}</Table.Td>
                    <Table.Td>{formatuj(p['SCORE'], 'score')}</Table.Td>
                    <Table.Td>{eur(p['Wartość_Numeryczna'] as number | null)}</Table.Td>
                    <Table.Td>{Math.round(Math.max(0, Number(p['Podobieństwo'])) * 100)}%</Table.Td>
                  </Table.Tr>
                ))}
              </Table.Tbody>
            </Table>
          )}
        </Stack>
      )}
    </Drawer>
  );
}
