# selectors

Finds nodes in a tree with CSS selectors. Any tree that implements `Tree` will do.

A port of the Rust crate [`selectors`](https://crates.io/crates/selectors) 0.38.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@selectors-v0.1.0 --path pkgs/selectors
```

```blood
let list = selectors.parse("#a .b[c] > d:is(e, #f)")?
list[0].specificity() // => (2, 2, 1)
selectors.matches(selectors.parse("li:first-child + li:not(.x)")?, Items {}, 2) // => true
priv struct Items {}
impl selectors.Tree for Items {
    // Node 0 is the ul, and nodes 1 to 3 are the li inside it.
    fn html(_: Items) -> bool { true }
    fn name(_: Items, node: u64) -> str { if node == 0 { "ul" } else { "li" } }
    fn attribute(_: Items, _: u64, _: str) -> Option<str> { .None }
    fn parent(_: Items, node: u64) -> Option<u64> { if node == 0 { .None } else { .Some(0) } }
    fn first_child(_: Items, node: u64) -> Option<u64> { if node == 0 { .Some(1) } else { .None } }
    fn next(_: Items, node: u64) -> Option<u64> { if node == 0 || node == 3 { .None } else { .Some(node + 1) } }
    fn previous(_: Items, node: u64) -> Option<u64> { if node < 2 { .None } else { .Some(node - 1) } }
    fn has_text(_: Items, _: u64) -> bool { false }
}
```

## Differences from the crate

Of namespaces, only `*|` is read. States such as `:hover` and pseudo-elements are not read (the same as scraper). Mismatched kinds of brackets inside `:is` make the whole selector invalid, as the specification says.

## Licence

MPL-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
