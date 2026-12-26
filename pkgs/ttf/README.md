# ttf

Reads the metrics, names, character map and glyph outlines of TrueType and OpenType fonts.

A port of the Rust crate [`ttf-parser`](https://crates.io/crates/ttf-parser) 0.25.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@ttf-v0.1.1 --path pkgs/ttf
```

```blood
let packed = std.enc.base64_decode_vec(b"Y2BkYGBgZwCD5NzEAgiLoQaIpdJzKtOg/GlAbJORmpgC5V8CYrMMoACEy8gBJFQycksqoHwdIMGRk58MkzcB8XMTK6DmM9oACTYQg4GZAeQCHiCPD0g7MjAB+UxgMQhgYmAwNDY9kcLw/z9cjIuBIYVBAVlECaQOiJkYsAAWBuIAM35pRrDhrODQ4mIQZpBjYAgAagIA", .Standard)?
let font = ttf.read(std.compress.deflate.inflate_raw(packed, 1000)?, 0)?
let glyph = font.glyph('A') ?? 0
font.advance(glyph)? // => 512
font.outline(glyph)?[1] // => outline.Segment.Line { x: 200.0, y: 0.0 }
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `outline` | Outlines of 200 characters | `ttf-parser` 0.25.1 | 0.99 |
<!-- /speed -->

## Differences from the crate

It reads cmap, glyf, CFF, kern, name and the metrics tables. Variable fonts are read in their default form, and CFF2 is not read. There is no GSUB or GPOS, and there are no colour or bitmap glyphs, glyph names or vertical metrics. The outline of a blank glyph is empty, not an error. Broken tables are used as far as they can be read. A glyph that swells by using its parts over and over ends in an error. All glyphs of 114 fonts at hand (TrueType and CFF, up to 50,000 glyphs) gave the same outlines as the crate. The outline type is in `outline`, and `cff` reads just the CFF table.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
