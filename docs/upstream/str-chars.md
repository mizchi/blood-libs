**Version**
`blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)`. `std/text/utf8.blood` is the same on `dev` at b1fae227.

**Platform**
Linux x86_64 (Ubuntu 24.04), clang 18.1.3, Intel Xeon 2.30 GHz

**Problem**

`for c: u32 in s.chars()` is as fast as it can be on ASCII, but every character of two or more bytes is slow. On Japanese text it takes 4.2 times as long as decoding by hand, and 5.4 times as long as `chars()` in Rust.

16,385 characters, `h = (h ^ c) * 31` for each, best of 2,000 runs, in µs:

| Text | `s.chars()` | `s.chars()`, `--lto thin` | By hand | Rust 1.97 `s.chars()` |
| --- | ---: | ---: | ---: | ---: |
| ASCII | 12.6 | 16.8 | 12.6 | 12.6 |
| Every fifth character Japanese | 23.5 | 26.9 | 12.6 | 12.6 |
| Japanese | 83.4 | 43.8 | 19.6 | 15.4 |

**Minimal reproduction**

`package.blood`:
```blood
Package { name: "repro" }
```

`main.blood`:
```blood
namespace repro

@overflow(wrap) @inline(never)
fn with_chars(s: str, seed: u64) -> u64 {
    let h = seed
    for c: u32 in s.chars() { h = (h ^ c.to_u64()) * 31 }
    h
}

// `s` is a `str`, so its bytes are already known to be valid UTF-8.
@overflow(wrap) @inline(never)
fn by_hand(s: str, seed: u64) -> u64 {
    let b: [u8] = s
    let (h, i): (u64, u64) = (seed, 0)
    while i < b.len() {
        let x = b[i].to_u32()
        let c = x
        if x < 0x80 {
            i += 1
        } else if x < 0xe0 {
            c = (x & 31) << 6 | (b[i + 1].to_u32() & 63)
            i += 2
        } else if x < 0xf0 {
            c = (x & 15) << 12 | (b[i + 1].to_u32() & 63) << 6 | (b[i + 2].to_u32() & 63)
            i += 3
        } else {
            c = (x & 7) << 18 | (b[i + 1].to_u32() & 63) << 12 | (b[i + 2].to_u32() & 63) << 6 | (b[i + 3].to_u32() & 63)
            i += 4
        }
        h = (h ^ c.to_u64()) * 31
    }
    h
}

pub fn main() -> u8 {
    provide { std.sys.Host } {
        for (name, part) in [("ascii", "abcde"), ("mixed", "abcdあ"), ("japanese", "あいうえお")] {
            let s = part.repeat(3277)
            let (a, b, h): (u64, u64, u64) = (1_000_000_000, 1_000_000_000, 0)
            for _ in 0..2000 {
                let t0 = std.perf.now_ns()
                let x = with_chars(s, h.black_box())
                let t1 = std.perf.now_ns()
                let y = by_hand(s, h.black_box())
                let t2 = std.perf.now_ns()
                assert x == y
                h = x
                a = std.num.min(a, t1 - t0)
                b = std.num.min(b, t2 - t1)
            }
            std.sys.Stdio.eprintln("$name: chars $a ns, by hand $b ns")
        }
        0
    }
}
```

```sh
blood build repro.main --release -o repro && ./repro
blood build repro.main --release --lto thin -o repro && ./repro
```

**What seems to cost the time**

- In a default release build, the loop calls `decode_char_lossy` for every character that isn't ASCII. `objdump` shows the call in a build with `--symbols`.
- With `--lto thin`, that call is gone, but all of `next_char_at` is a call instead. That is why ASCII gets slower there.
- The decoder checks every sequence again (`lo2`, `hi2`, continuation bytes), although the bytes of a `str` are already known to be valid. With a copy of the decoder in the program, marked `@inline(always)`, with the same checks but without the slow path for broken input, the Japanese text takes 35.7 µs. So of the 64 µs that `chars()` takes on top of the loop by hand, the calls cost about 48 and the checks about 16.

**Expected vs actual**
- Expected: `s.chars()` takes about as long as the loop by hand, so nobody has a reason to write the loop.
- Actual: 1.9 times as long with some Japanese in the text, 4.2 times as long when all of it is.

`char_indices` uses the same step, so it is probably affected too. I haven't measured it.

Found while comparing Blood ports of Rust crates with the originals, with the help of Claude Code.
