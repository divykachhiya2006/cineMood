// Run from frontend after publishing a catalog snapshot:
// node --experimental-sqlite scripts/export-background-posters.mjs [path-to-cinemood.sqlite3]
// Only TMDB poster paths ship with the UI. The database and images stay out of Git.
import { writeFileSync } from 'node:fs'
import { argv } from 'node:process'
import { DatabaseSync } from 'node:sqlite'
import { URL } from 'node:url'

const db = new DatabaseSync(argv[2] ?? '../backend/data/cinemood.sqlite3', {
  readOnly: true,
})
const paths = new Set()
try {
  const movies = db.prepare(`
    SELECT poster FROM titles
    WHERE media_type = 'movie' AND adult = 0 AND votes >= 5000
      AND rating BETWEEN 0 AND 10 AND poster IS NOT NULL
    ORDER BY rating DESC, votes DESC, source_id
  `)
  for (const { poster } of movies.iterate()) {
    if (/^\/[a-zA-Z0-9_-]+\.(jpg|jpeg|png|webp)$/i.test(poster))
      paths.add(poster)
    if (paths.size === 40) break
  }
} finally {
  db.close()
}
if (paths.size !== 40) {
  throw new Error(
    'Expected 40 distinct catalog posters. Keeping the previous selection.',
  )
}
const destination = new URL(
  '../src/components/background/catalogPosters.json',
  import.meta.url,
)
writeFileSync(destination, JSON.stringify([...paths], null, 2) + '\n')
