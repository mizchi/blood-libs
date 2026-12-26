# wasm_bind

Calls between Blood and JavaScript, without writing the code in between. It reads the public functions, types and services of Blood files, and writes a JavaScript module and its TypeScript types to go with the WebAssembly module.

It does for Blood what [`wasm-bindgen`](https://crates.io/crates/wasm-bindgen) does for Rust. It is not a port: nothing is taken from that crate, and [the two are compared](#compared-with-wasm-bindgen) below. Written for [Blood](https://blood-lang.org/) 0.0.23.

```blood
/// Shapes for a page.
namespace shapes

pub struct Point { x: f64, y: f64 = 0.0 }

/// The distance between two points.
pub fn distance(a: Point, b: Point) -> f64 { ((a.x - b.x) * (a.x - b.x) + (a.y - b.y) * (a.y - b.y)).sqrt() }

pub struct TooLong { most: u64 }

/// A line that is drawn point by point.
pub struct Line { priv points: Vec<Point> }
pub fn Line.new() -> Line { Line { points: [] } }
pub fn Line.add(mut l: Line, p: Point) fails { TooLong } {
    if l.points.len() == 1000 { fail TooLong { most: 1000 } }
    l.points.push(p.clone())
}
pub fn Line.length(l: Line) -> f64 {
    let sum = 0.0
    for i in 1..l.points.len() { sum += distance(l.points[i - 1], l.points[i]) }
    sum
}
```

```js
import init, { distance, Line, BloodError } from './web/shapes.js'

await init()
distance({ x: 3, y: 4 }, { x: 0 })      // 5: `y` has a default

const line = new Line()                 // Line.new
try { line.add({ x: 1 }) } catch (e) {
  if (BloodError.is(e, 'TooLong')) console.log(e.value.most)
}
```

## Using it

The command needs a program of its own. In a checkout of [the repository](https://github.com/mizchi/blood_libs) that is `just wasm-bind`. In another project, add the package and write this:

```sh
blood pkg add github:mizchi/blood_libs@wasm_bind-v0.1.0 --path pkgs/wasm_bind --caps Fs,Process,Stdio
```

```blood
namespace my_tools.bind

pub fn main() -> u8 needs { std.sys.Env, std.sys.Fs, std.sys.Process, std.sys.Stdio } fails { std.sys.IoError } { wasm_bind.cli.start(std.os.args())? }
```

Then run it. The first time, leave out `--build`, and make the new folder a member of the workspace:

```sh
blood run my_tools.bind.main -- shapes.blood --out web           # then: members: [".", "web"] in workspace.blood
blood run my_tools.bind.main -- shapes.blood --out web --build
```

| File | What it is |
| --- | --- |
| `web/shapes.js` | The module to import. It runs in browsers and Node.js, with no bundler |
| `web/shapes.d.ts` | Its types, with the `///` comments of the Blood code |
| `web/shapes.wasm` | The program, which [can be made smaller](#size) |
| `web/shapes_wasm.blood`, `web/package.blood` | The Blood side: the exports that the JavaScript calls |

`--build` needs `wasm-ld`. Blood looks for it on `PATH`, or where `BLOOD_WASM_LD` says. The one that comes with Rust is `$(rustc --print target-libdir)/../bin/gcc-ld/wasm-ld`.

`init()` fetches `shapes.wasm` from beside `shapes.js`. `init({ source })` takes a URL, a `Response`, the bytes or a `WebAssembly.Module` instead, and `initSync({ source })` does without waiting.

A program can also use the package as a library: `wasm_bind.bind(sources, options)` gives the same files as texts.

## What crosses

| Blood | JavaScript |
| --- | --- |
| `bool`, `f32`, `f64`, integers up to 32 bits | `boolean`, `number`. A number that doesn't fit the type is a `TypeError` |
| `u64`, `i64` | `number`, up to 2⁵³ − 1. With `@bigint`, `bigint` with all 64 bits |
| `str`, `std.text.Char` | `string` |
| `[u8]`, `[f32]`, `[f64; 3]`, `Vec<u32>`, `std.bytes.Bytes` and so on | A typed array. An array will do as an argument. Lists of `u64` and `i64` are `Float64Array`, or with `@bigint` `BigUint64Array` and `BigInt64Array` |
| `mut xs: [f64]` | The same list, changed when the call returns |
| Other lists, tuples | An array |
| `Option<T>` | `T \| undefined`. `null` will do as an argument |
| `Map`, `Set` | `Map`, `Set` |
| `std.json.Value` | What `JSON.parse` gives |
| `struct` | An object with the same fields. Those with a default may be left out |
| `enum` without fields | The name: `'Light'` |
| `enum` with fields | `{ tag: 'Circle', r: 2 }`, or `{ tag: 'Path', values: [...] }` when the fields have no names |
| Types with `priv` parts, and types with a `mut` method | An object of a class, which stays in Blood |
| `f: (str, u64) -> bool` as a parameter | A function |
| `fails { E }` | `BloodError` with `type` and `value` |

Names follow each language: `line_count` is `lineCount`. The functions of a type are its methods, and `T.new` is its constructor. Public constants of numbers, texts and `bool` cross as well.

These lines in a `///` comment change how something crosses:

| Line | Effect |
| --- | --- |
| `@skip` | It stays out of the JavaScript |
| `@bigint` | The 64-bit integers of this function or type are `bigint` |
| `@object` | The type is a class though nothing requires it |
| `@value` | The type is always given as a value. A function that changes one is then refused |

What can't cross is an error that says where and why. With `--skip` it is left out, and the reason is printed. Run on the 152 packages of this repository like that, it writes 1,162 functions, among them all of [`rope`](../rope), [`interner`](../interner) and [`handlebars`](../handlebars). Three reasons account for most of the rest: the function is generic, it changes a list that isn't of plain numbers, or its type keeps a view of the input.

### Objects

An object belongs to JavaScript once it's given. It goes away when it's collected, or at once with `free()` or `using`. A `move` parameter takes it: using it after that is an error, and so is using an object while a method of it is running.

### JavaScript as a service

A `service` in the files is an interface for JavaScript to implement, and `init` asks for it:

```blood
pub struct PageError { message: str }
pub service Page {
    fn title() -> str;
    fn load(path: str) -> str fails { PageError };
}
pub fn report(path: str) -> str needs { Page } fails { PageError } { "${Page.title()}: ${Page.load(path)?}" }
```

```js
await init({ services: { Page: {
  title: () => document.title,
  load(path) {
    const text = localStorage.getItem(path)
    if (text === null) throw new Error(`no ${path}`)
    return text
  },
} } })
```

An exception becomes the failure when the function has one, a struct whose only field is `message: str`. Any other exception passes through Blood to whoever called it, and the module can be used after that.

### When Blood stops

An index out of range, an overflow and the like throw `BloodTrap`. Its `kind` says which, such as `bounds_check`. The module can be used after that too. Only the objects that the call was using are lost.

For the names of the functions in the stack trace of `cause`, build with `--symbols`: without `--build`, the tool prints the commands to run.

## Limits

- Nothing is asynchronous. A Blood function can't wait for a promise.
- Memory that a call had allocated is not given back when an exception or a stop cuts it short.
- A type that keeps a view of its input, such as a parser over `[u8]`, can't be an object, because the input is gone after the call. Wrap it in a type that owns the input.
- Generic functions need a wrapper with types.
- DOM and Web APIs are not declared. Write a service for what you use.

## Compared with wasm-bindgen

| | `wasm_bind` | `wasm-bindgen` 0.2.131 |
| --- | --- | --- |
| What to mark in the source | Nothing. Whatever is `pub` crosses | `#[wasm_bindgen]` on each item |
| Structs and enums as plain values | Yes | With the crates `serde-wasm-bindgen` or `tsify` |
| Errors | `BloodError` with the type and the value | What the function converts them to, a `JsValue` |
| Tuples, `Map` and `Set`, default arguments | Yes | No |
| `async`, promises | No | Yes |
| DOM and Web APIs | No | `web-sys`, `js-sys` |
| Handles to JavaScript values | No, only functions for the length of a call | `JsValue`, `Closure` |
| Threads | No | With a nightly Rust |

### Speed

The same functions behind both, called from Node.js 22 on an Intel Xeon at 2.80 GHz (a virtual machine), at the highest level of optimisation. The times are the middle of three runs. Above 1, `wasm_bind` is faster. `just wasm-bind-bench --opt 3` measures it again.

| What crosses | `wasm_bind` | `wasm-bindgen` | Speed |
| --- | ---: | ---: | ---: |
| A call with two numbers | 6 ns | 6 ns | 1.00 |
| A string of 6 letters each way | 200 ns | 148 ns | 0.74 |
| A string of 10,500 letters in | 6,516 ns | 24,616 ns | 3.8 |
| A string of 1,500 kana in | 4,863 ns | 3,944 ns | 0.81 |
| 8 floats in | 104 ns | 51 ns | 0.49 |
| 1,000 floats in | 643 ns | 604 ns | 0.94 |
| 1,000 integers out | 2,149 ns | 1,633 ns | 0.76 |
| A method of an object | 44 ns | 6 ns | 0.14 |
| An object made and freed | 213 ns | 149 ns | 0.70 |
| 100 calls of a JavaScript function | 708 ns | 7,889 ns | 11 |
| A failure caught in JavaScript | 4,231 ns | 2,897 ns | 0.68 |
| A word looked up in a map | 108 ns | 106 ns | 0.98 |

- **A method of an object** costs about 45 ns, whatever it does. The object is taken out of a table for the length of the call and put back after it, so that a stop in the middle loses only that object. For something called for every pixel, pass a list in one call.
- **Text** that is long and ASCII crosses much faster than with `wasm-bindgen`, and text in other scripts slower.
- **Calls into JavaScript** are cheap, because a function given as a parameter stays on the JavaScript side.

### Size

`--opt z` makes the module smaller, and slower. `--wasm-opt` also puts it through `wasm-opt` of [Binaryen](https://github.com/WebAssembly/binaryen), which has to be installed. It takes away another 10 to 20%.

```sh
blood run my_tools.bind.main -- shapes.blood --out web --build --opt z --wasm-opt
```

The size of the `.wasm` in bytes with `--opt z`, against Rust with `opt-level = "z"`, `lto` and no names of functions. `just wasm-bind-bench --sizes` measures it again.

| What the module has | `wasm_bind` | `wasm-bindgen` | `wasm_bind`, `wasm-opt` | `wasm-bindgen`, `wasm-opt` |
| --- | ---: | ---: | ---: | ---: |
| One function of numbers | 1,836 | 12,873 | 1,609 | 1,027 |
| One function of text | 11,199 | 14,785 | 9,962 | 13,673 |
| One type with a method | 10,492 | 13,620 | 8,929 | 12,648 |
| All that the table of speeds calls | 33,809 | 24,952 | 29,247 | 23,322 |

The JavaScript for the last one is 12,509 bytes, and 16,492 with `wasm-bindgen`. Neither is minified.

What a module pays for once is the check that text is UTF-8 (about 4 KB), the table of objects (about 5 KB) and the allocator (2 KB). A `Map` adds about 6 KB, and `std.json.Value` far more. After that, a function takes 200 to 500 bytes, and more when it carries structs or lists of them.

## Licence

MIT. See [LICENSE](LICENSE).
