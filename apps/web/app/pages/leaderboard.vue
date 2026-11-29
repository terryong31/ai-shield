<!-- The difficulty leaderboard (spec 0063). Load and refresh rules come from specs 0028 and 0044. -->
<script setup lang="ts">
import type { TableColumn, ToggleGroupItem } from '@nuxt/ui'
import type { DifficultyLeaderboardEntry } from '~/types/api'
import { leaderboardRows, type LeaderboardRow } from '~/utils/leaderboard'
import { buildPageSeo } from '~/utils/seo'

const runtimeConfig = useRuntimeConfig()
useSeoMeta(buildPageSeo({
  title: 'Leaderboard',
  description: 'See the top ai-shield players on the Easy, Medium and Hard campaigns, and your own rank.',
  path: '/leaderboard',
  siteUrl: runtimeConfig.public.siteUrl
}))

const goBack = useGoBack()

const {
  difficultyLeaderboards,
  myRanks,
  hasLoaded,
  loading: loadingScores,
  selectedDifficulty: selectedLeaderboardDifficulty,
  refreshScores,
  refreshMyRank,
  prefetchScores,
  startPolling,
  stopPolling
} = useLeaderboard()

const { session, isLoggedIn, refreshSession, continueAnonymously } = usePlayerAuth()

const ensureSession = async () => {
  await refreshSession()
  if (!session.value.authenticated) {
    await continueAnonymously()
  }
}

onServerPrefetch(() => prefetchScores())

watch(() => isLoggedIn.value && session.value.player_name, (player) => {
  if (player) void refreshMyRank(selectedLeaderboardDifficulty.value)
})

onMounted(async () => {
  await Promise.all([
    refreshScores({ background: hasLoaded.value }),
    ensureSession()
  ])
  startPolling()
})

watch(hasLoaded, (loaded) => {
  if (loaded && !session.value.authenticated) {
    void ensureSession()
  }
})

onBeforeUnmount(() => {
  stopPolling()
})

const leaderboardToggleItems: ToggleGroupItem[] = (['Easy', 'Medium', 'Hard'] as const).map(
  difficulty => ({ label: difficulty, value: difficulty })
)

// Reka's single toggle group emits an empty value when the active item is clicked again; keep a selection.
const leaderboardToggle = computed({
  get: () => selectedLeaderboardDifficulty.value,
  set: (value: unknown) => {
    if (value === 'Easy' || value === 'Medium' || value === 'Hard') selectedLeaderboardDifficulty.value = value
  }
})

const filteredScores = computed<DifficultyLeaderboardEntry[]>(() =>
  difficultyLeaderboards.value[selectedLeaderboardDifficulty.value] ?? []
)

const activeMyRank = computed(() => myRanks.value[selectedLeaderboardDifficulty.value] ?? null)

const boardRows = computed(() => leaderboardRows(filteredScores.value, activeMyRank.value, session.value))

// Sticky keeps the row on the bottom edge until its own place in the list scrolls into view.
const OWN_ROW_CLASS = 'sticky bottom-0 z-1 bg-inverted [&>td]:py-2.5'

const leaderboardTableMeta = {
  class: {
    tr: (row: { original: LeaderboardRow }) => row.original.own ? OWN_ROW_CLASS : ''
  }
}

const scoreColumns: TableColumn<LeaderboardRow>[] = [
  { id: 'rank', header: 'Rank', meta: { class: { th: 'w-16 pr-0', td: 'w-16 pr-0' } } },
  { accessorKey: 'player_name', header: 'Player' },
  { accessorKey: 'total_score', header: 'Total Score', meta: { class: { th: 'text-right', td: 'text-right' } } }
]
</script>

<template>
  <main class="h-full overflow-y-auto">
    <div class="mx-auto flex min-h-full w-full max-w-2xl flex-col justify-center gap-4 px-4 py-6 sm:p-8">
      <div class="flex items-center gap-3">
        <UButton
          label="Back"
          icon="i-lucide-arrow-left"
          color="neutral"
          variant="link"
          size="xl"
          class="px-0 text-base"
          @click="goBack('/')"
        />
        <h1 class="text-base font-bold uppercase tracking-wider text-highlighted">
          Leaderboard
        </h1>
      </div>

      <UToggleGroup
        v-model="leaderboardToggle"
        :items="leaderboardToggleItems"
        attached
        variant="outline"
        active-variant="solid"
        active-color="neutral"
        size="sm"
        class="self-start"
      />

      <div class="overflow-hidden rounded-lg border border-default bg-default shadow-sm">
        <UTable
          class="max-h-96"
          sticky="header"
          :data="boardRows"
          :columns="scoreColumns"
          :meta="leaderboardTableMeta"
          :loading="loadingScores && !hasLoaded"
          :empty="hasLoaded ? 'No scores yet' : 'Loading...'"
          loading-color="neutral"
          loading-animation="carousel"
        >
          <template #loading>
            <span class="text-sm text-muted">Loading...</span>
          </template>

          <template #rank-cell="{ row }">
            <span
              class="text-sm tabular-nums"
              :class="row.original.own ? 'text-inverted' : 'text-muted'"
            >
              {{ row.original.rankLabel }}
            </span>
          </template>

          <template #player_name-cell="{ row }">
            <span
              class="text-sm"
              :class="row.original.own ? 'text-inverted' : 'text-highlighted'"
            >
              {{ row.original.player_name }}
            </span>
          </template>

          <template #total_score-cell="{ row }">
            <span
              class="text-sm font-semibold tabular-nums"
              :class="row.original.own ? 'text-inverted' : 'text-highlighted'"
            >
              {{ row.original.total_score }}
            </span>
          </template>
        </UTable>
      </div>
    </div>
  </main>
</template>
