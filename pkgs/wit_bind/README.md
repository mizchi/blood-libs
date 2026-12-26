# wit_bind

WebAssembly components from Blood. It reads interfaces written in [WIT](https://component-model.bytecodealliance.org/design/wit.html), and writes the Blood types and services for them and the code in between. The finished component runs in Wasmtime, in JavaScript through `jco`, and together with components from other languages.

It does for Blood what [`wit-bindgen`](https://crates.io/crates/wit-bindgen) does for Rust. It is not a port: nothing is taken from that crate, and [the two are compared](#compared-with-wit-bindgen) below. Written for [Blood](https://blood-lang.org/) 0.0.23.

An interface, `wit/notes.wit`:

```wit
package my:notes;

interface store {
  record note { title: string, text: string }
  variant problem { missing(string), full }

  /// Holds up to `size` notes.
  resource shelf {
    constructor(size: u32);
    put: func(note: note) -> result<_, problem>;
    find: func(title: string) -> result<note, problem>;
  }
}

interface log { write: func(text: string); }

world notes {
  import log;
  export store;
}
```

What implements it, `notes/notes.blood`:

```blood
namespace notes.store

/// Holds up to `size` notes.
pub struct Shelf { priv size: u32, priv notes: Map<str, str> }

pub fn Shelf.new(size: u32) -> notes.store.Shelf { notes.store.Shelf { size, notes: Map.new() } }
pub fn Shelf.drop(move this: notes.store.Shelf) {}

pub fn Shelf.put(mut this: notes.store.Shelf, note: notes_wit.store.Note) needs { notes_wit.Log } fails { notes_wit.store.Problem } {
    if this.notes.len() == this.size.to_u64() { fail notes_wit.store.Problem.Full }
    notes_wit.Log.write("a note: ${note.title}")
    let _ = this.notes.insert(note.title.clone(), note.text.clone())
}

pub fn Shelf.find(this: notes.store.Shelf, title: str) -> notes_wit.store.Note fails { notes_wit.store.Problem } {
    let text = try { this.notes.get(title)? } catch { _ => fail notes_wit.store.Problem.Missing(title.clone()) }
    notes_wit.store.Note { title: title.clone(), text }
}
```

And JavaScript that uses it, after `jco transpile notes.wasm -o web --map 'my:notes/log=../log.js'` with a `write` in `log.js`:

```js
import { store } from './web/notes.js'

const shelf = new store.Shelf(1)
shelf.put({ title: 'a', text: 'one' })
shelf.find('a')                                                    // { title: 'a', text: 'one' }
try { shelf.find('b') } catch (e) { console.log(e.payload) }       // { tag: 'missing', val: 'b' }
```

## Using it

The command needs a program of its own. In a checkout of [the repository](https://github.com/mizchi/blood_libs) that is `just wit-bind`. In another project, add the package and write this:

```sh
blood pkg add github:mizchi/blood_libs@wit_bind-v0.1.0 --path pkgs/wit_bind --caps Fs,Process,Stdio
```

```blood
namespace my_tools.wit

pub fn main() -> u8 needs { std.sys.Env, std.sys.Fs, std.sys.Process, std.sys.Stdio } fails { std.sys.IoError } { wit_bind.cli.start(std.os.args())? }
```

The world is implemented by a package with the same name, or the one that `--package` names. To begin with, print the functions that it has to have:

```sh
blood run my_tools.wit.main -- wit --stubs > notes/notes.blood
```

The first time, leave out `--build`, and make the two new folders members of the workspace. The package that implements the world gets `deps: [Dep { name: "notes_wit" }]`:

```sh
blood run my_tools.wit.main -- wit --out .          # then: members: [".", "notes", "notes_wit", "notes_glue"] in workspace.blood
blood run my_tools.wit.main -- wit --out . --build
```

| File | What it is |
| --- | --- |
| `notes_wit/` | The types and services of the WIT, with its `///` comments. This is what your code uses |
| `notes_glue/` | The code between your functions and the Component Model |
| `notes.wasm` | The component. It carries its WIT with it: `wasm-tools component wit notes.wasm` shows it |

`--build` needs `wasm-ld`. Blood looks for it on `PATH`, or where `BLOOD_WASM_LD` says. The one that comes with Rust is `$(rustc --print target-libdir)/../bin/gcc-ld/wasm-ld`. Nothing else is needed. The tool puts the component together itself.

The WIT is one file, or a folder. What it depends on goes in the folder `deps` inside it, as for `wasm-tools` and [`wkg`](https://github.com/bytecodealliance/wasm-pkg-tools), which can fetch the WIT of WASI. Where something is wrong, the tool says at which line and why. `--help` lists the other options.

A program can also use the package as a library: `wit_bind.read(files)` gives the WIT as data, `wit_bind.bind(files, options)` the texts of the two packages, and `wit_bind.component(files, options, module)` the component.

### In a test

What the world imports is a service, so a test can put anything in its place. It runs as a native program, with no WebAssembly involved:

```blood
namespace notes.store

layer Silent: notes_wit.Log { fn write(text: str) {} }

test "a full shelf takes nothing more" {
    provide { Silent } {
        let shelf = notes.store.Shelf.new(1)
        shelf.put(notes_wit.store.Note { title: "a", text: "one" })?
        assert shelf.find("a")?.text == "one"
        let refused = try {
            shelf.put(notes_wit.store.Note { title: "b", text: "two" })?
            false
        } catch { why => why is .Full }
        assert refused
    }
}
```

## What crosses

| WIT | Blood |
| --- | --- |
| `bool`, `u8` to `u64`, `f32`, `f64`, `char` | `bool`, `u8` to `u64`, `f32`, `f64`, `std.text.Char` |
| `s8` to `s64` | `i8` to `i64` |
| `string` | `str` |
| `list<T>` | `[T]` as a parameter, `Vec<T>` as a result or in a field |
| `list<T, 4>` | `[T; 4]` |
| `map<K, V>` | `Map<K, V>` |
| `option<T>`, `tuple<A, B>` | `Option<T>`, `(A, B)` |
| `record` | A `struct` |
| `flags` | A `struct` of `bool`s that are `false` unless given |
| `enum`, `variant` | An `enum` |
| `result<T, E>` as the result of a function, where `E` is a type with a name | `T` with `fails { E }` |
| Other `result<T, E>` | `Result<T, E>` |
| `resource` from outside | A `linear struct`: the compiler makes sure that it's given up with `drop`, or passed on |
| `resource` of the component | A `struct` of your package. `T.new` is the constructor, and `T.drop` runs when nobody has it any more |
| `borrow<T>`, `own<T>` | `T` and `move T` as parameters |
| `stream<T>`, `future<T>` | [`StreamU8`, `FutureString` and so on](#async-streams-and-futures) |
| `error-context` | `ErrorContext` |

An imported interface is a service: `wasi:cli/stdin` is `app_wit.cli.Stdin`. An exported interface is a namespace in your package, and an exported function a function. Names follow Blood, so `find-all` is `find_all`, and words of the language get `r#`, as in `r#match`.

`--state NAME` is for a component that remembers something. `NAME` is a struct of your package, made by `NAME.new()` before the first call. Every exported function gets it as its first parameter, `mut state: NAME`. Methods get it after `this`.

### Async, streams and futures

This is what WASI 0.3 is made of. An exported `async func` is an ordinary function in Blood, which may wait. An imported one can be called in two ways:

```blood
let body = app_wit.Files.load("a.txt")                 // waits for the result

let a = app_wit.Files.start_load("a.txt")              // both at the same time
let b = app_wit.Files.start_load("b.txt")
let first = app_wit.Async.wait_any([a.waiting(), b.waiting()])
let texts = (a.finish(), b.finish())                   // or `cancel`
```

`StreamU8.new()` gives the two ends of a `stream<u8>`. One has `write`, the other `read` and `read_all`. Both have `start_…`, `finish_…` and `cancel_…` too, for doing something else in the meantime. Futures work the same way, once.

A function that gives out a stream has to answer before it writes. So instead of returning its result it gets `reply`, and goes on after calling that. `--reply NAME` asks for the same in any other `async func`. This is a service for `wasi:http` 0.3, made with `--reply handle`. It sends back what it gets in capitals, while it's still coming in:

```wit
package my:shout;

world app { include wasi:http/service@0.3.0; }
```

```blood
namespace app.http.handler

pub fn handle(move request: app_wit.http.types.Request, reply: (move Result<app_wit.http.types.Response, app_wit.http.types.ErrorCode>) -> ()) needs { app_wit.http.Types, app_wit.Async } {
    let (consumed, consumed_end) = app_wit.FutureResultOrHttpErrorCode.new()
    let (body, trailers) = request.consume_body(move consumed_end)
    let (out, out_end) = app_wit.StreamU8.new()
    let (last, last_end) = app_wit.FutureResultOptionFieldsOrErrorCode.new()
    let (response, sent) = app_wit.http.types.Response.new(app_wit.http.types.Fields.new(), .Some(move out_end), move last_end)
    reply(.Ok(move response))
    while body.read(65536) is .Some(part) { let _ = out.write([if b >= 97 && b <= 122 { b - 32 } else { b } for b in part]) }
    body.drop()
    out.drop()
    trailers.drop()
    let _ = last.write(.Ok(.None))
    let _ = consumed.write(.Ok(()))
    sent.drop()
}
```

```sh
wasmtime serve -W component-model-async -S p3,cli --max-instance-reuse-count 1 app.wasm
curl -d 'hello' http://localhost:8080/          # HELLO
```

The component is 15,677 bytes with `--opt z`.

## Limits

- A stream or a future can't carry a resource that the component itself has. The tool refuses such a function. Resources from outside are fine.
- One call at a time runs in an instance. While it waits, other calls to the same instance wait too, even after it has called `reply`. `wasmtime serve` sends up to 128 requests of WASI 0.3 to one instance, so a slow one holds up others. `--max-instance-reuse-count 1` gives each request an instance of its own.
- When a caller cancels a call, the Blood function still runs to its end. Its result is then thrown away.
- Only an `async func` may wait. That is a rule of the Component Model.
- The services of the standard library, such as `std.sys.Fs` and `std.sys.Clock`, aren't connected to WASI. Use the services that come from its WIT.
- Failures that hold a resource arrive as a `Result`, because a failure in Blood can't be linear.

## Compared with wit-bindgen

| | `wit_bind` | `wit-bindgen` 0.64.1 |
| --- | --- | --- |
| Languages | Blood | Rust, C, C++, C#, D, Go and MoonBit |
| When the code is made | By the command, into files | For Rust by a macro while compiling, otherwise by the command |
| The component | Made by the same command | By `wasm-tools component new`, or by the target `wasm32-wasip2` of Rust |
| A `result` | A failure of the function, when the error has a name | `Result` |
| A resource that isn't given up | An error of the compiler | Given up when it goes out of scope |
| What the world imports | Services, which a test can replace | Functions, which exist only in WebAssembly |
| Several calls at a time in an instance | No | Yes |
| Streams of the component's own resources | No | Yes |
| Handling a call that's cancelled | It runs to its end | It stops at the next `await` |

The WIT is read as `wasm-tools` 1.264 reads it. All 76 good examples of its tests give the same result, and all 190 wrong ones are refused. `wit-bindgen` has 65 tests that run components on every language. Five are about the async runtime of Rust, and one needs a stream of the component's own resources. The other 59 are written in Blood here, and each side of them runs with Blood and with Rust on the other side.

### Speed

The same functions in Rust and in Blood, called from a component in either language. The calls are timed inside the caller, in Wasmtime 51 on an Intel Xeon at 2.30 GHz (a virtual machine), at the highest level of optimisation. `just wit-bind-bench` measures it again.

| What crosses | Rust calls Rust | Rust calls Blood | Blood calls Rust | Blood calls Blood |
| --- | ---: | ---: | ---: | ---: |
| numbers | 5 ns | 4 ns | 5 ns | 4 ns |
| text | 124 ns | 177 ns | 225 ns | 289 ns |
| long text in | 256 ns | 470 ns | 353 ns | 577 ns |
| 1,000 floats in | 877 ns | 884 ns | 878 ns | 883 ns |
| 1,000 integers out | 540 ns | 1,301 ns | 638 ns | 1,402 ns |
| 1,000 records in | 965 ns | 1,859 ns | 1,566 ns | 2,491 ns |
| 100 records with text in | 15,193 ns | 26,272 ns | 26,976 ns | 39,225 ns |
| a failure | 116 ns | 161 ns | 206 ns | 268 ns |
| a method | 25 ns | 53 ns | 24 ns | 51 ns |
| an object made and dropped | 533 ns | 661 ns | 530 ns | 662 ns |
| an async call | 1,771 ns | 1,676 ns | 1,740 ns | 1,681 ns |
| 1 MB in a stream | 351,024 ns | 488,040 ns | 348,518 ns | 483,866 ns |

The column to look at for a language is where it calls itself. The other two show which side takes the time.

- **Text** that Blood receives is copied once more than in Rust, and checked once more to be UTF-8.
- **Lists of numbers** are not copied again when Blood receives them, and once when it returns them.
- **Lists of records** are read field by field, and so are texts in them.
- **Async calls** take as long in all four columns, so most of that time isn't spent in either language.

### Size

The size of the component in bytes with `--opt z`, against Rust with `opt-level = "z"`, `lto` and no names of functions. `just wit-bind-bench --sizes` measures it again.

| What the component has | `wit_bind` | `wit-bindgen` |
| --- | ---: | ---: |
| One function of numbers | 2,889 | 13,957 |
| One function of text | 14,179 | 15,881 |
| One resource with a method | 14,827 | 15,842 |
| One async function | 4,193 | 31,326 |
| All that the table of speeds calls | 37,477 | 47,922 |

## Licence

MIT. See [LICENSE](LICENSE).
