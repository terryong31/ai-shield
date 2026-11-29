<script setup lang="ts">
import { buildBreadcrumbJsonLd, serializeJsonLd } from '~/utils/seo'

const { t, locale } = useI18n()
const localePath = useLocalePath()
const runtimeConfig = useRuntimeConfig()
const siteUrl = computed(() => String(runtimeConfig.public.siteUrl))

useSeoMeta({
  title: () => t('changelog.seoTitle'),
  description: () => t('changelog.seoDescription'),
  ogTitle: () => `${t('changelog.seoTitle')} | ai-shield`,
  ogDescription: () => t('changelog.seoDescription'),
  twitterTitle: () => `${t('changelog.seoTitle')} | ai-shield`,
  twitterDescription: () => t('changelog.seoDescription'),
  ogUrl: () => `${siteUrl.value}${localePath('/changelog')}`,
  robots: 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1'
})

useHead(() => ({
  script: [
    {
      key: 'ld-json-breadcrumb',
      type: 'application/ld+json',
      innerHTML: serializeJsonLd(buildBreadcrumbJsonLd(siteUrl.value, [
        { name: 'ai-shield', path: localePath('/') },
        { name: t('nav.changelog'), path: localePath('/changelog') }
      ]))
    }
  ]
}))

const { data: entries } = await useAsyncData(
  () => `changelog-${locale.value}`,
  () => queryCollection(locale.value === 'ms' ? 'changelog_ms' : 'changelog_en').all(),
  { watch: [locale] }
)

const isoDate = (value: Date | string) => new Date(value).toISOString().slice(0, 10)

// Newest first: by date, then by version when two releases share a day.
const versions = computed(() => [...(entries.value ?? [])]
  .sort((a, b) => isoDate(b.date).localeCompare(isoDate(a.date))
    || b.version.localeCompare(a.version, undefined, { numeric: true }))
  .map(entry => ({
    title: entry.title,
    description: entry.description,
    date: isoDate(entry.date),
    badge: `${entry.version} · ${entry.badge}`
  }))
)
</script>

<template>
  <UContainer>
    <UPageHeader
      :title="t('changelog.title')"
      :description="t('changelog.description')"
      class="py-[50px]"
    />

    <UPageBody>
      <UChangelogVersions>
        <UChangelogVersion
          v-for="item in versions"
          :key="item.badge"
          v-bind="item"
        />
      </UChangelogVersions>
    </UPageBody>
  </UContainer>
</template>
