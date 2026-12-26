import { test } from 'node:test'
import { deepStrictEqual as same, strictEqual as is, throws, ok } from 'node:assert'
import { readFileSync } from 'node:fs'
import init, * as demo from './glue/demo.js'

const { Counter, Even, Point, Shade, BloodError, BloodTrap } = demo
const lines = []
const files = { a: 'いろは', b: '' }
await init({ services: { Page: {
  log(line) { lines.push(line) },
  now: () => 1.5,
  read(path) { if (!(path in files)) throw new RangeError(`no ${path}`); return files[path] },
  draw(points, color) { lines.push([points, color]); return 'Dark' },
  sizeOf: name => { if (name === 'b') throw 'plain text'; return [2, 3] },
} } })
const failure = (type, value) => e => { ok(BloodError.is(e, type), String(e)); same(e.value, value); return true }

test('定数', () => { is(demo.MOST, 1000); is(demo.TITLE, "It's a demo") })

test('文字列', () => {
  is(demo.greet('世界'), 'Hello, 世界!')
  is(demo.greet('a', 2, '?'), 'Hello, a? Hello, a?')
  is(demo.greet('a', undefined, '.'), 'Hello, a.')
  for (const s of ['', 'a', 'x'.repeat(23), 'x'.repeat(24), 'x'.repeat(47), 'x'.repeat(48), 'é', '\ufeffbom', '😀'.repeat(9), 'a\0b', 'あ'.repeat(40000)]) is(demo.echo(s), s)
  is(demo.echo('\ud800'), '\ufffd')
  is(demo.length('x'.repeat(5e6)), 5e6)
  throws(() => demo.echo(3), { name: 'TypeError', message: 'expected a string, got 3' })
})

test('数', () => {
  same(demo.numbers(255, -128, 65535, -32768, 4294967295, -2147483648, 1.5, -1e300), [255, -128, 65535, -32768, 4294967295, -2147483648, 1.5, -1e300])
  is(demo.next(4294967294), 4294967295)
  is(demo.negate(5), -5); is(demo.not(true), false); is(demo.not(false), true); is(demo.half(3), 1.5)
  is(demo.wide(5, -7), -2)
  is(demo.wideInside(-9007199254740991), -9007199254740991); is(demo.wideInside(-1), -1); is(demo.wideInside(4294967296), 4294967296); is(demo.wideInside(), undefined)
  throws(() => demo.tooWide(), RangeError)
  throws(() => demo.wide(2 ** 53, 0), TypeError)
  for (const bad of [-1, 1.5, NaN, 4294967296, '1', undefined, 1n]) throws(() => demo.next(bad), TypeError)
  throws(() => demo.numbers(256, 0, 0, 0, 0, 0, 0, 0), /expected a whole number from 0 to 255, got 256/)
  is(demo.exact(2n ** 63n, 2n ** 62n), 2n ** 63n + 2n ** 62n)
  same(demo.exactInside(2n ** 64n - 1n), [2n ** 64n - 2n, -(2n ** 63n)])
  throws(() => demo.exact(1, 1n), TypeError)
})

