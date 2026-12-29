import assert from 'node:assert/strict'
import { chromium, firefox, webkit } from 'playwright'

for (const engine of [chromium, firefox, webkit]) {
  const browser = await engine.launch()
  try {
    const page = await browser.newPage({ deviceScaleFactor: 1 })
    await page.setContent(`<!doctype html><html lang="fr"><style>
      button { display:block; appearance:none; box-sizing:border-box; overflow:hidden;
        white-space:nowrap; font:16px/22px Arial,sans-serif; padding:8px 12px;
        border:1px solid #076952; color:#184135; opacity:1; background:white }
    </style><button disabled>Se déconnecter</button></html>`)
    await page.evaluate(() => document.fonts.ready)
    const button = page.getByRole('button', { name: 'Se déconnecter' })
    const results = []
    let first
    for (const [width, padding] of [[120, 0], [120, 12], [132, 12], [60, 12], [240, 12]]) {
      const metrics = await button.evaluate((el, [width, padding]) => {
        el.style.width = width + 'px'
        el.style.paddingRight = padding + 'px'
        const range = document.createRange()
        range.selectNodeContents(el)
        const edge = el.getBoundingClientRect().left + el.clientLeft + el.clientWidth
        const end = range.getBoundingClientRect().right
        return {
          width, padding, scrollGap: el.scrollWidth - el.clientWidth,
          textPastRight: Number((end - edge).toFixed(2))
        }
      }, [width, padding])
      results.push(metrics)
      if (width === 120) {
        const png = await button.screenshot()
        if (first) console.log(engine.name(), browser.version(), 'identical PNG bytes', first.equals(png))
        first = png
      }
    }
    console.table(results)
    assert(results[3].textPastRight > 1, 'The narrow control should clip')
    assert(results[4].textPastRight < 0, 'The wide control should have spare room')
  } finally {
    await browser.close()
  }
}
