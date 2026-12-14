import { chromium } from 'playwright';

const BASE_URL = process.env.E2E_BASE_URL || 'http://127.0.0.1:8080';

async function run() {
  const browser = await chromium.launch({ headless: true });
  const errors = [];

  try {
    // Test mobile viewport (iPhone 14 dimensions)
    const context = await browser.newContext({ viewport: { width: 390, height: 844 } });
    const page = await context.newPage();
    page.on('pageerror', (err) => errors.push(String(err)));

    await page.goto(BASE_URL, { waitUntil: 'domcontentloaded', timeout: 15000 });
    await page.waitForSelector('#panel-evangelho.active');

    // 1. Highlight a verse in Evangelho
    const firstVerse = page.locator('#gospelVersesContainer .verse-item').first();
    await firstVerse.click();
    const badgeText = await page.locator('#highlightCounterPill').textContent();
    if (!badgeText || !badgeText.includes('1')) throw new Error('Falha ao grifar versículo: ' + badgeText);

    // 2. Navigate through all bottom tabs
    for (const tab of ['explicado', 'homilia', 'lectio', 'terco', 'novena', 'biblia']) {
      await page.locator(`.bottom-nav [data-tab="${tab}"]`).click();
      await page.waitForSelector(`#panel-${tab}.active`);
    }

    // 3. Test Catholic Bible search for deuterocanonical book "Tobias"
    await page.fill('#bibleSearchInput', 'Tobias');
    const visibleBooks = await page.locator('#bibleBooksContainer .book-card').count();
    if (visibleBooks !== 1) throw new Error('Busca por Tobias deveria retornar 1 livro, retornou: ' + visibleBooks);

    // 4. Account/login stays hidden while the backend is not linked in production
    const accountButtons = await page.locator('.open-account-btn:visible').count();
    if (accountButtons !== 0) throw new Error('Botão de conta deveria estar oculto, visíveis: ' + accountButtons);

    if (errors.length > 0) throw new Error('Erros JS no console: ' + errors.join('; '));
    console.log('E2E_PLAYWRIGHT_MOBILE_OK');
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error('E2E_FAILED:', err);
  process.exit(1);
});
