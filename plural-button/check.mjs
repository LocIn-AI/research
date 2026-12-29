import assert from 'node:assert/strict'
import { chromium, webkit } from 'playwright'

const labels = {
  en: ['Delete 1 file', 'Delete 2 files'],
  de: ['1 Datei löschen', '2 Dateien löschen'],
}

for (const engine of [chromium, webkit]) {
  const browser = await engine.launch()
  try {
    const page = await browser.newPage()
    for (const width of [320, 390, 1280]) {
      await page.setViewportSize({ width, height: 844 })
      for (const [lang, names] of Object.entries(labels)) {
        for (const [i, name] of names.entries()) {
          for (const fit of ['fixed', 'auto']) {
            const url = `http://127.0.0.1:9372/${lang}?count=${i + 1}&fit=${fit}`
            const response = await page.goto(url)
            assert.equal(response.status(), 200)
            assert.equal(await page.locator('html').getAttribute('lang'), lang)
            await page.evaluate(() => document.fonts.ready)
            const button = page.getByRole('button', { name, exact: true })
            assert.equal(await button.count(), 1, url)
            assert.equal(await button.innerText(), name)
            assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width)
            const measure = node => [node.scrollWidth, node.clientWidth]
            const [outer, box] = await button.evaluate(measure)
            assert.equal(outer, box)
            const [text, slot] = await button.locator('span').evaluate(measure)
            console.log(engine.name(), width, name, fit, outer, text, slot)
            const expectedClip = lang === 'de' && i === 1 && fit === 'fixed'
            assert.equal(text > slot, expectedClip, url)
          }
        }
      }
    }
  } finally {
    await browser.close()
  }
}
