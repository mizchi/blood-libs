# version

Compares version numbers that have no fixed form.

A port of the Rust crate [`version-compare`](https://crates.io/crates/version-compare) 0.2.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@version-v0.1.1 --path pkgs/version
```

```blood
version.compare("1.2-rc.10", "1.2")? // => .Less
version.compare("2.10", "2.9.1")? // => .Greater
version.compare("1.2.3", "1.2.9", version.Options { max_depth: .Some(2) })? // => .Equal
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `compare` | 1,000 pairs | `version-compare` 0.2.2 | 3.80 |
<!-- /speed -->

## Differences from the crate

The crate skips a number paired with letters instead of comparing them, so its order is not transitive (1.2 = 1.a = 1.3). Here letters come before numbers. Numbers can have any number of digits.
There is no `gnu_ordering`.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
