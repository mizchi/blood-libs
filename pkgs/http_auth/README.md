# http_auth

Reads `WWW-Authenticate` and makes the answers for Basic and Digest (MD5, SHA-256, `-sess`, `auth-int`, `userhash`).

A port of the Rust crate [`http-auth`](https://crates.io/crates/http-auth) 0.1.10. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@http_auth-v0.1.1 --path pkgs/http_auth
```

```blood
let r = http_auth.Request { method: "GET", uri: "/", user: "Aladdin", password: "open sesame" }
http_auth.respond("Basic realm=\"x\"", r, "")? // => "Basic QWxhZGRpbjpvcGVuIHNlc2FtZQ=="
http_auth.parse("Digest realm=\"x\", nonce=\"1\"")?[0].param("nonce") // => .Some("1")
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 500 headers | `http-auth` 0.1.10 | 1.52 |
<!-- /speed -->

## Differences from the crate

A token68, as in `Negotiate YII=`, can be read. `auth-int` uses the hash of the body (the crate uses the body itself, which does not match RFC 7616). SHA-512-256 is not in `std` and is not supported. The caller passes the `cnonce`.

## Licence

MIT. The copyright notices of the original are in [LICENSE](LICENSE).
