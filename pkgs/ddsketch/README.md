# ddsketch

Estimates quantiles in little memory. The error is relative to the value.

A port of the Rust crate [`sketches-ddsketch`](https://crates.io/crates/sketches-ddsketch) 0.4.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ddsketch-v0.1.1 --path pkgs/ddsketch
```

```blood
let s = ddsketch.Sketch.default()
for i in 1..1001 { s.add(i.to_f64()) }
let p99 = s.quantile(0.99) ?? 0.0
(p99 - 990.0).abs() < 10.0 // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `add` | Add 10,000 numbers, read 4 quantiles | `sketches-ddsketch` 0.4.2 | 0.96 |
<!-- /speed -->

## Differences from the crate

Decoding refuses data with broken counts or indexes.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
