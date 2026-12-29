import { createInstance } from 'i18next'

const resources = {
  en: { translation: { delete_one: 'Delete {{count}} file', delete_other: 'Delete {{count}} files' } },
  de: { translation: { delete_one: '{{count}} Datei löschen', delete_other: '{{count}} Dateien löschen' } },
}

export default async function Page({ params, searchParams }) {
  const { lang } = await params
  const { count, fit } = await searchParams
  const i18n = createInstance()
  const t = await i18n.init({ lng: lang, fallbackLng: false, resources })

  return (
    <button type="button" style={{
      width: fit === 'auto' ? 'auto' : 140,
      boxSizing: 'border-box', border: 0, padding: '12px',
      font: '16px Arial, sans-serif', background: '#8a2732', color: 'white', borderRadius: 8,
    }}>
      <span style={{ display: 'block', overflow: 'hidden', whiteSpace: 'nowrap' }}>
        {t('delete', { count: count === '2' ? 2 : 1 })}
      </span>
    </button>
  )
}
