# js_number

Writes numbers the way JavaScript does.

A port of the Rust crate [`ryu-js`](https://crates.io/crates/ryu-js) 1.0.4. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@js_number-v0.1.0 --path pkgs/js_number
```

```blood
js_number.to_str(1e21) // => "1e+21"
js_number.to_fixed(1.005, 2) // => "1.00"
```

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
