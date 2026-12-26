# multipart

Reads multipart/form-data, which browsers use to send files.

A port of the Rust crate [`multer`](https://crates.io/crates/multer) 3.1.0. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@multipart-v0.1.1 --path pkgs/multipart
```

```blood
multipart.boundary("multipart/form-data; boundary=x") // => .Some("x")
let form = "--x\r\nContent-Disposition: form-data; name=\"f\"; filename=\"a.txt\"\r\n\r\nこんにちは\r\n--x--"
let field = multipart.parse(form, "x")?[0]
field.file_name // => .Some("a.txt")
field.text() // => "こんにちは"
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 10 files, 64 KiB in all | `multer` 3.1.0 | 1.66 |
<!-- /speed -->

## Differences from the crate

Reads everything at once (there is no API for reading bit by bit). The first boundary counts only at the start of a line, and `filename=` inside quotes is not picked up.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
