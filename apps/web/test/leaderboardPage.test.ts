import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const WEB_DIR = join(import.meta.dirname, '..')
const APP_DIR = join(WEB_DIR, 'app')
const LEADERBOARD_PAGE = join(APP_DIR, 'pages', 'leaderboard.vue')
const readApp = (...parts: string[]) => readFileSync(join(APP_DIR, ...parts), 'utf-8')
const readLeaderboardPage = () => (existsSync(LEADERBOARD_PAGE) ? readFileSync(LEADERBOARD_PAGE, 'utf-8') : '')
const readPublic = (file: string) => readFileSync(join(WEB_DIR, 'public', file), 'utf-8')

const menuBackdrop = (page: string) => {
  const start = page.indexOf('data-menu-backdrop')
  if (start < 0) return ''
  const open = page.lastIndexOf('<div', start)
  return page.slice(open, page.indexOf('<!-- /menu-backdrop -->', start))
}

const driftSeconds = (css: string) => Number(css.match(/\.menu-backdrop-drift\s*\{[^}]*animation:\s*menu-backdrop-drift\s+(\d+(?:\.\d+)?)s/)?.[1] ?? 0)

describe('leaderboard page (spec 0063)', () => {
  it('[WEB-LPAGE-001] shows Back, the heading, the difficulty toggle and the table on /leaderboard', () => {
    expect(existsSync(LEADERBOARD_PAGE)).toBe(true)
    const page = readLeaderboardPage()
    expect(page).toMatch(/label="Back"[\s\S]*?@click="goBack\('\/'\)"/)
    expect(page).toMatch(/<h1[^>]*>\s*Leaderboard\s*<\/h1>/)
    expect(page).toMatch(/<UToggleGroup[\s\S]*?:items="leaderboardToggleItems"/)
    expect(page).toContain('<UTable')
    expect(page).toMatch(/buildPageSeo\(\{\s*title: 'Leaderboard'/)
  })

  it('[WEB-LPAGE-002] links every player to /leaderboard from a main menu that has no table', () => {
    const index = readApp('pages', 'index.vue')
    const link = index.match(/<UButton\s+([^>]*?)to="\/leaderboard"([^>]*?)\/>/)
    expect(link).not.toBeNull()
    expect(`${link?.[1]}${link?.[2]}`).toContain('label="Leaderboard"')
    expect(`${link?.[1]}${link?.[2]}`).not.toContain('v-if')
    expect(index).not.toContain('<UTable')
    expect(index).not.toContain('useLeaderboard')
  })

  it('[WEB-LPAGE-003] loads, polls and refreshes the leaderboard on the new page', () => {
    const page = readLeaderboardPage()
    expect(page).toContain('useLeaderboard()')
    expect(page).toMatch(/onServerPrefetch\([\s\S]*?prefetchScores\(\)/)
    expect(page).toMatch(/onMounted\([\s\S]*?startPolling\(\)/)
    expect(page).toMatch(/onBeforeUnmount\([\s\S]*?stopPolling\(\)/)
    expect(readApp('pages', 'index.vue')).not.toMatch(/prefetchScores|startPolling|refreshMyRank/)
  })

  it('[WEB-LPAGE-004] fills the desktop right panel with a decorative CSS-only animated background', () => {
    const index = readApp('pages', 'index.vue')
    const backdrop = menuBackdrop(index)
    expect(backdrop).toContain('aria-hidden="true"')
    expect(backdrop).toContain('menu-backdrop-drift')
    expect(backdrop).not.toMatch(/<U[A-Z]|<a\b|<button|<NuxtLink|tabindex|\{\{/)
    expect(index).not.toMatch(/requestAnimationFrame|<canvas/)
    expect(driftSeconds(readApp('assets', 'css', 'main.css'))).toBeGreaterThanOrEqual(20)
  })

  it('[WEB-LPAGE-005] stops the background when the player asks for reduced motion', () => {
    const css = readApp('assets', 'css', 'main.css')
    expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\)\s*\{[^}]*\.menu-backdrop-drift\s*\{[^}]*animation:\s*none/)
  })

  it('[WEB-LPAGE-006] shows only the centred menu below lg, with no page scroll', () => {
    const index = readApp('pages', 'index.vue')
    const backdrop = menuBackdrop(index)
    const backdropClass = backdrop.match(/class="([^"]*)"/)?.[1] ?? ''
    expect(backdropClass.split(' ')).toEqual(expect.arrayContaining(['hidden', 'lg:block']))
    const mainClass = index.match(/<main class="([^"]*)"/)?.[1] ?? ''
    expect(mainClass.split(' ')).toContain('overflow-hidden')
    expect(mainClass).not.toContain('overflow-y-auto')
  })

  it('[WEB-LPAGE-007] lists /leaderboard for search engines and agents', () => {
    expect(readPublic('sitemap.xml')).toContain('<loc>https://play.ai-shield.my/leaderboard</loc>')
    expect(readPublic('llms.txt')).toContain('(https://play.ai-shield.my/leaderboard)')
    expect(readApp('app.vue')).toMatch(/INDEXABLE_PATHS = new Set\(\[[^\]]*'\/leaderboard'/)
    expect(readLeaderboardPage()).not.toMatch(/noindex/)
  })
})
