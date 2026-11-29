import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { landingHeaders } from '../app/utils/securityHeaders'
import { TWITTER_CARD_PATH, buildBreadcrumbJsonLd, buildFaqJsonLd, buildLandingJsonLd } from '../app/utils/seo'
import en from '../i18n/locales/en'
import ms from '../i18n/locales/ms'

const landingRoot = resolve(__dirname, '..')
const read = (...parts: string[]) => readFileSync(resolve(landingRoot, ...parts), 'utf8')

interface ChangelogFile {
  version: string
  date: string
  badge: string
  title: string
  body: string
}

// Reads the landing changelog Markdown for one locale, newest first (spec 0062, WEB-LAND-005).
function readChangelog(lang: 'en' | 'ms'): ChangelogFile[] {
  const dir = resolve(landingRoot, 'content', lang, 'changelog')
  if (!existsSync(dir)) return []
  return readdirSync(dir)
    .filter(file => file.endsWith('.md'))
    .map((file) => {
      const [, front = '', body = ''] = readFileSync(resolve(dir, file), 'utf8').match(/^---\n([\s\S]*?)\n---\n?([\s\S]*)$/) ?? []
      const meta = Object.fromEntries(front.split('\n').map((line) => {
        const at = line.indexOf(':')
        return [line.slice(0, at).trim(), line.slice(at + 1).trim().replace(/^['"]|['"]$/g, '')]
      }))
      return { version: meta.version ?? '', date: meta.date ?? '', badge: meta.badge ?? '', title: meta.title ?? '', body: body.trim() }
    })
    .sort((a, b) => b.date.localeCompare(a.date) || b.version.localeCompare(a.version, undefined, { numeric: true }))
}

function collectKeys(obj: Record<string, unknown>, prefix = ''): string[] {
  const keys: string[] = []
  for (const [k, v] of Object.entries(obj).sort(([a], [b]) => a.localeCompare(b))) {
    const path = prefix ? `${prefix}.${k}` : k
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      keys.push(...collectKeys(v as Record<string, unknown>, path))
    } else {
      keys.push(path)
    }
  }
  return keys
}

describe('Standalone landing site, bilingual legal pages, and changelog (spec 0060)', () => {
  it('[WEB-LAND-001] configures security headers, canonical/hreflang/OG metadata, and semantic landmarks', () => {
    const prod = landingHeaders(true)
    expect(prod['Strict-Transport-Security']).toBe('max-age=31536000; includeSubDomains')
    expect(prod['Content-Security-Policy']).toContain('default-src \'self\'')
    expect(prod['X-Frame-Options']).toBe('DENY')
    expect(prod['X-Content-Type-Options']).toBe('nosniff')
    expect(prod['Referrer-Policy']).toBe('strict-origin-when-cross-origin')
    expect(prod['Permissions-Policy']).toContain('camera=()')
    expect(prod['Cross-Origin-Opener-Policy']).toBe('same-origin')

    const dev = landingHeaders(false)
    expect(dev['Strict-Transport-Security']).toBeUndefined()
    expect(dev['Content-Security-Policy']).toContain('ws: wss:')

    const nuxtConfig = read('nuxt.config.ts')
    expect(nuxtConfig).toContain('@nuxtjs/i18n')
    expect(nuxtConfig).toContain('@nuxt/a11y')
    expect(nuxtConfig).toContain('https://ai-shield.my')

    expect(collectKeys(ms)).toEqual(collectKeys(en))

    expect(read('app', 'app.vue')).toContain('<NuxtRouteAnnouncer')
    const header = read('app', 'components', 'AppHeader.vue')
    expect(header).toContain('<UHeader')
    expect(header).not.toContain('nav.signIn')
    expect(header).not.toContain('/auth/login')
    expect(read('app', 'components', 'StarsBg.vue')).not.toContain('Math.random()')
    expect(read('app', 'components', 'LegalPage.vue')).toContain('timeZone: \'UTC\'')
    expect(read('app', 'layouts', 'default.vue')).toContain('<UMain')
    expect(read('app', 'components', 'AppFooter.vue')).toContain('<UFooter')

    for (const page of ['index.vue', 'pricing.vue', 'changelog.vue']) {
      expect(read('app', 'pages', page), page).toContain('useSeoMeta')
    }
    for (const page of ['privacy', 'terms', 'refund']) {
      expect(read('app', 'pages', `${page}.vue`), page).toContain(`<LegalPage slug="${page}"`)
    }
    expect(read('app', 'components', 'LegalPage.vue')).toContain('useSeoMeta')

    expect(TWITTER_CARD_PATH).toBe('/twitter-card.png')
    expect(existsSync(resolve(landingRoot, 'public', 'twitter-card.png'))).toBe(true)
    const graph = buildLandingJsonLd('https://ai-shield.my', 'https://play.ai-shield.my')['@graph']
    expect(graph.map(node => node['@type'])).toEqual(['Organization', 'WebSite', 'VideoGame'])
    const faq = buildFaqJsonLd([{ label: 'Q?', content: 'A.' }])
    expect(faq['@type']).toBe('FAQPage')
    const breadcrumb = buildBreadcrumbJsonLd('https://ai-shield.my', [{ name: 'Home', path: '/' }])
    expect(breadcrumb['@type']).toBe('BreadcrumbList')

    const robots = read('public', 'robots.txt')
    for (const bot of ['*', 'GPTBot', 'ClaudeBot', 'PerplexityBot', 'Google-Extended']) {
      expect(robots).toContain(`User-agent: ${bot}`)
    }
    const sitemap = read('public', 'sitemap.xml')
    expect(sitemap).toContain('xmlns:xhtml="http://www.w3.org/1999/xhtml"')
    expect(sitemap).toContain('hreflang="ms-MY"')
    const llms = read('public', 'llms.txt')
    expect(llms).toContain('## Defence Tools')
    expect(llms).toContain('## Campaign Structure')
  })

  it('[WEB-LAND-002] provides bilingual EN/BM privacy policy with Spec 0058 disclosures, Resend, BYOK, Vercel Analytics, and 72h PDPC breach notice', () => {
    for (const locale of ['en', 'ms']) {
      const privacy = read('content', locale, 'privacy.md')
      expect(privacy, locale).toContain('shield_player_session')
      expect(privacy, locale).toContain('shield_anon_draft')
      expect(privacy, locale).toContain('Resend')
      expect(privacy, locale).toContain('OpenAI')
      expect(privacy, locale).toContain('Anthropic')
      expect(privacy, locale).toContain('OpenRouter')
      expect(privacy, locale).toContain('Vercel')
      expect(privacy, locale).toContain('support@ai-shield.my')
      expect(privacy, locale).toMatch(/effective: \d{4}-\d{2}-\d{2}/)
      expect(privacy, locale).toContain('version:')
    }

    const enPrivacy = read('content', 'en', 'privacy.md')
    const msPrivacy = read('content', 'ms', 'privacy.md')
    expect(enPrivacy).toContain('72 hours')
    expect(enPrivacy).toContain('Personal Data Protection Commissioner')
    expect(msPrivacy).toContain('72 jam')
    expect(msPrivacy).toContain('Pesuruhjaya Perlindungan Data Peribadi')
  })

  it('[WEB-LAND-003] provides Terms of Service, statutory-minimum Refund Policy, and RFC 9116 security.txt', () => {
    const terms = read('content', 'en', 'terms.md')
    expect(terms).toContain('Terry Ong')
    expect(terms).toContain('Malaysia')
    expect(terms).toContain('USD')

    const refund = read('content', 'en', 'refund.md')
    expect(refund).toContain('Consumer Protection Act 1999')
    expect(refund).toContain('3 business days')
    expect(refund).toContain('5–10 business days')
    expect(refund).toContain('support@ai-shield.my')

    for (const page of ['terms', 'refund']) {
      expect(read('content', 'ms', `${page}.md`), page).toContain('support@ai-shield.my')
    }

    const securityTxt = read('public', '.well-known', 'security.txt')
    expect(securityTxt).toContain('Contact: mailto:security@ai-shield.my')
    expect(securityTxt).toContain('Canonical: https://ai-shield.my/.well-known/security.txt')
    expect(securityTxt).toContain('Expires:')
  })

  it('[WEB-LAND-004] renders reverse-chronological client-facing changelog entries', () => {
    const changelog = read('app', 'pages', 'changelog.vue')
    expect(changelog).toContain('UChangelogVersions')
    expect(changelog).toContain('UChangelogVersion')

    const en = readChangelog('en')
    const ms = readChangelog('ms')
    expect(en.length).toBeGreaterThanOrEqual(3)
    expect(ms.map(entry => entry.version)).toEqual(en.map(entry => entry.version))
    for (const [index, entry] of en.entries()) {
      const other = ms[index]!
      expect(entry.version.trim()).not.toBe('')
      expect(entry.date).toMatch(/^\d{4}-\d{2}-\d{2}$/)
      expect(entry.badge.trim()).not.toBe('')
      expect(entry.title.trim()).not.toBe('')
      expect(other.title.trim()).not.toBe('')
      expect(entry.body.trim()).not.toBe('')
      expect(other.body.trim()).not.toBe('')
      if (index > 0) {
        expect(entry.date <= en[index - 1]!.date).toBe(true)
      }
    }
  })

  it('[WEB-LAND-005] renders the changelog from Nuxt Content Markdown in each locale', () => {
    expect(existsSync(resolve(landingRoot, 'app', 'data', 'changelog.ts'))).toBe(false)
    const config = read('content.config.ts')
    expect(config).toMatch(/changelog_en:\s*defineCollection\(\{[\s\S]*?include: 'en\/changelog\/\*\.md'/)
    expect(config).toMatch(/changelog_ms:\s*defineCollection\(\{[\s\S]*?include: 'ms\/changelog\/\*\.md'/)
    expect(config.match(/exclude: \[\s*'(en|ms)\/changelog\/\*\*'\s*\]/g)?.length).toBe(2)

    const page = read('app', 'pages', 'changelog.vue')
    expect(page).toContain('queryCollection(locale.value === \'ms\' ? \'changelog_ms\' : \'changelog_en\')')
    expect(page).not.toContain('data/changelog')
    for (const key of ['version', 'badge', 'title', 'date', 'description']) {
      expect(page).toContain(key)
    }

    for (const lang of ['en', 'ms'] as const) {
      const entries = readChangelog(lang)
      expect(entries.map(entry => entry.version)).toEqual(['v1.2.0', 'v1.1.0', 'v1.0.0'])
      for (const entry of entries) {
        expect(entry.version).toMatch(/^v\d+\.\d+\.\d+$/)
        expect(entry.body).not.toBe('')
      }
    }
  })

  it('[WEB-ACCESS-001] configures automated axe-core WCAG 2.2 AA Playwright audit across all EN and MS landing routes', () => {
    expect(existsSync(resolve(landingRoot, 'playwright.config.ts'))).toBe(true)
    expect(existsSync(resolve(landingRoot, 'test', 'a11y.spec.ts'))).toBe(true)
    const a11y = read('test', 'a11y.spec.ts')
    expect(a11y).toContain('@axe-core/playwright')
    expect(a11y).toContain('wcag22aa')
    for (const route of [
      '/', '/pricing', '/changelog', '/privacy', '/terms', '/refund',
      '/ms', '/ms/pricing', '/ms/changelog', '/ms/privacy', '/ms/terms', '/ms/refund'
    ]) {
      expect(a11y).toContain(`'${route}'`)
    }
  })
})
