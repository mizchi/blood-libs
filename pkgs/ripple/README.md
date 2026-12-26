# ripple

Keeps derived values up to date, and recomputes only what a change can affect. A port of the MoonBit library [mizchi/ripple](https://github.com/mizchi/ripple) 0.1.4.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@ripple-v0.1.0 --path pkgs/ripple
```

```blood
@derive(Copy, Eq, Hash)
enum Key { Price, Count, Total }

impl ripple.Query<u64> for Key {
    fn compute(key: Key, mut db: ripple.Database<Key, u64>) -> u64 fails { ripple.Error } {
        match key {
            .Total => (db.get(.Price) ?? 0) * (db.get(.Count) ?? 0)
            _ => db.get(key) ?? 0
        }
    }
}

let db = ripple.Database.new<Key, u64>()
let _ = db.set(.Price, 120)?
let _ = db.set(.Count, 3)?
db.fetch(.Total)? // => 360
let _ = db.set(.Count, 3)?
db.fetch(.Total)? // => 360
db.calls(.Total) // => 1
```

## Seeing how much ripple recomputes

`just ripple` updates the inputs 7 times. [The demo](../../cli/ripple.blood) picks one of a left and a right input (Pick), divides it by 10 into an integer (Decade), and multiplies that by 10 (Total). The first column of the CSV is the result, and the others are how many times each query has run so far.

```csv
value,pick,decade,total
10,1,1,1
10,1,1,1
10,2,2,1
20,3,3,2
20,4,4,2
20,4,4,2
30,5,5,3
```

The third update changes the left input from 10 to 11. Decade is recomputed but is still 1, so Total does not run again. The fifth switches to the right input, so updating the left one in the sixth runs no query at all.

For the `Database<K, V>` of [`ripple`](ripple.blood), the key type implements `Query<V>`. `set` updates an input and `fetch` gets a result. Each `get` and `fetch` called inside `compute` is checked the next time. The value of a query must depend only on the inputs and child queries it reads. Writing during a computation returns `WriteDuringQuery`, and a circular reference returns `Cycle`.

One database has a single key type and a single value type. Of the original, these are not ported: fallback values for cycles, interning of values, gathering diagnostics, and skipping checks by durability.

## Speed

With the original in MoonBit as 1, updating one input and getting a query two levels deep is 6.26 (Apple M5): above 1, the port is faster. [How it was measured](../../bench/PORTS.md#ripple-and-parquet).

## Licence

MIT. See [LICENSE](LICENSE).
