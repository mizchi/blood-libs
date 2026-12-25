# priority_queue

A priority queue whose waiting items can be found by key, given another priority or removed.

A port of the Rust crate [`priority-queue`](https://crates.io/crates/priority-queue) 2.7.0. Written for [Blood](https://blood-lang.org/) 0.0.22.

```sh
blood pkg add github:mizchi/blood-playground@priority_queue-v0.1.0 --path pkgs/priority_queue
```

```blood
let q: priority_queue.PriorityQueue<str, u64> = priority_queue.PriorityQueue.new()
let _ = q.push("mail", 3)
let _ = q.push("backup", 1)
q.change("backup", 10) // => .Some(1)
q.pop() // => .Some(("backup", 10))
```

## Differences from the crate

There is no `DoublePriorityQueue`, which takes from both ends.

## Licence

MPL-2.0. The copyright notice of the original is in [LICENSE](LICENSE).