test('リスト', () => {
  is(demo.sum([1, 2, 3.5]), 6.5); is(demo.sum(new Float64Array([1, 2])), 3); is(demo.sum([]), 0)
  is(demo.sum(new Float64Array(100000).fill(1)), 100000)
  const typed = new Float64Array([1, 2]), plain = [1, 2]
  demo.scale(typed); demo.scale(plain, 3)
  same([...typed, ...plain], [2, 4, 3, 6])
  same(demo.squares(4), new Uint32Array([0, 1, 4, 9])); same(demo.squares(0), new Uint32Array())
  same(demo.bytes(new Uint8Array([0, 1])), new Uint8Array([255, 254]))
  same(demo.longs([1, -2, 9007199254740991, -4294967296]), new Float64Array([-1, 2, -9007199254740991, 4294967296]))
  throws(() => demo.longs([1n]), TypeError); throws(() => demo.longs([0.5]), TypeError)
  const wide = [1, 4294967295], held = new Float64Array([3]); demo.double(wide); demo.double(held); same([...wide, ...held], [2, 8589934590, 6])
  // 呼んでいる間に memory が伸びて、前の見え方が使えなくなる長さ。
  for (const n of [1, 1000000, 4000000]) is(demo.ramp(n).at(-1), n - 1)
  same(demo.powers(33, [1, 3]), new Float64Array([2 ** 33, 3 * 2 ** 33])); is(demo.powers(1), undefined); throws(() => demo.powers(53, [1]), RangeError)
  same(demo.exactLongs([1n, -(2n ** 62n)]), new BigInt64Array([-1n, 2n ** 62n]))
  is(demo.dot([1, 2, 3], new Float32Array([4, 5, 6])), 32)
  same(demo.turn([1, 2]), new Float32Array([-2, 1]))
  throws(() => demo.dot([1, 2], [1, 2, 3]), /expected 3 items, got 2/)
  same(demo.flags([true, false]), [true, false])
  same(demo.split('a,,b', ','), ['a', '', 'b'])
  same(demo.widths([[1, 2, 3], []]), [new Uint16Array([3]), new Uint16Array([0])])
  throws(() => demo.sum('123'), TypeError); throws(() => demo.split.call(null, 'a'), TypeError)
})

test('文字と JSON', () => {
  is(demo.upper('a'), 'A'); is(demo.upper('😀'), '😀')
  is(demo.first('😀b'), '😀'); is(demo.first(''), undefined); same(demo.letters('a😀'), ['a', '😀'])
  for (const bad of ['', 'ab', '\ud800', 97, undefined]) throws(() => demo.upper(bad), /expected one character/)
  same(demo.keys({ b: 1, a: [] }), ['b', 'a']); same(demo.keys(null), [])
  for (const v of [null, true, 1.5, 'い"', [1, [2]], { a: { b: [null] }, c: '' }]) same(demo.sameJson(v), v)
  throws(() => demo.sameJson(undefined), TypeError)
})

test('無いことがある値', () => {
  is(demo.maybeNot(true), false); is(demo.maybeNot(false), true); is(demo.maybeNot(), undefined); is(demo.maybeNot(null), undefined)
  is(demo.maybeNext(0), undefined); is(demo.maybeNext(1), 0); is(demo.maybeNext(), -1)
  throws(() => demo.maybeNext(-1), TypeError)
  is(demo.maybeOther('Light'), 'Dark'); is(demo.maybeOther('Dark'), 'Light'); is(demo.maybeOther(), undefined)
  is(demo.firstWord(['a', 'b']), 'a'); is(demo.firstWord([]), undefined); same(demo.halves('abcdef'), ['abc', 'def'])
})

test('組み合わせ', () => {
  is(demo.find('hello', 'l'), 2); is(demo.find('hello', 'z'), undefined)
  same(demo.count(['a', 'b', 'a']), new Map([['a', 2], ['b', 1]]))
  is(demo.total(new Map([['a', 1.5], ['b', 2]]), new Set(['a', 'c'])), 1.5)
  same(demo.distinct([3, 1, 3]), new Set([3, 1]))
  same(Point.middle({ x: 0, label: 'm' }, { x: 2, yAxis: 1.5 }), { x: 1, yAxis: 1, label: 'm' })
  same(Point.middle({ x: 0, label: null }, { x: 2 }), { x: 1, yAxis: 0.5, label: undefined })
  is(Shade.other('Light'), 'Dark')
  throws(() => Shade.other('Grey'), /expected one of Light, Dark, got "Grey"/)
  const circle = { tag: 'Circle', center: { x: 1 }, r: 2 }
  is(demo.area(circle), 12)
  is(demo.area({ tag: 'Path', values: [[{ x: 1 }, { x: 2 }], true] }), 2)
  is(demo.area({ tag: 'Group', parts: [circle, { tag: 'Empty' }, circle] }), 24)
  let deep = demo.wrap(circle, 3)
  for (let i = 0; i < 3; i++) { is(deep.tag, 'Group'); same(deep.parts[1], { tag: 'Empty' }); deep = deep.parts[0] }
  same(deep, { tag: 'Circle', center: { x: 1, yAxis: 0.5, label: undefined }, r: 2 })
  throws(() => demo.area({ tag: 'Square' }), /a tag of Figure/); throws(() => demo.area(null), TypeError)
  throws(() => Point.middle({ x: 0 }, { y: 1 }), /expected a number, got undefined/)
  same(Point.middle({ x: 0 }, { x: 2 }), { x: 1, yAxis: 0.5, label: undefined })
})

