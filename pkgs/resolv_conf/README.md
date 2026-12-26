# resolv_conf

Reads `/etc/resolv.conf`: which name servers to ask, and how.

A port of the Rust crate [`resolv-conf`](https://crates.io/crates/resolv-conf) 0.7.6. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@resolv_conf-v0.1.1 --path pkgs/resolv_conf
```

```blood
let config = resolv_conf.parse("nameserver 1.1.1.1\nsearch corp.example\noptions ndots:2 rotate")?
config.servers[0].address.text() // => "1.1.1.1"
config.suffixes() // => ["corp.example"]
(config.ndots, config.has(.Rotate)) // => (2, true)
let (_, problems) = resolv_conf.read("nameserver x")
problems[0].line // => 1
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | One file of 12 lines | `resolv-conf` 0.7.6 | 1.21 |
<!-- /speed -->

## Differences from the crate

Line numbers start at 1 (the crate starts at 0). Interface names with characters other than letters and digits are accepted, as in `fe80::1%br-lan`. There is nothing to derive the domain from the host name.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
