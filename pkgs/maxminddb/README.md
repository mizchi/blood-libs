# maxminddb

Looks up the country or organization of an IP address in `.mmdb` files such as GeoLite2. It can list the networks too.

A port of the Rust crate [`maxminddb`](https://crates.io/crates/maxminddb) 0.34.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@maxminddb-v0.1.1 --path pkgs/maxminddb
```

```blood
// Usually the contents of an .mmdb file. This is a tiny one that says 128.0.0.0/1 is Japan.
let file = b"\x00\x00\x01\x00\x00\x11\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xe1\x48iso_code\x42JP\xab\xcd\xefMaxMind.com".to_vec()
file.push_bytes(b"\xe4\x4anode_count\xa1\x01\x4brecord_size\xa1\x18\x4aip_version\xa1\x04\x5bbinary_format_major_version\xa1\x02")
let found = maxminddb.read(file)?.lookup(std.sys.IpAddr.parse("200.1.2.3")?)?
"${found.address.text()}/${found.prefix}" // => "128.0.0.0/1"
let .Some(place) = found.value else { assert false; return }
(place.get("iso_code") is .Some(.Text("JP"))) // => true
```

If you need only one part of the record, `lookup_path` skips the rest. In the scene measured below it is about three times as fast as `lookup`:

```blood excerpt
db.lookup_path(address, ["country", "iso_code"])?
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `lookup` | 1,000 addresses, 200 networks | `maxminddb` 0.34.1 | 1.13 |
<!-- /speed -->

## Differences from the crate

Values are returned as `Value`, without a type chosen beforehand. `lookup_path` reads one part of a record, where the crate would take a struct with only that field. There is no check of the file (`verify`).

## Licence

ISC. The copyright notice of the original is in [LICENSE](LICENSE).
