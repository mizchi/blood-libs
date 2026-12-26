// pkgs/ のパッケージを、手直しなしに JavaScript から使う。
import { test } from 'node:test'
import { deepStrictEqual as same, strictEqual as is, throws } from 'node:assert'
import crc, { Crc, catalogue } from './glue/crc/crc.js'
import handlebars, { Handlebars } from './glue/handlebars/handlebars.js'
import heck, { snakeCase, words } from './glue/heck/heck.js'
import htmlParser, { parse } from './glue/html_parser/html_parser.js'
import interner, { Interner } from './glue/interner/interner.js'
import rope, { Rope } from './glue/rope/rope.js'

await Promise.all([crc(), handlebars(), heck(), htmlParser(), interner(), rope()])

test('rope: 長い文章を編集する', () => {
  const r = new Rope('いろは\n'.repeat(10000))
  is(r.len(), 40000); is(r.len('Byte'), 100000); is(r.len('Line'), 10001)
  is(r.convert(1, 'Char', 'Byte'), 3)
  r.insert(1, 'に'); r.remove(0, 1)
  is(r.slice(0, 3), 'にろは'); is(r.line(1), 'いろは\n')
  const back = r.splitOff(10)
  is(r.len() + back.len(), 40000)
  r.append(back)
  throws(() => back.len(), /given away/)
  let n = 0
  r.forEachChunk(s => { n += s.length })
  is(n, r.len('Utf16'))
})

test('interner: 文字列に番号を付ける', () => {
  const names = new Interner()
  same(['a', 'b', 'a'].map(s => names.intern(s)), [0, 1, 0])
  is(names.resolve(1), 'b'); is(names.resolve(2), undefined); is(names.get('c'), undefined); is(names.len(), 2)
})

test('html_parser: 木をたどって書き換える', () => {
  const page = parse('<!doctype html><title>t</title><p class=a>1<b>2</b>')
  const [, body] = page.children(page.root())
  const [p] = page.children(body)
  is(page.text(p), '12'); is(page.attribute(p, 'class'), 'a')
  page.remove(page.children(p)[1])
  is(page.toHtml(body), '<body><p class="a">1</p></body>')
})

test('handlebars: JSON の値と JavaScript の関数を渡す', () => {
  const h = new Handlebars({})
  h.add('hi', '{{#each names}}{{shout this}} {{/each}}')
  is(h.renderWith('hi', { names: ['a', 'b'] }, (name, [first]) => name === 'shout' ? `${first.toUpperCase()}!` : undefined), 'A! B! ')
  throws(() => h.add('bad', '{{#each'), { name: 'BloodError', type: 'Error' })
})

test('crc: レコードを返す関数とオブジェクト', () => {
  const data = new TextEncoder().encode('123456789')
  is(new Crc(catalogue('CRC-32/ISO-HDLC')).checksum(data), 0xcbf43926); is(catalogue('none'), undefined)
})

test('heck: view の並びを返す', () => { same(words('XMLHttpRequest'), ['XML', 'Http', 'Request']); is(snakeCase('XMLHttpRequest'), 'xml_http_request') })
