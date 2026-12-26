# suffix_array

Sorts all endings of a text. With that, any piece of the text is found by a binary search.

A port of the Rust crate [`divsufsort`](https://crates.io/crates/divsufsort) 2.0.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@suffix_array-v0.1.0 --path pkgs/suffix_array
```

```blood
let s = suffix_array.SuffixArray.new("banana")
s.view_of().to_vec() // => [5, 3, 1, 0, 4, 2]
s.count("an") // => 2
s.contains("nab") // => false
s.longest_repeat() // => (1, 3)
let (wound, row) = suffix_array.wind("banana")
let back = suffix_array.unwind(wound, row) ?? []
std.text.from_utf8(back)? // => "banana"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `sort` | Sort the suffixes of a text of 100 KB | `divsufsort` 2.0.0 | 1.19 |
<!-- /speed -->

## Differences from the crate

The order of the endings is the same, but it is found in another way: by SA-IS, whose time grows evenly with the length for any text. The crate translates `libdivsufsort` from C.

Searching, `shared` (how much each ending has in common with the one before it), `longest_repeat`, and `wind` and `unwind` (the Burrows-Wheeler transform and its inverse) are new.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
