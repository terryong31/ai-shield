import { defineCollection, defineContentConfig, z } from '@nuxt/content'

// One collection per locale (Nuxt Content i18n pattern). Each legal page is a Markdown
// file with a layered summary in its front matter; the page shows the summary first.
const legalSchema = z.object({
  version: z.string(),
  effective: z.date(),
  summary: z.array(z.object({
    title: z.string(),
    description: z.string(),
    icon: z.string(),
    to: z.string()
  }))
})

// Player changelog (spec 0062): one Markdown file per version, `version` matching the file
// name. The body is the summary; Nuxt Content exposes its first paragraph as `description`.
const changelogSchema = z.object({
  version: z.string(),
  date: z.date(),
  badge: z.string()
})

export default defineContentConfig({
  collections: {
    legal_en: defineCollection({
      type: 'page',
      source: { include: 'en/**/*.md', exclude: ['en/changelog/**'], prefix: '' },
      schema: legalSchema
    }),
    changelog_en: defineCollection({
      type: 'page',
      source: { include: 'en/changelog/*.md', prefix: '/changelog' },
      schema: changelogSchema
    }),
    legal_ms: defineCollection({
      type: 'page',
      source: { include: 'ms/**/*.md', exclude: ['ms/changelog/**'], prefix: '' },
      schema: legalSchema
    }),
    changelog_ms: defineCollection({
      type: 'page',
      source: { include: 'ms/changelog/*.md', prefix: '/changelog' },
      schema: changelogSchema
    })
  }
})
