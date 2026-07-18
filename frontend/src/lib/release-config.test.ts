import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'

describe('release configuration', () => {
  it('contains A4 print rules', () => expect(readFileSync('src/index.css', 'utf8')).toMatch(/@page\s*\{\s*size:\s*A4/))
  it('rewrites direct Knowledge Base navigation to the SPA', () => {
    const config = JSON.parse(readFileSync('vercel.json', 'utf8'))
    expect(config.rewrites[0]).toEqual({ source: '/(.*)', destination: '/index.html' })
  })
  it('uses robust system font fallbacks and Unicode source text', () => {
    const css = readFileSync('src/index.css', 'utf8')
    const kb = readFileSync('src/pages/KnowledgeBasePage.tsx', 'utf8')
    expect(css).toContain('-apple-system')
    expect(kb).toContain('W/m²K')
    expect(kb).toContain('A–E')
  })
})
