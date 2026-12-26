// node check.mjs BEFORE AFTER : 2 つのフォルダの見本に同じ入力を渡し、答えが同じかと、かかった時間の比を書く
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import { WASI } from 'node:wasi'

const folders = process.argv.slice(2)
const encoder = new TextEncoder()
let seed = 1
const random = n => { seed = (Math.imul(seed, 1103515245) + 12345) >>> 0; return (seed >>> 8) % n }
const many = (n, f) => Array.from({ length: n }, (_, i) => f(i))
const load = name => folders.map(d => new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path.join(d, `${name}.wasm`))), {}).exports)

function call(wasm, f, input) {
  const p = wasm.blood_alloc(input.length || 1, 16)
  new Uint8Array(wasm.memory.buffer).set(input, p)
  const r = wasm[f](p, input.length) >>> 0
  wasm.blood_free(p, input.length || 1)
  return r
}

// 短い入力。壊れた UTF-8 と壊れた JSON も混ぜる。
const words = ['a', 'the', '日本語', 'naïve', '😀', 'supercalifragilistic', 'x', '\u07ff\u0800', '', 'longer-word-than-sixteen-bytes']
const broken = b => { const c = b.slice(); if (c.length) c[random(c.length)] = random(256); return c }
const texts = many(400, () => encoder.encode(many(random(60) + 1, () => words[random(10)]).join(' ')))
const json = many(400, () => {
  const item = {
    id: random(4e9),
    name: words[random(10)] + '\n\t"\\\u0001'.slice(0, random(6)) + words[random(10)],
    tags: many(random(6), () => words[random(10)] + (random(3) ? '' : '\u001f\\')),
  }
  let s = random(2) ? JSON.stringify(item) : JSON.stringify(item, null, random(9))
  if (!random(3)) s = s.replace(/[^\x00-\x7f]/g, c => '\\u' + c.charCodeAt(0).toString(16).padStart(4, '0'))
  return random(4) ? encoder.encode(s) : broken(encoder.encode(s))
})

// 長い入力。
const english = 'The quick brown fox jumps over the lazy dog and runs away from it. '
const japanese = 'いろはにほへと ちりぬるを わかよたれそ つねならむ うゐのおくやま けふこえて '
const item = (name, tags = []) => [encoder.encode(JSON.stringify({ id: 7, name, tags }))]
const cases = [
  ['bytes', 'w_sum', '短い入力', texts],
  ['upper', 'w_upper', '短い入力', texts],
  ['map', 'w_words', '短い入力', [...texts, ...texts.map(broken)]],
  ['json', 'w_json', '短い入力', json],
  ['map', 'w_words', '英文 200 KB', [encoder.encode(english.repeat(3000))]],
  ['map', 'w_words', '和文 270 KB', [encoder.encode(japanese.repeat(2500))]],
  ['map', 'w_words', '長い 1 語', [encoder.encode('x'.repeat(200000))]],
  ['json', 'w_json', '短い文字列 8,000 個', item('x', many(8000, i => `user number ${i}`))],
  ['json', 'w_json', '英文 200 KB', item(english.repeat(3000))],
  ['json', 'w_json', '和文 110 KB', item(japanese.repeat(1000))],
  ['json', 'w_json', 'エスケープ 24,000 個', item('a "quoted"\n line '.repeat(8000))],
]

let wrong = 0
function compare(label, runs, rounds = 15) {
  const best = runs.map(() => Infinity)
  for (let k = 0; k < rounds; k++) {
    runs.forEach((f, i) => { const t = performance.now(); f(); best[i] = Math.min(best[i], performance.now() - t) })
  }
  console.log(`${(best[1] / best[0]).toFixed(2)} 倍の時間  ${label}`)
}

for (const [name, f, label, inputs] of cases) {
  const [a, b] = load(name)
  for (const input of inputs) if (call(a, f, input) !== call(b, f, input)) wrong++
  compare(`${name}: ${label}`, [a, b].map(wasm => () => { for (const input of inputs) call(wasm, f, input) }))
}
{
  const both = load('fmt')
  const numbers = [[0, 0n], [1, -1n], [9, 99n], [100, -100n], [4294967295, -(2n ** 63n)], [12345, 2n ** 63n - 1n], [7, 10n ** 16n], [7, -(10n ** 17n)]]
  for (const n of numbers) if (both[0].w_fmt(...n) !== both[1].w_fmt(...n)) wrong++
  compare('fmt: 大きい数', both.map(wasm => () => { for (let i = 0; i < 50000; i++) wasm.w_fmt(i * 7919, BigInt(i) * -123456789n) }))
}
// WASI のプログラムは、書き出したものを比べる。
const temp = fs.mkdtempSync(path.join(os.tmpdir(), 'wasm-size-'))
fs.writeFileSync(path.join(temp, 'in'), 'a\nb\n\nc'.repeat(5000))
for (const name of ['hello', 'cat']) {
  const [a, b] = folders.map((d, i) => {
    const stdin = fs.openSync(path.join(temp, 'in')), out = path.join(temp, `out${i}`), stdout = fs.openSync(out, 'w')
    const wasi = new WASI({ version: 'preview1', stdin, stdout })
    wasi.start(new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path.join(d, `${name}.wasm`))), wasi.getImportObject()))
    fs.closeSync(stdin)
    fs.closeSync(stdout)
    return fs.readFileSync(out, 'utf8')
  })
  if (!a || a !== b) wrong++
}
fs.rmSync(temp, { recursive: true })
console.log(wrong ? `答えの違い: ${wrong} 件` : '答えはすべて同じ')
process.exit(wrong ? 1 : 0)
