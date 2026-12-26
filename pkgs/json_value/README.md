# json_value

Compares JSON values by what they mean: `1.0` equals `1`, and the order of keys does not matter. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The packages that need it bring it along, so there is usually no need to add it yourself.

```sh
blood pkg add github:mizchi/blood_libs@json_value-v0.1.1 --path pkgs/json_value
```

## Speed

Not measured on its own. It is part of what is measured for [`json_schema`](../json_schema#speed) and [`jsonpath`](../jsonpath#speed).

## Licence

MIT. See [LICENSE](LICENSE).
