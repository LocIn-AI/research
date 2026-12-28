import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const cwd = mkdtempSync(join(tmpdir(), 'two-buttons-'))
const save = (file, obj) => writeFileSync(join(cwd, file), JSON.stringify(obj))
const env = { PATH: process.env.PATH, HOME: cwd, CI: '1', NO_COLOR: '1', DO_NOT_TRACK: '1',
  LINGO_TELEMETRY_DISABLED: '1', GT_TELEMETRY_DISABLED: '1', OTEL_SDK_DISABLED: 'true' }

function run(bin, args, expected) {
  const r = spawnSync(bin, args, { cwd, env, encoding: 'utf8', timeout: 30_000 })
  if (r.error) throw r.error
  assert.equal(r.status, expected, r.stdout + r.stderr)
  return r.stdout
}

const check = code => JSON.parse(run('lingo', ['check', '--json'], code))
const validate = code => JSON.parse(run('locinai', ['validate', '--json'], code)).data
const fr = 'locales/fr/translation.json'

try {
  for (const dir of ['.lingo', 'locales/en', 'locales/de', 'locales/fr']) {
    mkdirSync(join(cwd, dir), { recursive: true })
  }
  save('package.json', { name: 'two-buttons', private: true })
  save('gt.config.json', { defaultLocale: 'en', locales: ['de', 'fr'],
    files: { json: { include: ['locales/[locale]/translation.json'] } } })
  save('.lingo/config.json', { sourceLocale: 'en', targetLocales: ['de', 'fr'],
    files: [{ pattern: 'locales/en/translation.json' }] })
  save('locales/en/translation.json', { retry: 'Retry', signOut: 'Sign out' })
  save('locales/de/translation.json', { retry: 'Erneut versuchen', signOut: 'Abmelden' })
  const french = { retry: 'Réessayer', signOut: 'Se déconnecter' }
  save(fr, french)
  const dry = run('gt', ['translate', '--dry-run'], 0)
  assert.match(dry, /locales\/en\/translation\.json/)
  assert.match(dry, /No files were sent/)
  console.log('gt found the English file in a dry run.')

  rmSync(join(cwd, fr))
  const missing = check(1)
  assert.ok(missing.issues.some(i => i.type === 'missing-target' && i.file === fr))
  console.log('No French file. lingo check reported a missing target.')

  save(fr, { retry: french.retry })
  const partial = check(0)
  assert.equal(partial.stats.files.lockfile, false)
  assert.equal(partial.stats.files.locales, 2)
  assert.deepEqual(partial.issues, [])
  const result = validate(3)
  assert.ok(result.issues.some(i => i.type === 'missing_key' && i.key === 'signOut' && i.language === 'fr'))
  assert.equal(result.languages.find(l => l.code === 'fr').coverage, 50)
  console.log('One French key. lingo check passed. locinai validate found signOut missing.')

  save(fr, french)
  assert.deepEqual(check(0).issues, [])
  assert.deepEqual(validate(0).issues, [])
  console.log('Both French keys. Both checks passed.')
} finally {
  rmSync(cwd, { recursive: true, force: true })
}
