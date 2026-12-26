**Version**
`blood 0.0.23 (#304e45c1)`. The sizes are nearly the same on `dev` at d1e1043b.

**Platform**
Linux x86_64 (Ubuntu 24.04), clang and lld 18.1.3, target `wasm32-unknown-unknown`

**Problem**

With `--opt z --lto full`, a third of the bytes of a small WebAssembly module are long versions of short loops in `std`. `find_non_ascii`, `find_byte`, `validate_utf8`, `std.json.find_escape`, `std.text.push_u64` and others have separate steps for 256, 128, 64, 32, 16 and 8 bytes. LLVM cannot undo that at `minsize`, and each `u8x32` is two vectors on wasm32.

I gave about 30 of these functions a second, short body: one loop over 16 bytes with `u8x16`, then one over single bytes. Digits are written one at a time, and `Map` finds a key with `seek_slow` alone. Bytes of the `.wasm`:

| Program | 0.0.23 | Short bodies | |
| --- | ---: | ---: | ---: |
| `"a=$a b=$b"` with two integers | 11,045 | 6,819 | −38% |
| Count words with `split` and `Map<str, u32>` | 30,332 | 16,359 | −46% |
| Decode and encode a struct with `@derive(std.Json)` | 53,074 | 34,280 | −35% |
| A command line tool for a key-value store (WASI) | 309,000 | 280,349 | −9% |

For the first three, the same programs in Rust (`opt-level = "z"`, fat LTO, `panic = "abort"`) have 17,376, 19,812 and 68,924 bytes.

Time on V8 (Node.js 22), as a multiple of 0.0.23:

| Input | Time |
| --- | ---: |
| Short texts and small JSON | 0.85 to 1.05 |
| Count words in 200 KB of English | 1.0 |
| Count words in 270 KB of Japanese | 1.15 |
| JSON with 8,000 short strings | 1.2 |
| JSON with one string of 200 KB, ASCII | 1.4 |
| Two large integers into a text | 1.2 |

With byte loops alone, the long ASCII string took 16 times as long and all programs together saved only another 2 KB. The one SIMD loop is worth keeping.

All results were the same as before, and the 629 tests in `std/` for the changed files pass.

**What may help**

`std` already leaves out the fast paths of the derived JSON readers with `std.os.target() is .Wasm` (#4942). The same condition in these functions gives the same sizes for the first three programs. It also helps builds without `--opt z`: the word counter goes from 42,662 to 24,455 bytes with plain `--release`.

If wasm builds at `--opt 3` should keep the long loops, `std` would need a way to ask for the level, such as a query that is constant for each build.

**Minimal reproduction**

`package.blood`:
```blood
Package { name: "repro", version: "0.1.0", ffi: Ffi { symbols: ["w_*"] } }
```

`main.blood`:
```blood
namespace repro

@export("w_words")
pub fn w_words(s: [u8]) -> u32 {
    let text = s.to_str() ?? ""
    let seen = Map.new<str, u32>()
    for w in std.text.split(text, " ") { seen.insert(w.clone(), (seen.get(w) ?? 0) + 1) }
    let most: u32 = 0
    for n in seen.values() { most = std.num.max(most, n) }
    most
}
```

```sh
blood build repro --emit cdylib --target wasm32-unknown-unknown --release --opt z --lto full --symbols -o words.wasm
wasm-tools print words.wasm | less   # or any tool that lists functions by size
```

The largest functions from `std` in it, in bytes:

| Function | Size |
| --- | ---: |
| `validate_utf8_slow` | 2,633 |
| `find_sep_end` | 2,125 |
| `Map.put_slow` | 1,244 |
| `map_init_first` | 1,105 |
| `kl_eval32` | 1,089 |
| `find_byte_far` | 1,020 |
| `find_byte` | 847 |
| `find_non_ascii` | 814 |

Found while measuring how small WebAssembly from Blood can get, with the help of Claude Code.
