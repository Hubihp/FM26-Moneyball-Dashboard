// Test dymny interfejsu (CI przed zbudowaniem programu): serwer z danymi demo, przeglądarka klika główne karty
// i sprawdza miejsca, które wcześniej się psuły. Uruchomienie: node e2e/smoke.mjs [adres]
// (serwer musi działać: python -m fm_moneyball --bez-przegladarki). Kod wyjścia 1 = błąd.
import { chromium } from 'playwright';

const ADRES = process.argv[2] ?? process.env.ADRES ?? 'http://127.0.0.1:8765';
const bledy = [];
const sprawdz = (warunek, opis) => {
  if (!warunek) bledy.push(opis);
  console.log(`${warunek ? 'OK  ' : 'BŁĄD'} ${opis}`);
};

async function zapytanie(sciezka, cialo) {
  const odp = await fetch(ADRES + sciezka, cialo === undefined ? undefined
    : { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(cialo) });
  return odp.json();
}

// dane demo i czekanie na koniec wczytywania
await zapytanie('/api/zrodlo', { typ: 'demo' });
for (let i = 0; i < 120; i++) {
  const stan = await zapytanie('/api/stan');
  if (stan.status === 'gotowe') break;
  if (stan.status === 'blad') throw new Error(`Błąd wczytywania demo: ${stan.komunikat}`);
  await new Promise((r) => setTimeout(r, 1000));
}

const przegladarka = await chromium.launch();
const strona = await przegladarka.newPage({ viewport: { width: 1600, height: 1000 } });
const bledyStrony = [];
strona.on('pageerror', (e) => bledyStrony.push(String(e)));
strona.on('console', (m) => {
  // odpowiedzi 4xx API (np. brak meczów w danych demo) przeglądarka też zgłasza jako błąd konsoli - pomijamy
  if (m.type() === 'error' && !m.text().includes('Failed to load resource')) bledyStrony.push(m.text());
});
const panel = () => strona.locator('[role=tabpanel]:visible');
const karta = (nazwa) => strona.getByRole('tab', { name: new RegExp(`^${nazwa}`) }).click();
const wierszeListy = () => strona.evaluate(() => {
  const p = [...document.querySelectorAll('[role=tabpanel]')].find((e) => e.offsetParent !== null);
  return p ? new Set([...p.querySelectorAll('.ag-row[row-id]')].map((r) => r.getAttribute('row-id'))).size : -1;
});

try {
  await strona.goto(ADRES);
  await strona.waitForSelector('.ag-row', { timeout: 30000 });
  sprawdz(await strona.locator('.ag-row').count() > 0, 'ranking ma wiersze');

  // kolejność kart
  const karty = (await strona.getByRole('tab').allInnerTexts()).map((t) => t.split(' (')[0].trim());
  sprawdz(karty.slice(0, 4).join('|') === 'Ranking|Lista życzeń|Porównanie|Wykresy', `kolejność kart: ${karty.join(', ')}`);

  // karta zawodnika z wykresem pizza
  await panel().locator('.ag-row [col-id="Piłkarz"]').first().click();
  await strona.waitForTimeout(2500);
  sprawdz(await strona.locator('svg[aria-label^="Profil statystyk"]').count() > 0, 'karta zawodnika: wykres pizza');
  await strona.keyboard.press('Escape');
  await strona.waitForTimeout(600);

  // filtr kolumny pod prawym przyciskiem
  await panel().locator('.ag-header-cell[col-id="Wiek"]').click({ button: 'right' });
  await strona.waitForTimeout(600);
  sprawdz(await strona.locator('.ag-filter').count() > 0, 'filtr kolumny otwiera się prawym przyciskiem');
  await strona.keyboard.press('Escape');

  // dymek nagłówka przy powiększeniu 150% jest przy kursorze
  await strona.evaluate(() => {
    document.documentElement.style.zoom = '1.5';
    document.documentElement.style.setProperty('--skala', '1.5');
    window.dispatchEvent(new Event('fm-skala'));
  });
  await strona.waitForTimeout(600);
  const naglowek = await panel().locator('.ag-header-cell[col-id="Wiek"]').boundingBox();
  await strona.mouse.move(naglowek.x + naglowek.width / 2, naglowek.y + naglowek.height / 2);
  await strona.waitForTimeout(1000);
  const dymek = await strona.locator('.ag-tooltip').first().boundingBox().catch(() => null);
  sprawdz(!!dymek && Math.abs(dymek.x - (naglowek.x + naglowek.width / 2)) < 30,
    `dymek przy kursorze przy zoomie 150% (dymek x=${dymek && Math.round(dymek.x)}, kursor x=${Math.round(naglowek.x + naglowek.width / 2)})`);
  await strona.evaluate(() => {
    document.documentElement.style.zoom = '1';
    document.documentElement.style.setProperty('--skala', '1');
    window.dispatchEvent(new Event('fm-skala'));
  });
  await strona.mouse.move(5, 5);

  // lista życzeń: dodanie w rankingu, powrót z Porównania (wcześniej tabela pokazywała stary stan)
  await karta('Lista');
  await strona.waitForTimeout(1500);
  const przed = Math.max(0, await wierszeListy());
  await karta('Ranking');
  await strona.waitForTimeout(800);
  const gwiazdki = panel().locator('button.gwiazdka:not(.aktywna)');
  await gwiazdki.nth(0).click();
  await strona.waitForTimeout(300);
  await gwiazdki.nth(0).click();
  await karta('Lista');
  await strona.waitForTimeout(2500);
  sprawdz(await wierszeListy() === przed + 2, 'lista życzeń: 2 nowe wiersze po dodaniu w rankingu');
  await karta('Porównanie');
  await strona.waitForTimeout(1500);
  await karta('Lista');
  await strona.waitForTimeout(2500);
  sprawdz(await wierszeListy() === przed + 2, 'lista życzeń: ten sam stan po powrocie z Porównania');

  // wszystkie karty otwierają się bez błędów strony
  for (const nazwa of ['Porównanie', 'Wykresy', 'Moja kadra', 'Profil drużyny', 'Mecze', 'Klub', 'Ligi i kraje', 'Ranking']) {
    const zakladka = strona.getByRole('tab', { name: new RegExp(`^${nazwa}`) });
    if (!await zakladka.count()) continue;
    const ileBledow = bledyStrony.length;
    await zakladka.click();
    await strona.waitForTimeout(2000);
    sprawdz(bledyStrony.length === ileBledow, `karta „${nazwa}” bez błędów strony`);
  }

  // zmiana pozycji na boisku
  await strona.locator('nav').getByText('ŚO', { exact: true }).first().click();
  await strona.waitForTimeout(2500);
  sprawdz(await panel().locator('.ag-row').count() > 0, 'ranking po zmianie pozycji na ŚO');
} catch (e) {
  bledy.push(`wyjątek testu: ${e.message}`);
  await strona.screenshot({ path: 'e2e-blad.png' }).catch(() => {});
} finally {
  await przegladarka.close();
}

sprawdz(bledyStrony.length === 0, `brak błędów strony${bledyStrony.length ? ': ' + bledyStrony.join(' | ') : ''}`);
if (bledy.length) {
  console.error(`\nTest dymny nie przeszedł (${bledy.length}):\n- ${bledy.join('\n- ')}`);
  process.exit(1);
}
console.log('\nTest dymny przeszedł.');
