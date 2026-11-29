<script setup lang="ts">
defineProps<{
  alt: string
}>()

// The promo is a short muted loop on the repository's `media` branch, served by jsDelivr rather
// than by Vercel, so the site deploy stays small. The server renders the same-origin still image;
// the video replaces it only after hydration and only when motion is allowed, so the first paint
// never waits on the video and reduced-motion visitors never download it.
const { t } = useI18n()
const runtimeConfig = useRuntimeConfig()
const sources = computed(() => runtimeConfig.public.promoVideo as { webm: string, mp4: string })
const STATIC_PREVIEW = '/images/board.webp'

const mounted = ref(false)
const paused = ref(false)
const showVideo = computed(() => mounted.value && !paused.value)

onMounted(() => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    paused.value = true
  }
  mounted.value = true
})
</script>

<template>
  <div class="relative">
    <UPageCard
      variant="subtle"
      class="rounded-2xl"
    >
      <div class="relative">
        <video
          v-if="showVideo"
          :poster="STATIC_PREVIEW"
          :aria-label="alt"
          width="1440"
          height="810"
          autoplay
          muted
          loop
          playsinline
          disablepictureinpicture
          disableremoteplayback
          class="rounded-xl aspect-video w-full bg-muted object-cover"
        >
          <source
            :src="sources.webm"
            type="video/webm; codecs=av01.0.05M.08"
          >
          <source
            :src="sources.mp4"
            type="video/mp4"
          >
        </video>
        <picture v-else>
          <img
            :src="STATIC_PREVIEW"
            :alt="alt"
            width="1440"
            height="810"
            fetchpriority="high"
            class="rounded-xl aspect-video w-full bg-muted"
          >
        </picture>

        <UButton
          size="xs"
          color="neutral"
          variant="solid"
          :icon="paused ? 'i-lucide-play' : 'i-lucide-pause'"
          :aria-pressed="paused"
          :aria-label="paused ? t('nav.playAnimation') : t('nav.pauseAnimation')"
          class="absolute bottom-3 right-3 shadow-sm"
          @click="paused = !paused"
        />
      </div>
    </UPageCard>
  </div>
</template>