test('失敗', () => {
  is(demo.root(9), 3)
  throws(() => demo.root(-1), failure('Problem', { tag: 'Negative', value: -1 }))
  throws(() => demo.root(1e7), { name: 'BloodError', message: 'Problem.TooBig' })
  is(demo.lookUp('it'), 'found')
  throws(() => demo.lookUp('x'), failure('Missing', { name: 'x' }))
  throws(() => demo.lookUp('big'), failure('Problem', { tag: 'TooBig' }))
  throws(() => demo.lookUp('none'), failure('NotFound', {}))
  ok(!BloodError.is(new Error('x')))
})

test('Blood の停止', () => {
  for (let i = 0; i < 3; i++) {
    throws(() => demo.at([1], 1), e => { ok(e instanceof BloodTrap); is(e.kind, 'bounds_check'); is(e.message, 'Blood stopped: bounds check'); ok(e.cause instanceof WebAssembly.RuntimeError); return true })
    is(demo.at([1, 5], 1), 5)
  }
})

test('オブジェクト', () => {
  const c = new Counter(5), d = new Counter()
  is(c.add(3), 8); is(d.value(), 0)
  same(c.log(), new Float64Array([3]))
  throws(() => c.add(1001), failure('Problem', { tag: 'TooBig' }))
  is(c.value(), 8)
  ok(c.same(c)); ok(!c.same(d)); is(demo.totalOf(c, d), 8); is(demo.totalOf(c, c), 16)
  d.add(1); c.absorb(d)
  is(c.value(), 9)
  throws(() => d.value(), /this Counter was freed or given away/)
  throws(() => c.absorb(c), /in use/); is(c.value(), 9)
  c.twice(x => x * 2); is(c.value(), 36)
  const parts = c.split()
  same(parts.map(p => p.value()), [3])
  ok(parts[0] instanceof Counter)
  throws(() => c.value(), /given away/)
  is(Counter.of(''), undefined); is(Counter.of('abc').value(), 3)
  is(Counter.parse('ab').value(), 2); throws(() => Counter.parse(''), failure('Missing', { name: 'text' }))
  throws(() => Counter.prototype.value.call({ $: 0 }), TypeError); throws(() => new Counter().same(new Even(2)), /expected a Counter, got Even/)
  is(new Even(6).half(), 3); throws(() => new Even(3), failure('Problem', { tag: 'Negative', value: 3 }))
  const e = new Even(4); e.free(); e.free(); throws(() => e.half(), /freed/)
  if (Symbol.dispose) { const f = new Even(4); f[Symbol.dispose](); throws(() => f.half(), /freed/) }
})

test('変えるメソッドのある型と、印を付けた型もオブジェクト', () => {
  const d = new demo.Dice(3)
  same([d.step(), d.step(), d.rolls()], [15, 75, 2])
  is(new demo.Board(4).size(), 4)
})

test('接着コードと同じ名前', () => {
  is(demo.open(1), 2); is(demo.free0(), 'free'); is(demo.text('a'), 'a'); same(demo.result(['a']), ['a']); same(demo.refuse(3), new Uint32Array([3]))
})

test('使っている最中のオブジェクト', () => {
  const c = new Counter(1)
  let seen
  c.twice(x => { try { c.value() } catch (e) { seen = e } return x + 1 })
  ok(/in use/.test(seen)); is(c.value(), 3)
  c.twice(x => { try { c.free() } catch (e) { seen = e } const d = new Counter(10); d.twice(y => y + x); return d.value() })
  is(c.value(), 42)
})

