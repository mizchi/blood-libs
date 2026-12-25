# sourcemap

Reads and writes source maps, the tables that lead from places in minified JavaScript or CSS to the original.

A port of the Rust crate [`sourcemap`](https://crates.io/crates/sourcemap) 9.3.2. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@sourcemap-v0.1.0 --path pkgs/sourcemap
```

```blood
let m = sourcemap.parse("{\"version\":3,\"sources\":[\"a.ts\"],\"names\":[\"add\"],\"mappings\":\"AAAA,GAAGA\"}")?
let found = m.lookup(0, 5) ?? fail std.NotFound {}
(found.column, found.origin) // => (3, .Some(sourcemap.Origin { source: 0, line: 0, column: 3, name: .Some(0) }))
m.names[0] // => "add"
sourcemap.find_url("f()\n//# sourceMappingURL=out.js.map") // => .Some("out.js.map")
```

## Differences from the crate

A map divided into `sections` is merged into one when read. A `null` source is `.None`, not an empty name. A version other than 3, characters outside Base64, negative positions and numbers that do not fit in 32 bits are errors. There are no `rangeMappings`, no `debugId`, no extensions for Hermes and RAM bundles, no composing of two maps and no guessing of the original function names.

## Licence

BSD-3-Clause. The copyright notice of the original is in [LICENSE](LICENSE).
