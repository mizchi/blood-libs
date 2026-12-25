# humantime

Reads and writes durations such as `1h 30m`.

A port of the Rust crate [`humantime`](https://crates.io/crates/humantime) 2.4.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@humantime-v0.1.0 --path pkgs/humantime
```

```blood
humantime.parse("1h 30m")?.ns // => 5400000000000
humantime.format(std.time.seconds(90061)) // => "1day 1h 1m 1s"
```

## Differences from the crate

Fractional durations are computed exactly. The limit is about 292 years, what an `i64` of nanoseconds can hold.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
