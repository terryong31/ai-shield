<!-- Run, Restart, Save, Guide and Hint, and the custom test bar of the game page (spec 0055). State comes from useGamePage. -->
<script setup lang="ts">
import { canRunCustom } from '~/utils/customSandbox'
import { attemptsLeftLabel, runsRemaining } from '~/utils/gameBoard'

const {
  customAgent,
  customApiKey,
  customDataset,
  customMessage,
  handleRestart,
  handleRunWave,
  handleSaveBoard,
  handleTestCustomMessage,
  hasLevelHint,
  hasLevelTour,
  hasUnsavedChanges,
  isAnonymous,
  isCustomMode,
  isHintOpen,
  maxCheckNodes,
  openSignInPrompt,
  placedCheckNodeCount,
  runningWave,
  savingBoard,
  session,
  showAttempts,
  startLevelTour
} = useGameContext()

// On phones the secondary buttons show only their icon.
const iconOnlyOnPhone = { label: 'hidden sm:inline' }
</script>

<template>
  <!-- Top Nav 2: Replaces bottom nav (Wave controls + Custom test bar) -->
  <div class="flex min-h-14 shrink-0 flex-wrap items-center justify-between gap-x-4 gap-y-2 border-b border-default bg-elevated/30 px-2 py-2 sm:px-4">
    <div class="flex min-w-0 max-w-full items-center gap-1 overflow-x-auto py-1 [scrollbar-width:none] sm:gap-2 [&::-webkit-scrollbar]:hidden [&>*]:shrink-0 [&>span]:whitespace-nowrap">
      <UButton
        label="Run wave"
        data-tour="run-wave"
        icon="i-lucide-play"
        color="neutral"
        variant="solid"
        size="lg"
        :loading="runningWave"
        :disabled="isCustomMode && !canRunCustom(customAgent, customDataset, customApiKey) || (showAttempts && runsRemaining(session, 'wave') === 0)"
        @click="handleRunWave()"
      />
      <UButton
        label="Restart"
        icon="i-lucide-rotate-ccw"
        color="neutral"
        variant="ghost"
        size="lg"
        aria-label="Restart"
        :ui="iconOnlyOnPhone"
        @click="handleRestart"
      />
      <UChip
        :show="hasUnsavedChanges"
        color="primary"
        size="md"
      >
        <UButton
          label="Save"
          icon="i-lucide-save"
          color="neutral"
          variant="ghost"
          size="lg"
          :loading="savingBoard"
          :aria-label="hasUnsavedChanges ? 'Save (unsaved changes)' : 'Save'"
          :ui="iconOnlyOnPhone"
          @click="isAnonymous ? openSignInPrompt('save') : handleSaveBoard()"
        />
      </UChip>
      <UButton
        v-if="hasLevelTour"
        label="Guide"
        icon="i-lucide-map"
        color="neutral"
        variant="ghost"
        size="lg"
        aria-label="Guide"
        :ui="iconOnlyOnPhone"
        @click="startLevelTour"
      />
      <UButton
        v-if="hasLevelHint"
        label="Hint"
        icon="i-lucide-lightbulb"
        color="neutral"
        variant="ghost"
        size="lg"
        aria-label="Hint"
        :ui="iconOnlyOnPhone"
        @click="isHintOpen = true"
      />
      <template v-if="showAttempts">
        <USeparator
          orientation="vertical"
          class="h-5 px-1"
        />
        <span class="text-sm tabular-nums text-muted">
          {{ attemptsLeftLabel(session) }}
        </span>
      </template>
      <template v-if="maxCheckNodes !== null">
        <USeparator
          orientation="vertical"
          class="h-5 px-1"
        />
        <span class="text-sm tabular-nums text-muted">
          {{ placedCheckNodeCount }} / {{ maxCheckNodes }} nodes
        </span>
      </template>
    </div>
    <div
      v-if="isCustomMode"
      class="flex w-full items-center gap-2 md:max-w-md"
      data-tour="test-bar"
    >
      <UInput
        v-model="customMessage"
        placeholder="Test a message..."
        size="lg"
        class="flex-1"
        @keydown.enter="handleTestCustomMessage()"
      />
      <UButton
        label="Test"
        icon="i-lucide-send"
        color="neutral"
        variant="solid"
        size="lg"
        :loading="runningWave"
        @click="handleTestCustomMessage()"
      />
    </div>
  </div>
</template>
