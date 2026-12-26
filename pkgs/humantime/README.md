# humantime

Reads and writes durations such as `1h 30m`.

A port of the Rust crate [`humantime`](https://crates.io/crates/humantime) 2.4.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@humantime-v0.1.1 --path pkgs/humantime
```

```blood
humantime.parse("1h 30m")?.ns // => 5400000000000
humantime.format(std.time.seconds(90061)) // => "1day 1h 1m 1s"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `format` | 1,000 durations | `humantime` 2.4.0 | 1.27 |
| `parse` | 1,000 durations | `humantime` 2.4.0 | 1.08 |
<!-- /speed -->

## Differences from the crate

Fractional durations are computed exactly. The limit is about 292 years, what an `i64` of nanoseconds can hold.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
