# spdx

Reads licence expressions and checks whether the licences you accept are enough. Names and properties can be looked up in the list too.

A port of the Rust crate [`spdx`](https://crates.io/crates/spdx) 0.13.8. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@spdx-v0.1.1 --path pkgs/spdx
```

```blood
let e = spdx.parse("MIT OR (Apache-2.0 WITH LLVM-exception AND BSD-3-Clause)")?
e.allows([spdx.term("MIT")?]) // => true
"${spdx.parse("Apache 2.0/GPL-2.0+", true)?}" // => "Apache-2.0 OR GPL-2.0-or-later"
let .Some(isc) = spdx.license("isc") else { assert false; return }
isc.name // => "ISC License"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `allows` | Parse and decide 500 expressions | `spdx` 0.13.8 | 1.34 |
<!-- /speed -->

## Differences from the crate

Upper and lower case in names are the same (as in the standard). An empty name after `LicenseRef-` is an error. `GNU GPL v2` in lenient reading is GPL-2.0 (GPL-3.0 in the crate). There are no licence texts, and no detection from a text.

## Licence

Apache-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
