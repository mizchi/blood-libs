# packed

Integer tables written as text and unpacked while compiling, so that the program carries plain arrays. The tables of characters in the other packages use it. It is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The packages that need it bring it along, so there is usually no need to add it yourself.

```sh
blood pkg add github:mizchi/blood_libs@packed-v0.1.0 --path pkgs/packed
```

## Speed

The work is done while compiling, so it takes no time at run time.

## Licence

MIT. See [LICENSE](LICENSE).