test('関数を渡す', () => {
  same(demo.each([1, 2, 3], x => x * 10), new Uint32Array([10, 20, 30]))
  const seen = []
  is(demo.words('a bb c', (word, index) => { seen.push([word, index]); return word.length > 1 }), 1)
  same(seen, [['a', 0], ['bb', 1], ['c', 2]])
  same(demo.sketch(3, (at, before) => at.x === 1 ? undefined : { x: at.x * 2 + before.length }).map(p => p.x), [0, 5])
  let ran = 0
  demo.run(() => ran++); is(ran, 1)
  demo.run(() => demo.run(() => { same(demo.each([1], x => demo.next(x)), new Uint32Array([2])); ran++ })); is(ran, 2)
  throws(() => demo.each([1], () => -1), TypeError); throws(() => demo.each([1], 3), TypeError)
  // 例外が通り抜けても、Blood のスタックは減らない（1 回に 200 バイト近く残せば、1 MB は 6,000 回でなくなる）。
  const own = new Error('mine')
  for (let i = 0; i < 20000; i++) throws(() => demo.each([1, 2], () => { throw own }), e => e === own)
  same(demo.each([4], x => x), new Uint32Array([4]))
})

test('サービス', () => {
  lines.length = 0
  is(demo.load('a'), 9 + 6)
  same(lines, ['loading a at 1.5', [[{ x: 1, yAxis: 0.5, label: undefined }, { x: 2, yAxis: 0.5, label: '二' }], 'red'], 'dark'])
  throws(() => demo.load('zz'), e => { failure('PageError', { message: 'no zz' })(e); ok(e.cause instanceof RangeError); return true })
  throws(() => demo.load('b'), e => { is(e.value.message, 'plain text'); is(e.cause, 'plain text'); return true })
  is(demo.loadOr('zz', 'other'), 'other (no zz)'); is(demo.loadOr('a', ''), 'いろは')
})

test('名前', () => { is(demo.delete('x'), 'x3'); ok(!('hidden' in demo)); ok(Object.keys(demo).every(k => !k.startsWith('$'))) })

test('くり返しても memory が増えない', async () => {
  const text = 'あ'.repeat(50000)
  const work = () => {
    for (let i = 0; i < 300; i++) {
      demo.echo(text); demo.count(['a', 'b']); demo.wrap({ tag: 'Empty' }, 5)
      const c = new Counter(i); c.add(1); c.log(); c.free()
      try { demo.root(-1) } catch {}
    }
    return demo.memory?.buffer.byteLength
  }
  work()
  let last = new Counter(1).$
  for (let i = 0; i < 3000; i++) last = Math.max(last, (() => { const c = new Counter(1), at = c.$; c.free(); return at })())
  ok(last < 40, `${last}`)
  // 手放したものは回収のときに返る。
  for (let i = 0; i < 1000; i++) new Counter(i)
  for (let i = 0; i < 5; i++) { globalThis.gc(); await new Promise(done => setTimeout(done, 5)) }
  const again = new Counter(1)
  for (let i = 0; i < 500; i++) new Counter(i)
  ok(new Counter(0).$ < 1100, `${again.$}`)
})

test('続けて init しても、同じもの', async () => { await init({ services: {} }); is(demo.next(1), 2) })

test('initSync', async () => {
  const other = await import('./glue/demo.js?other')
  throws(() => other.initSync({ source: readFileSync(new URL('glue/demo.wasm', import.meta.url)) }), /init needs services.Page/)
  other.initSync({ source: readFileSync(new URL('glue/demo.wasm', import.meta.url)), services: { Page: {} } })
  is(other.next(1), 2)
})

test('Response と URL から', async () => {
  const other = await import('./glue/demo.js?third'), bytes = readFileSync(new URL('glue/demo.wasm', import.meta.url))
  await other.default({ source: Promise.resolve(new Response(bytes, { headers: { 'content-type': 'application/wasm' } })), services: { Page: {} } })
  is(other.next(1), 2)
  const last = await import('./glue/demo.js?fourth')
  await last.default({ source: new Response(bytes), services: { Page: {} } })
  is(last.next(1), 2)
})
