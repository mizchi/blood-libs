# resolv_conf

Reads `/etc/resolv.conf`: which name servers to ask, and how.

A port of the Rust crate [`resolv-conf`](https://crates.io/crates/resolv-conf) 0.7.6. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@resolv_conf-v0.1.0 --path pkgs/resolv_conf
```

```blood
let config = resolv_conf.parse("nameserver 1.1.1.1\nsearch corp.example\noptions ndots:2 rotate")?
config.servers[0].address.text() // => "1.1.1.1"
config.suffixes() // => ["corp.example"]
(config.ndots, config.has(.Rotate)) // => (2, true)
let (_, problems) = resolv_conf.read("nameserver x")
problems[0].line // => 1
```

## Differences from the crate

Line numbers start at 1 (the crate starts at 0). Interface names with characters other than letters and digits are accepted, as in `fe80::1%br-lan`. There is nothing to derive the domain from the host name.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
