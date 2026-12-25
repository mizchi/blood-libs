# plist

Reads and writes the settings files of Apple (plist), both as XML and in binary form.

A port of the Rust crate [`plist`](https://crates.io/crates/plist) 1.11.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@plist-v0.1.1 --path pkgs/plist
```

```blood
let v = plist.parse("<plist version=\"1.0\"><dict><key>幅</key><integer>640</integer></dict></plist>")?
v is .Dict { entries } && entries.get("幅")? is .Int { size: 640, .. } // => true
plist.parse(plist.to_binary(v))? is .Dict { .. } // => true
plist.to_xml(plist.int(-1))?.contains("<integer>-1</integer>") // => true
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse_binary` | 300 records | `plist` 1.11.0 | 0.95 |
| `parse_xml` | 300 records | `plist` 1.11.0 | 0.92 |
| `write_binary` | 300 records | `plist` 1.11.0 | 1.32 |
<!-- /speed -->

## Differences from the crate

The old text form (ASCII) is not read. Malformed XML, and characters that XML cannot hold, are errors. A binary file that points to the same part so often that it swells enormously is refused as well.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
