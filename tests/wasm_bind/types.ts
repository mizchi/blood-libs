// 実行はしない。書かれた型が、意図したとおりに受け入れて拒むかだけを見る。
import init, { BloodError, BloodTrap, Counter, Even, Point, Shade, initSync, type Figure, type Page, type Problem } from './glue/demo.js'
import * as demo from './glue/demo.js'

const page: Page = { log() {}, now: () => 1, read: path => path, draw: (points, color) => points[0].yAxis > 1 && color ? 'Light' : 'Dark', sizeOf: () => [1, 2] }
await init({ services: { Page: page } })
await init({ source: new URL('x.wasm', import.meta.url), services: { Page: page } })
// @ts-expect-error サービスが要る
await init()
initSync({ source: new Uint8Array(), services: { Page: page } })

const greeting: string = demo.greet('a', 2)
const found: number | undefined = demo.find('a', 'b')
// @ts-expect-error 見つからないことがある
const surely: number = demo.find('a', 'b')
const counts: Map<string, number> = demo.count(['a'])
const big: bigint = demo.exact(1n, 2n)
// @ts-expect-error bigint が要る
demo.exact(1, 2)
const exact: BigInt64Array = demo.exactLongs([1n])
// @ts-expect-error bigint が要る
demo.exactLongs([1])
demo.scale([1, 2]); demo.scale(new Float64Array(2), 3)
const xs = [1, 2] as const
demo.sum(xs)
// @ts-expect-error 書き戻せない
demo.scale(xs)

const middle: Point = Point.middle({ x: 1 }, { x: 2, yAxis: 3, label: 'a' })
const axis: number = middle.yAxis
// @ts-expect-error x に既定値はない
Point.middle({}, { x: 1 })
const shade: Shade = Shade.other('Light')
// @ts-expect-error そんな名前はない
Shade.other('Grey')
const figure: Figure = demo.wrap({ tag: 'Group', parts: [{ tag: 'Path', values: [[{ x: 1 }], true] }] }, 1)
if (figure.tag === 'Circle') { const r: number = figure.r + figure.center.x }

{
  using counter = new Counter()
  const n: number = counter.add(1)
  const log: Float64Array = counter.log()
  const parts: Counter[] = counter.split()
  // @ts-expect-error 別の型のもの
  counter.same(new Even(2))
  // @ts-expect-error 作りをまねても、別のもの
  counter.same({ ...counter })
}
const json: demo.JsonValue = demo.sameJson({ a: [1, null, 'x'] })
// @ts-expect-error JSON では言えない
demo.sameJson({ a: () => 1 })
const perhaps: boolean | undefined = demo.maybeNot()
const other: Shade | undefined = demo.maybeOther('Light')
const word: string | undefined = demo.firstWord(['a'])
demo.words('a b', (word, index) => word.length > index)
// @ts-expect-error 数を返す
demo.each([1], x => 'a')

try { demo.root(-1) } catch (e) {
  if (BloodError.is(e, 'Problem')) { const p: Problem = e.value; if (p.tag === 'Negative') { const v: number = p.value } }
  if (BloodError.is(e) && e.type === 'Missing') { const name: string | undefined = 'name' in e.value ? e.value.name : undefined }
  if (e instanceof BloodTrap) { const kind: string = e.kind }
  // @ts-expect-error そんな失敗はない
  BloodError.is(e, 'Nothing')
}
demo.delete('a')
export { greeting, found, surely, counts, big, axis, shade, figure, json, perhaps, other, word, exact }
