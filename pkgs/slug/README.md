# slug

Makes a name for a URL out of a title.

A port of the Rust crate [`slug`](https://crates.io/crates/slug) 0.1.6. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@slug-v0.1.1 --path pkgs/slug
```

```blood
slug.slugify("  Hello, Wörld! 日本 2024") // => "hello-world-ri-ben-2024"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `slugify` | Titles in many scripts, 32 KiB in all | `slug` 0.1.6 | 0.90 |
<!-- /speed -->

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
