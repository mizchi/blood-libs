# cfb

Reads and writes compound files (the container of DOC, XLS, MSG and MSI).

A port of the Rust crate [`cfb`](https://crates.io/crates/cfb) 0.17.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@cfb-v0.1.0 --path pkgs/cfb
```

```blood
let w = cfb.Writer.new()
w.add_stream("Data/short", b"hello".to_vec())?
let f = cfb.read(w.finish(false))?
f.stream("/data/SHORT")? // => b"hello".to_vec()
f.entries.len() // => 3
```

## Differences from the crate

Takes and makes whole files. An open file cannot be changed in part, and nothing can be deleted. Faults that do no harm to reading (the order of siblings, colours and so on) are let through, and there is no strict check like `open_strict` in the crate. Storages can be up to 100 deep.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
