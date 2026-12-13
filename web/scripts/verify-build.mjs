import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = dirname(dirname(fileURLToPath(import.meta.url)))
const docsDir = join(root, '..', 'docs')
const outDir = join(docsDir, 'app')
const indexPath = join(outDir, 'index.html')
const assetsDir = join(outDir, 'assets')
const stampPath = join(outDir, 'runtime-stamp.json')

function fail(message) {
  console.error(`verify-build: ${message}`)
  process.exit(1)
}

if (!existsSync(indexPath)) fail(`missing ${indexPath} — run npm run build in web/`)
if (!existsSync(assetsDir)) fail(`missing ${assetsDir} — run npm run build in web/`)

const html = readFileSync(indexPath, 'utf8')
if (!html.includes('/app/assets/')) {
  fail('docs/app/index.html does not reference /app/assets/ — check vite base')
}

const assets = readdirSync(assetsDir)
if (!assets.some(name => name.endsWith('.js'))) {
  fail('no JS asset in docs/app/assets — build looks incomplete')
}

/* 2026-12-12：构建戳。runtime（core / workshops / lib / token CSS）由 FastAPI 直接托管、
   不经 Vite 打包；旧 docs/app 包里的 store 归一化会和新 runtime 互相回写（AGENTS.md）。
   这里把 runtime 内容哈希写进构建产物，tests/runtime_stamp_fresh.test.js 在每次
   测试时对比：runtime 改过但没重新 build/verify → 测试失败并提示。 */
function runtimeFiles() {
  const files = [
    'core-runtime.js',
    'workshop1.js',
    'workshop2.js',
    'workshop3.js',
    'workshop4.js',
    'workshop5.js',
    'tokens.css',
    'pdf-client.css',
  ]
  const libDir = join(docsDir, 'lib')
  for (const name of readdirSync(libDir).sort()) {
    if (name.endsWith('.js')) files.push(join('lib', name))
  }
  return files.filter(file => existsSync(join(docsDir, file)))
}

const sha = buffer => createHash('sha1').update(buffer).digest('hex')
const files = {}
const combined = createHash('sha1')
for (const file of runtimeFiles()) {
  const digest = sha(readFileSync(join(docsDir, file)))
  files[file.split('\\').join('/')] = digest
  combined.update(file.split('\\').join('/') + ':' + digest + '\n')
}

writeFileSync(stampPath, JSON.stringify({
  builtAt: new Date().toISOString(),
  runtimeHash: combined.digest('hex'),
  files,
}, null, 2) + '\n')

console.log(`verify-build: OK (${assets.length} assets, runtime stamp ${relative(outDir, stampPath)})`)