# demangle

Turns Rust symbol names back into readable form. Both the legacy and the v0 scheme.

A port of the Rust crate [`rustc-demangle`](https://crates.io/crates/rustc-demangle) 0.1.28. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@demangle-v0.1.1 --path pkgs/demangle
```

```blood
demangle.demangle("_RNvCskwGfYPst2Cb_3foo3bar") // => .Some("foo::bar")
demangle.demangle_all("at _ZN4core3fmt5write17h0123456789abcdefE+0x10") // => "at core::fmt::write+0x10"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `demangle` | 1,000 symbols, old and new | `rustc-demangle` 0.1.28 | 1.35 |
<!-- /speed -->

## Differences from the crate

A broken back reference or nesting that is too deep gives `.None`, not a half-finished name.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
