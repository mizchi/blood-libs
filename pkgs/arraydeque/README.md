# arraydeque

A queue with two ends and a fixed capacity. When it is full, a push gives the element back or pushes one out at the other end.

A port of the Rust crate [`arraydeque`](https://crates.io/crates/arraydeque) 0.5.1. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@arraydeque-v0.1.0 --path pkgs/arraydeque
```

```blood
let last: arraydeque.ArrayDeque<u64> = arraydeque.ArrayDeque.new(3)
for x in 1..=3 { let _ = last.push_back(x) }
assert last.push_back(4) == .Some(4)
assert last.force_back(4) == .Some(1)
assert last.pop_front() == .Some(2)
last.linearize() // => [3, 4]
```

## Differences from the crate

- The capacity is an argument of `new`, not part of the type. The storage grows up to it as it is needed.
- `push_back` and `force_back` are two methods. The crate has one method, and the type of the queue decides what it does.
- The element type needs `Default`, because free places hold a default value.
- `drain` and ranges of iterators are not there: use `views`, which returns the two parts as slices.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
