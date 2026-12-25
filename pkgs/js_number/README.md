# js_number

Writes numbers the way JavaScript does.

A port of the Rust crate [`ryu-js`](https://crates.io/crates/ryu-js) 1.0.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@js_number-v0.1.1 --path pkgs/js_number
```

```blood
js_number.to_str(1e21) // => "1e+21"
js_number.to_fixed(1.005, 2) // => "1.00"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `format` | 10,000 numbers | `ryu-js` 1.0.4 | 1.53 |
<!-- /speed -->

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
