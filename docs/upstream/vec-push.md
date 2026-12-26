The pushes that write a number as bytes have the same problem, and `Vec<u8>` has it more than `Bytes`.

16,384 values, `x ^ 5` for each, capacity reserved, best of 3,000 runs, in µs. `blood 0.0.23 (#304e45c1)`, Linux x86_64, clang 18.1.3, Intel Xeon 2.30 GHz:

| How the list is built | Default release | `--lto thin` |
| --- | ---: | ---: |
| `Vec<u32>.push` | 4.3 | 4.3 |
| `Vec<u8>.push_u32_le` | 23.9 | 10.6 |
| `Bytes.push_u32_le` | 9.0 | 8.5 |
| `Vec.filled`, then `store_u32_le_slice` at an index | 2.3 | 2.3 |

The last three rows write the same 64 KiB.

Two things that may help:

1. **`Vec<u8>.push_u32_le` stays a call.** In a default release build there is one call for each value (`objdump`, with `--symbols`). It is marked `@inline`, while `Bytes.push_u32_le` is `@inline(always)` with a `@cold` function for growing, and is 2.7 times as fast. The same shape for the `push_*_le` and `push_*_be` of `Vec<u8>` would help without any vectorizing.
2. **A check before the loop doesn't reach encoders.** They write a few fields of different widths one after another, often with no loop around them, and each field checks the capacity again. In a Borsh encoder, a writer that keeps its position apart from the `Vec` and stores at an index made writing 1.9 times as fast. It would be good if checks for consecutive pushes could be merged, or if there were a way to reserve `n` bytes once and then write without a check for each value.

<details>
<summary>Reproduction</summary>

`package.blood`:
```blood
Package { name: "repro" }
```

`main.blood`:
```blood
namespace repro

const N: u64 = 16384

@inline(never)
fn vec_push(xs: [u32]) -> u64 {
    let out: Vec<u32> = Vec.with_capacity(N)
    for x in xs { out.push(x ^ 5) }
    out.len() + out[7].to_u64()
}

@inline(never)
fn vec_push_u32_le(xs: [u32]) -> u64 {
    let out: Vec<u8> = Vec.with_capacity(N * 4)
    for x in xs { out.push_u32_le(x ^ 5) }
    out.len() + out[28].to_u64()
}

@inline(never)
fn bytes_push_u32_le(xs: [u32]) -> u64 {
    let out = std.bytes.Bytes.with_capacity(N * 4)
    for x in xs { out.push_u32_le(x ^ 5) }
    out.len() + out.view_of()[28].to_u64()
}

@inline(never)
fn stored(xs: [u32]) -> u64 {
    let out: Vec<u8> = Vec.filled(N * 4, 0u8)
    let at = 0u64
    for x in xs {
        std.bytes.store_u32_le_slice(mut out, at, x ^ 5)
        at += 4
    }
    out.len() + out[28].to_u64()
}

pub fn main() -> u8 {
    provide { std.sys.Host } {
        let xs: Vec<u32> = [i.to_u32() for i in 0..N]
        let (a, b, c, d): (u64, u64, u64, u64) = (1_000_000_000, 1_000_000_000, 1_000_000_000, 1_000_000_000)
        let sum = 0u64
        for _ in 0..3000 {
            let t0 = std.perf.now_ns()
            sum ^= vec_push(xs)
            let t1 = std.perf.now_ns()
            sum ^= vec_push_u32_le(xs)
            let t2 = std.perf.now_ns()
            sum ^= bytes_push_u32_le(xs)
            let t3 = std.perf.now_ns()
            sum ^= stored(xs)
            let t4 = std.perf.now_ns()
            a = std.num.min(a, t1 - t0)
            b = std.num.min(b, t2 - t1)
            c = std.num.min(c, t3 - t2)
            d = std.num.min(d, t4 - t3)
        }
        std.sys.Stdio.eprintln("Vec<u32>.push $a ns, Vec<u8>.push_u32_le $b ns, Bytes.push_u32_le $c ns, stored $d ns ($sum)")
        0
    }
}
```

```sh
blood build repro.main --release -o repro && ./repro
blood build repro.main --release --lto thin -o repro && ./repro
```

</details>

Found while comparing Blood ports of Rust crates with the originals, with the help of Claude Code.
