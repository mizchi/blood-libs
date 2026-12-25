# atlas

Allocates small rectangles inside a large area, in shelves. Used to gather glyphs or sprites into one texture.

A port of the Rust crate [`etagere`](https://crates.io/crates/etagere) 0.3.1. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@atlas-v0.1.0 --path pkgs/atlas
```

```blood
let sheet = atlas.Atlas.new(256, 256)
let .Some(glyph) = sheet.allocate(10, 14) else { assert false; return }
let .Some(next) = sheet.allocate(20, 16) else { assert false; return }
(next.rect.x, next.rect.y) // => (10, 0)
sheet.free(glyph.id) // => true
```

## Differences from the crate

Rectangles go to the same places as with `AtlasAllocator` in the Rust version. There is no `BucketedAtlasAllocator`. A shelf exactly 65535 high can be used too (not in the Rust version).

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
