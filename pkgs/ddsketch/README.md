# ddsketch

Estimates quantiles in little memory. The error is relative to the value.

A port of the Rust crate [`sketches-ddsketch`](https://crates.io/crates/sketches-ddsketch) 0.4.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@ddsketch-v0.1.0 --path pkgs/ddsketch
```

```blood
let s = ddsketch.Sketch.default()
for i in 1..1001 { s.add(i.to_f64()) }
let p99 = s.quantile(0.99) ?? 0.0
(p99 - 990.0).abs() < 10.0 // => true
```

## Differences from the crate

Decoding refuses data with broken counts or indexes.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
