// GitHub Pages has no rewrites: serve index.html for unknown paths via 404.html, and disable Jekyll.
import { copyFileSync, writeFileSync, existsSync } from 'node:fs'
if (existsSync('dist/index.html')) {
  copyFileSync('dist/index.html', 'dist/404.html')
  writeFileSync('dist/.nojekyll', '')
}
