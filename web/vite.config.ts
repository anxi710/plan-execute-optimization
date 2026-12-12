import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import { createReadStream } from 'node:fs'
import { realpath, stat } from 'node:fs/promises'
import type { ServerResponse } from 'node:http'
import { extname, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Connect, Plugin } from 'vite'

const reviewRoots = new Map([
  ['alfworld-channels', '../experiments/alfworld-stage-delegation/runs/executor-only-v05-20261209/site'],
  ['alfworld-planners', '../experiments/alfworld-stage-delegation/runs/qwen-planner-v05-rerun-20261209/site'],
  ['alfworld-mpo', '../data/alfworld/comparison'],
  ['scienceworld', '../data/sciworld/comparison'],
])

const reviewMimeTypes = new Map([
  ['.html', 'text/html; charset=utf-8'], ['.js', 'text/javascript; charset=utf-8'],
  ['.css', 'text/css; charset=utf-8'], ['.json', 'application/json'],
  ['.jsonl', 'application/x-ndjson'], ['.svg', 'image/svg+xml'],
])

function missingReviewFile(response: ServerResponse) {
  response.statusCode = 404
  response.setHeader('Content-Type', 'text/plain; charset=utf-8')
  response.end('未找到核查页文件。可按实验说明生成本地核查页。\n')
}

const serveReview: Connect.NextHandleFunction = async (request, response, next) => {
  const pathname = request.url?.split('?', 1)[0]
  if (!pathname?.startsWith('/reviews/')) return next()
  const [, , slug, ...parts] = pathname.split('/')
  const directory = reviewRoots.get(slug)
  if (!directory || (request.method !== 'GET' && request.method !== 'HEAD')) return missingReviewFile(response)

  // Use the workspace navigation for review pages and read data from the original export.
  if (parts.length === 1 && (parts[0] === 'analysis.html' || parts[0] === 'trajectories.html')) {
    request.url = '/index.html'
    return next()
  }
  try {
    const resource = decodeURIComponent(parts.join('/'))
    if (!['baseline_results.jsonl', 'favicon.svg'].includes(resource)
        && !/^(assets|data)\//.test(resource)) {
      return missingReviewFile(response)
    }
    if (resource.split('/').some(part => part === '..' || part.includes('\\'))) return missingReviewFile(response)
    const type = reviewMimeTypes.get(extname(resource))
    if (!type) return missingReviewFile(response)
    const root = await realpath(fileURLToPath(new URL(directory, import.meta.url)))
    const path = await realpath(resolve(root, resource))
    if (!path.startsWith(root + sep)) return missingReviewFile(response)
    const file = await stat(path)
    if (!file.isFile()) return missingReviewFile(response)

    response.setHeader('Content-Type', type)
    response.setHeader('Content-Length', file.size)
    response.setHeader('X-Content-Type-Options', 'nosniff')
    if (request.method === 'HEAD') return response.end()
    createReadStream(path).on('error', error => response.destroy(error)).pipe(response)
  } catch {
    missingReviewFile(response)
  }
}

const reviewSites: Plugin = {
  name: 'local-review-sites',
  configureServer(server) { server.middlewares.use(serveReview) },
  configurePreviewServer(server) { server.middlewares.use(serveReview) },
}

export default defineConfig({
  plugins: [react(), reviewSites],
  server: { fs: { allow: [fileURLToPath(new URL('..', import.meta.url))] } },
  test: { include: ['src/**/*.test.ts', 'src/**/*.test.tsx'] },
})
