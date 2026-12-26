// 同じ関数を、wasm_bind と wasm-bindgen のそれぞれの橋渡しで呼ぶ時間。交互に測り、速いほうから 1/4 の平均を取る。
import { readFileSync, statSync } from 'node:fs'
import * as blood from './blood/side.js'
import * as rust from './rust/side.js'

blood.initSync({ source: readFileSync('blood/side.wasm') })
rust.initSync({ module: readFileSync('rust/side_bg.wasm') })
const long = 'banana '.repeat(1500), wide = 'バナナ'.repeat(500), xs = new Float64Array(1000).fill(1.5), short = new Float64Array(8).fill(1)
const scenes = {
  'a call with two numbers': m => i => m.add(i, 1),
  'a string of 6 letters each way': m => i => m.greet('banana'),
  'a string of 10,500 letters in': m => i => m.count(long),
  'a string of 1,500 kana in': m => i => m.count(wide),
  '8 floats in': m => i => m.sum(short),
  '1,000 floats in': m => i => m.sum(xs),
  '1,000 integers out': m => i => m.squares(1000),
  'a method of an object': m => { const c = new m.Counter(0); return i => c.add(1) },
  'an object made and freed': m => i => new m.Counter(i).free(),
  '100 calls of a JavaScript function': m => i => m.each(100, x => x + 1),
  'a failure caught in JavaScript': m => i => { try { return m.root(-1) } catch { return 0 } },
  'a word looked up in a map': m => { const w = new m.Words(); for (let i = 0; i < 1000; i++) w.push(`word${i}`); return i => w.get('word500') },
}
const once = (f, n) => { const t = performance.now(); for (let i = 0; i < n; i++) f(i); return (performance.now() - t) * 1e6 / n }
const report = { size: Object.fromEntries([['blood', 'blood/side.wasm', 'blood/side.js'], ['rust', 'rust/side_bg.wasm', 'rust/side.js']].map(([k, w, j]) => [k, [statSync(w).size, statSync(j).size]])), scenes: {} }
for (const [name, make] of Object.entries(scenes)) {
  const sides = [make(blood), make(rust)], times = [[], []]
  let n = 100
  while (once(sides[0], n) * n < 2e6) n *= 2
  for (let round = 0; round < 60; round++) sides.forEach((f, k) => times[k].push(once(f, n)))
  report.scenes[name] = times.map(t => { t.sort((a, b) => a - b); return t.slice(0, 15).reduce((a, b) => a + b) / 15 })
}
console.log(JSON.stringify(report))
