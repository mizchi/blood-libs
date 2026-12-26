# sourcemap

Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original.

A port of the Rust crate [`sourcemap`](https://crates.io/crates/sourcemap) 9.3.2. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@sourcemap-v0.1.1 --path pkgs/sourcemap
```

```blood
let m = sourcemap.parse("{\"version\":3,\"sources\":[\"a.ts\"],\"names\":[\"add\"],\"mappings\":\"AAAA,GAAGA\"}")?
let found = m.lookup(0, 5) ?? fail std.NotFound {}
(found.column, found.origin) // => (3, .Some(sourcemap.Origin { source: 0, line: 0, column: 3, name: .Some(0) }))
m.names[0] // => "add"
sourcemap.find_url("f()\n//# sourceMappingURL=out.js.map") // => .Some("out.js.map")
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `lookup` | 1,000 places among 3,000 mappings | `sourcemap` 9.3.2 | 1.45 |
| `parse` | 3,000 mappings | `sourcemap` 9.3.2 | 2.01 |
<!-- /speed -->

## Differences from the crate

A map divided into `sections` is merged into one when read. A `null` source is `.None`, not an empty name. A version other than 3, characters outside Base64, negative positions and numbers that do not fit in 32 bits are errors. There are no `rangeMappings`, no `debugId`, no extensions for Hermes and RAM bundles, no composing of two maps and no guessing of the original function names.

## Licence

BSD-3-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
