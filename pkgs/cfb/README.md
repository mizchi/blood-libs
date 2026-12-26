# cfb

Reads and writes compound files (the container of DOC, XLS, MSG and MSI).

A port of the Rust crate [`cfb`](https://crates.io/crates/cfb) 0.17.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@cfb-v0.1.0 --path pkgs/cfb
```

```blood
let w = cfb.Writer.new()
w.add_stream("Data/short", b"hello".to_vec())?
let f = cfb.read(w.finish(false))?
f.stream("/data/SHORT")? // => b"hello".to_vec()
f.entries.len() // => 3
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `read` | 40 streams, 105 KiB | `cfb` 0.17.0 | 1.63 |
<!-- /speed -->

## Differences from the crate

Takes and makes whole files. An open file cannot be changed in part, and nothing can be deleted. Faults that do no harm to reading (the order of siblings, colours and so on) are let through, and there is no strict check like `open_strict` in the crate. Storages can be up to 100 deep.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
