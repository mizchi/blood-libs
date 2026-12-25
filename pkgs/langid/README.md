# langid

Reads language tags such as `zh-Hant-TW` (BCP 47), writes them in canonical form, matches them, and fills in the missing parts (CLDR 44).

A port of the Rust crate [`unic-langid`](https://crates.io/crates/unic-langid) 0.9.6. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@langid-v0.1.0 --path pkgs/langid
```

```blood
let tag = langid.parse("ZH_tw")?
"$tag" // => "zh-TW"
"${tag.maximize()}" // => "zh-Hant-TW"
"${langid.parse("en-Latn-US")?.minimize()}" // => "en"
langid.parse("zh")?.matches(tag) // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | Parse and maximise 1,000 tags | `unic-langid` 0.9.6 | 0.27 |
<!-- /speed -->

## Differences from the crate

Variants that the standard does not allow, such as those in `en-US-abcd` or `en-1$$$`, are refused, though the Rust version accepts them. When a tag cannot be made shorter, `minimize`
returns it with its parts filled in, not as it was (`und-Elba-US` gives `sq-Elba-US`). `region` is a reserved word in Blood, so it is called `territory`.
There is nothing to tell the direction of the script.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
