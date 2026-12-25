# http_text

Small pieces that HTTP headers, mail and URLs share: tokens and quoted strings (RFC 9110), `%41` and Base64. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The packages that need it bring it along, so there is usually no need to add it yourself.

```sh
blood pkg add github:mizchi/blood_libs@http_text-v0.1.0 --path pkgs/http_text
```

## Speed

Not measured on its own. It is part of what is measured for [`mail`](../mail#speed), [`data_url`](../data_url#speed) and [`http_auth`](../http_auth#speed), among others.

## Licence

MIT. See [LICENSE](LICENSE).
