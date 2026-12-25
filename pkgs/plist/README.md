# plist

Reads and writes the settings files of Apple (plist), both as XML and in binary form.

A port of the Rust crate [`plist`](https://crates.io/crates/plist) 1.11.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@plist-v0.1.0 --path pkgs/plist
```

```blood
let v = plist.parse("<plist version=\"1.0\"><dict><key>幅</key><integer>640</integer></dict></plist>")?
v is .Dict { entries } && entries.get("幅")? is .Int { size: 640, .. } // => true
plist.parse(plist.to_binary(v))? is .Dict { .. } // => true
plist.to_xml(plist.int(-1))?.contains("<integer>-1</integer>") // => true
```

## Differences from the crate

The old text form (ASCII) is not read. Malformed XML, and characters that XML cannot hold, are errors. A binary file that points to the same part so often that it swells enormously is refused as well.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
