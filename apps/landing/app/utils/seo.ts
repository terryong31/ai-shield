export const SITE_NAME = 'ai-shield'
export const SITE_URL_DEFAULT = 'https://ai-shield.my'
export const PLAY_URL_DEFAULT = 'https://play.ai-shield.my'
export const TWITTER_CARD_PATH = '/twitter-card.png'
export const TWITTER_CARD_ALT = 'ai-shield defence board with wired checks that block prompt injections'
export const DEFAULT_DESCRIPTION = 'Wire layered security checks on an interactive node board to protect AI agents from prompt injection waves, jailbreaks, secret leaks, and tool hijacking.'

export function resolveSiteUrl(siteUrl?: string): string {
  const trimmed = (siteUrl || SITE_URL_DEFAULT).trim().replace(/\/+$/, '')
  return trimmed || SITE_URL_DEFAULT
}

export function buildLandingJsonLd(siteUrl?: string, playUrl?: string) {
  const base = resolveSiteUrl(siteUrl)
  const play = resolveSiteUrl(playUrl || PLAY_URL_DEFAULT)
  const imageUrl = `${base}${TWITTER_CARD_PATH}`

  return {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'Organization',
        '@id': `${base}/#organization`,
        'name': SITE_NAME,
        'url': `${base}/`,
        'logo': `${base}/favicon.svg`,
        'email': 'support@ai-shield.my',
        'contactPoint': {
          '@type': 'ContactPoint',
          'contactType': 'customer support',
          'email': 'support@ai-shield.my',
          'availableLanguage': ['English', 'Malay']
        }
      },
      {
        '@type': 'WebSite',
        '@id': `${base}/#website`,
        'name': SITE_NAME,
        'url': `${base}/`,
        'description': DEFAULT_DESCRIPTION,
        'inLanguage': ['en-MY', 'ms-MY'],
        'publisher': {
          '@id': `${base}/#organization`
        }
      },
      {
        '@type': 'VideoGame',
        '@id': `${base}/#game`,
        'name': SITE_NAME,
        'description': DEFAULT_DESCRIPTION,
        'url': `${play}/`,
        'mainEntityOfPage': `${base}/`,
        'image': imageUrl,
        'applicationCategory': 'GameApplication',
        'genre': ['Security Simulation', 'Puzzle', 'Strategy'],
        'operatingSystem': 'Web Browser',
        'inLanguage': ['en', 'ms'],
        'publisher': {
          '@id': `${base}/#organization`
        },
        'offers': [
          {
            '@type': 'Offer',
            'name': 'Free Tier',
            'price': '0',
            'priceCurrency': 'USD',
            'availability': 'https://schema.org/InStock',
            'url': `${play}/`
          },
          {
            '@type': 'Offer',
            'name': '30-Day Pass',
            'price': '5',
            'priceCurrency': 'USD',
            'availability': 'https://schema.org/InStock',
            'url': `${play}/plans`
          }
        ]
      }
    ]
  }
}

export function buildFaqJsonLd(items: ReadonlyArray<{ label: string, content: string }>) {
  return {
    '@context': 'https://schema.org',
    '@type': 'FAQPage',
    'mainEntity': items.map(item => ({
      '@type': 'Question',
      'name': item.label,
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': item.content
      }
    }))
  }
}

export function buildBreadcrumbJsonLd(
  siteUrl: string,
  items: ReadonlyArray<{ name: string, path: string }>
) {
  const base = resolveSiteUrl(siteUrl)
  return {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    'itemListElement': items.map((item, index) => ({
      '@type': 'ListItem',
      'position': index + 1,
      'name': item.name,
      'item': item.path === '/' ? `${base}/` : `${base}${item.path}`
    }))
  }
}

/** JSON for a `<script type="application/ld+json">` that no value can close (spec 0053). */
export function serializeJsonLd(value: unknown): string {
  return JSON.stringify(value).replace(/</g, '\\u003c')
}
