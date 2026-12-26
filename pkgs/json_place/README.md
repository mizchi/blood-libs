# json_place

Points at places inside a JSON value by position. Unlike `std.json.Value.get`, nothing is copied on the way. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The packages that need it bring it along, so there is usually no need to add it yourself.

```sh
blood pkg add github:mizchi/blood_libs@json_place-v0.1.0 --path pkgs/json_place
```

## Speed

Not measured on its own. It is part of what is measured for [`handlebars`](../handlebars#speed) and [`tinytemplate`](../tinytemplate#speed).

## Licence

MIT. See [LICENSE](LICENSE).
