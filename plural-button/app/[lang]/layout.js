import { notFound } from 'next/navigation'

export default async function Layout({ children, params }) {
  const { lang } = await params
  if (lang !== 'en' && lang !== 'de') notFound()

  return <html lang={lang}><body>{children}</body></html>
}
