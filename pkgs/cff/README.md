# cff

Reads the glyphs of CFF, the PostScript-flavoured outlines inside OpenType fonts. [`ttf`](../ttf) uses it.

Part of the port of the Rust crate [`ttf-parser`](https://crates.io/crates/ttf-parser) 0.25.1. Written for [Blood](https://blood-lang.org/) 0.0.22. The packages that need it bring it along, so there is usually no need to add it yourself.

```sh
blood pkg add github:mizchi/blood-playground@cff-v0.1.0 --path pkgs/cff
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
