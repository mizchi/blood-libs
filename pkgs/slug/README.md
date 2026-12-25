# slug

Makes a name for a URL out of a title.

A port of the Rust crate [`slug`](https://crates.io/crates/slug) 0.1.6. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@slug-v0.1.0 --path pkgs/slug
```

```blood
slug.slugify("  Hello, Wörld! 日本 2024") // => "hello-world-ri-ben-2024"
```

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
