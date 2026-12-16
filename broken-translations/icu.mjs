// Read just the ICU candidate pairs in one batch. Tag names are checked separately.
import { readFileSync } from 'node:fs'
import { parse, TYPE } from '@formatjs/icu-messageformat-parser'

const rules = new Map()
function categories(lang, type) {
  const locale = lang === 'pt' ? 'pt-BR' : lang
  const key = locale + type
  if (!rules.has(key)) {
    if (!Intl.PluralRules.supportedLocalesOf([locale]).length) throw Error(locale)
    const rule = new Intl.PluralRules(locale, {type})
    // Integer witnesses include two full mod-100 cycles and the million forms.
    const counts = [...Array(201).keys(), 1_000_000, 2_000_000]
    rules.set(key, rule.resolvedOptions().pluralCategories.filter(c => c !== 'other').map(c => {
      const samples = counts.filter(n => rule.select(n) === c)
      if (!samples.length) throw Error(`No example for ${key} ${c}`)
      return [c, samples]
    }))
  }
  return rules.get(key)
}

function inspect(text, lang) {
  const args = new Set(), gaps = [], plurals = []
  function visit(nodes) {
    const words = []
    for (const node of nodes) {
      if (node.type === TYPE.literal) words.push(node.value)
      if (node.type === TYPE.literal || node.type === TYPE.pound) continue
      args.add(node.value)
      if (node.type === TYPE.plural) {
        plurals.push(node.value)
        for (const [category, counts] of categories(lang, node.pluralType)) {
          if (Object.hasOwn(node.options, category)) continue
          const count = counts.find(n => !Object.hasOwn(node.options, '=' + (n + node.offset)))
          if (count !== undefined) {
            gaps.push({name: node.value, type: node.pluralType, category, example: count + node.offset})
          }
        }
      }
      for (const [key, branch] of Object.entries(node.options ?? {})) {
        const text = visit(branch.value)
        if (key === 'other') words.push(text)
      }
    }
    return words.join(' ')
  }
  try {
    const visible = visit(parse(text, {ignoreTag: true, requiresOtherClause: true}))
    return {args: [...args], gaps, plurals, visible}
  } catch (e) {
    if (!(e instanceof SyntaxError)) throw e
    return {error: e.message}
  }
}

const pairs = JSON.parse(readFileSync(0, 'utf8'))
const results = pairs.map(([source, target, lang]) => [inspect(source, 'en'), inspect(target, lang)])
console.log(JSON.stringify({cldr: process.versions.cldr, results}))
