<script setup lang="ts">
import {
  DEFAULT_DESCRIPTION,
  SITE_NAME,
  TWITTER_CARD_ALT,
  TWITTER_CARD_PATH,
  buildLandingJsonLd,
  resolveSiteUrl,
  serializeJsonLd
} from '~/utils/seo'

const colorMode = useColorMode()
const head = useLocaleHead({ seo: true })
const runtimeConfig = useRuntimeConfig()

const siteUrl = computed(() => resolveSiteUrl(String(runtimeConfig.public.siteUrl)))
const playUrl = computed(() => resolveSiteUrl(String(runtimeConfig.public.playUrl)))
const color = computed(() => colorMode.value === 'dark' ? '#171717' : 'white')

useHead(() => ({
  meta: [
    { key: 'theme-color', name: 'theme-color', content: color.value }
  ],
  htmlAttrs: {
    lang: head.value.htmlAttrs?.lang || 'en'
  },
  script: [
    {
      key: 'ld-json-landing',
      type: 'application/ld+json',
      innerHTML: serializeJsonLd(buildLandingJsonLd(siteUrl.value, playUrl.value))
    }
  ]
}))

useSeoMeta({
  description: DEFAULT_DESCRIPTION,
  ogSiteName: SITE_NAME,
  ogType: 'website',
  ogImage: () => `${siteUrl.value}${TWITTER_CARD_PATH}`,
  ogImageAlt: TWITTER_CARD_ALT,
  ogImageWidth: 1200,
  ogImageHeight: 630,
  twitterCard: 'summary_large_image',
  twitterImage: () => `${siteUrl.value}${TWITTER_CARD_PATH}`,
  twitterImageAlt: TWITTER_CARD_ALT,
  colorScheme: 'dark light',
  robots: 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1'
})
</script>

<template>
  <UApp>
    <Head>
      <template
        v-for="link in head.link"
        :key="`${link.hreflang || link.rel}-${link.href}`"
      >
        <Link
          :rel="link.rel"
          :href="link.href"
          :hreflang="link.hreflang"
        />
      </template>
      <template
        v-for="meta in head.meta"
        :key="meta.id || meta.property || meta.name"
      >
        <Meta
          :id="meta.id"
          :property="meta.property"
          :content="meta.content"
        />
      </template>
    </Head>

    <NuxtRouteAnnouncer />
    <NuxtLoadingIndicator />

    <NuxtLayout>
      <NuxtPage />
    </NuxtLayout>
  </UApp>
</template>
