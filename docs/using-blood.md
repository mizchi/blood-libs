# What it is like to use Blood

Notes from writing about 108,000 lines of Blood, first on 0.0.22 and now on 0.0.23, in this repository: a KV store, a rewrite of SQLite, physics engines, a Wasm runtime, and ports of 172 crates and 4 MoonBit libraries. They cover what helped, what got in the way, how to design for the language, and how to make code fast.

**In short.** Blood is at its best for libraries and tools that read untrusted bytes, have to be right, and have to be fast. Failures and side effects are part of a function's signature, so crash recovery and parallelism can be tested, not just hoped for. The price is paid at the borders of strings and views, in a few errors that point at the wrong thing, and in features you may expect from Rust that are not there. Good speed is the default. Great speed comes from the same work as in C: laying out data, SIMD, and looking at the machine code.

- [What helps](#what-helps)
- [What gets in the way](#what-gets-in-the-way)
- [Designing for Blood](#designing-for-blood)
- [Making it fast](#making-it-fast)

Most of this code was written by an AI agent (Claude Code), and the error counts below come from its logs. A person may trip over other things. Everything about how the compiler behaves was tried again with small programs on 0.0.23. Speeds are from 0.0.22 unless a line says otherwise.

## What helps

**Side effects can be swapped.** A function that touches files says `needs { std.sys.Fs }`, and a test provides a file system in memory. Nothing in the function changes.

```blood
pub fn save_note(dir: str, text: str) needs { std.sys.Fs } fails { std.sys.IoError } {
    std.sys.Fs.make_dir_all(dir)?
    std.sys.write_text("$dir/note.txt", text)?
}

test "a note can be read back" {
    provide { std.sys.MemFs } {
        save_note("/notes", "milk")?
        assert std.sys.Fs.read_text("/notes/note.txt")? == "milk"
    }
}
```

This was the most valuable feature here. With `SimDisk` in place of the disk, [the SQLite tests](../pkgs/sqlite/disk_tests.blood) cut the power at every point of a commit and check that either all changes remain or none do. [The KV store](../pkgs/kv_store/kv_tests.blood) is tested in the same way. In most languages, that needs a layer of your own under all file access.

**Failures are in the signature.** `fails { Error }` names what can go wrong, `?` passes it on, and forgetting to handle one is a compile error. For parsers this is a natural fit: a small enum with the position in each variant is enough.

**Mistakes stop the program where they happen.** Arithmetic that overflows and indexes out of range trap, in release builds too, with the file and line. One bug in the port of `mail_word` was a search that started past the end of the input `=?x?q`. It showed up as a trap at that line, not as a wrong result later.

**Everything is one command.** Checking, tests, seeds, fuzzing, sanitizers, benchmarks, a profiler, lint and the manual (`blood guide`) all come with `blood`. After the first check of this repository (18 s), checking again after adding a function took 1.5 s.

**The standard library is wide.** JSON, deflate, Zstandard, cryptography, Unicode, SIMD and thread pools are included. The code here needs only three official packages (`regex`, `verify` and `xml`). The 156 crates ported here are what was left over.

**It can be as fast as good C.** Aggregating 100,000 rows is 18 times as fast as in SQLite, and one step of the rigid bodies takes between a third and a fifth of the time of Box2D and Box3D, on one thread each. Much of that comes from a different design, not from the language. The parts that kept the ordinary design are slower than the original: window functions in SQLite run at 0.26 times its speed. See [SQLITE.md](../pkgs/sqlite/README.md#speed) and [bench/PHYSICS.md](../bench/PHYSICS.md).

## What gets in the way

While the crates were being ported, 366 runs of the tools ended in a refusal by the compiler. These were the most common kinds. One run can count for several.

| Refusal | Runs | What was usually wrong |
|---|---:|---|
| `view_escapes` | 91 | Returning or storing a borrowed part of something |
| `dot_call` | 77 | Calling a method that does not exist, often one known from Rust |
| `type_mismatch` | 73 | Integer widths, and `view T` where `T` is wanted |
| `syntax_error` | 59 | Habits from other languages |
| `unbound_name` | 55 | A wrong name in the standard library |

Most messages come with a fix that works. These are the cases where they did not help, or where nothing warned us.

**Passing part of a `str` makes the result count as borrowed.** `replace` returns a new string, but the compiler treats the result as a view of `t` if the argument was a slice of it.

```blood
pub fn spaced(t: str) -> str { t.replace("+", " ") }             // accepted
pub fn spaced_part(t: str) -> str { t[0..2].replace("+", " ") }  // view_escapes
```

Cloning the result does not always help, but cloning the slice first does. It costs one copy.

```blood
pub fn spaced_part(t: str) -> str {
    let part = t[0..2].clone()
    part.replace("+", " ")
}
```

**One wrong name hides every other error.** Names are resolved for the whole package first. While one is unbound, `--all-errors` shows no type or borrow errors at all. After a large edit, expect several rounds.

**Deep recursion kills the process.** Running out of stack is a `SIGSEGV`, not a failure you can catch. In a development build, a small recursive parser survived 10,000 levels of nesting and crashed at 100,000. Every parser that takes input from outside needs a limit on depth.

**Conversions wrap silently, although arithmetic traps.** `300u64.to_u8()` is 44. Check or clamp first when the value may not fit.

**Code that relies on wrapping has to say so.** Hashes, ciphers and random number generators trap until they are marked with `@overflow(wrap)`. It appears 125 times here.

**Some things are not there.**

| Missing | What was done here |
|---|---|
| Const generics | A trait with one `impl` per array length, as in [smallvec](../pkgs/smallvec/smallvec.blood) |
| `u128` | `mul_hi`, `std.u64.Wide` or `std.bigint` |
| Operators on your own types, such as `a + b` for vectors | Named methods |
| Slice and range patterns in `match` | `if` with `len()`, and guards |
| `any`, `map` and the like on `s.chars()`, and `for` over a `str` | A loop, or `let b: [u8] = s` and a loop over that |

**Small surprises.**

- `"$defs"` inserts the variable `defs`. Write `"$$defs"` for the text. This bites in JSON Schema, shells and templates.
- `equal([3, 3])` with a generic parameter is refused, because nothing gives the numbers a type. Write `[3u64, 3]`.
- A test shares its namespace with functions, so `test "parse"` clashes with `fn parse`. Use a sentence as the name.
- `sin`, `exp` and the like can differ from the C library in the last bit. Allow for it when comparing with another implementation.

**Tests that use services run every time.** Results of pure and seeded tests are cached, but tests with a `provide` run again even if nothing changed. In this repository 191 of the 545 tests ran on every `blood test`, which takes 38 s, against 103 s for the first run (4 cores).

**The build store grows.** Since 0.0.23 it is in `~/.cache/blood`, not in the `.blood` directory of the repository. The old directory is ignored and can be deleted. The cache was 148 MB after the first check of a fresh clone and 649 MB after the first tests. After an afternoon of builds it had reached 4.2 GB. `blood cache prune --max-gb N` limits part of it. What it doesn't see is `v1/ws`, where every folder that was ever built as a workspace keeps about 80 MB. Scripts that build in a new folder each time fill the disk: the tests of [`wit_bind`](../pkgs/wit_bind) left 27 GB there in an afternoon. They now set `BLOOD_CACHE_DIR` to a folder that is deleted afterwards. It must be outside the checkout.

**A new version can refuse code that used to compile.** Moving from 0.0.22 to 0.0.23 took changes to 3 functions here. One of them is in `ndarray`, which was already released, so `ndarray-v0.1.0` does not compile on 0.0.23 and needs a new version. New official packages can also take a name that you use. The HTML parser here was released as `html`, could no longer be added next to the official `http`, and is now called [`html_parser`](../pkgs/html_parser).

**It is easy to believe something wrong.** The notes kept while porting said that conversions trap, that a closure cannot pass on a failure, and that there is no `let … else`. All three were wrong. A test of five lines settles such a question faster than reading.

## Designing for Blood

**Keep effects at the edge.** Of about 108,000 lines, only 164 mention `needs`. Parsing, planning and computing are plain functions from input to output. A thin layer reads files and starts threads.

**Return owned data or positions, not views.** A view is right for looking something up and using it at once. As soon as a result is stored, or lives next to something that changes, borrowing gets hard. [The HTML tree](../pkgs/html_parser/html_parser.blood) is a `Vec` of nodes that refer to each other by index, and functions return indexes. This also avoids an allocation per node.

**Put a limit in every parser.** Count the depth and fail before the stack runs out. Limit the output of decompressors, and the number of steps where the input can ask for a lot of work.

```blood
pub enum Error { TooDeep { at: u64 } }

const MAX_DEPTH: u64 = 128

priv fn depth_of(b: [u8], mut at: u64, depth: u64) -> u64 fails { Error } {
    if depth == MAX_DEPTH { fail .TooDeep { at } }
    if at == b.len() || b[at] != '[' { return depth }
    at += 1
    depth_of(b, mut at, depth + 1)?
}
```

**Let a type remember what was checked.** [`SnapshotView.sorted()`](../pkgs/snapshot/flat_snapshot.blood) checks the order and the text of all keys once and returns a `SortedSnapshotView`. Only that type offers binary search, so later lookups can skip the checks safely.

**Write the plain version first, and keep it.** Next to the SIMD and parallel versions of the image code there is a simple one with the same result, and they are compared. The bulk execution of [SQLite](../pkgs/sqlite/README.md#bulk-execution) goes further: when it meets a case it does not handle, it throws its work away and the row-by-row version starts again. The fast path may then stay small, and only one version decides what the errors are.

**Divide parallel work by the data, not by the number of threads.** If the bands or chunks are the same for any number of threads, so is the result, bit for bit. A test can then compare 1 thread with 4, and a bug can be reproduced.

**Compare with something that is known to be right.** The type checker catches misuse of memory, not a wrong rule. The ports were compared with the original crates on about 1.37 million inputs, SQLite with the recorded results of about 5.9 million cases of sqllogictest, and the two translators of the Wasm runtime with each other on random modules. This found bugs that neither the compiler nor the hand-written tests had shown.

**Use linear types for the few things that must be closed.** [`Store`](../pkgs/kv_store/kv.blood) in the KV store is the only `linear struct` here. Forgetting to close it, or closing it twice, does not compile. For ordinary data, plain ownership is enough.

## Making it fast

Work in this order.

1. **Measure.** `blood bench` for functions, `blood profile ENTRY --lines` for a program. Give each call a different input and use the result, or the work is optimised away.
2. **Do less.** Skip what has not changed, check once, sort once. The largest gains here came from this. Comparing two images in which every pixel changed, with anti-aliasing detection, went from 165 ms to 7.1 ms on one thread, mostly because a cheap test shows that the expensive search is not needed.
3. **Remove copies and allocations.** See the table below.
4. **Let the compiler use SIMD, or write it.** Look at the machine code to see whether it did.
5. **Use threads last**, when a single step takes long enough to pay for them.

[PERFORMANCE.md](../PERFORMANCE.md) goes through steps 1 to 3 with one example.

### What each habit is worth

Medians of 9 runs of [`bench/habits.blood`](../bench/habits.blood), on an Intel Xeon at 2.10 GHz (virtual machine with 4 cores), at `-O3`. This machine is noisy, so read the ratios as rough sizes. Run `just habits-bench` to try it on yours.

| Work | Instead of | Write | ns | Gain |
|---|---|---|---:|---:|
| Copy 4,096 bytes to the output | `push_byte` in a loop | `push_bytes` once | 2,827 → 65 | 44× |
| Add up 4,096 `u64` | Checked `+` | `@overflow(wrap)` | 1,738 → 265 | 6.6× |
| Dot product of 4,096 `f32` | A loop | `f32x8` | 2,562 → 389 | 6.6× |
| Look up 1,000 texts of 64 bytes | `m.get(k)` | `m.get_view(k)` | 13,195 → 2,180 | 6.1× |
| Fill a `Vec` passed as `mut` | `v.push(x)` | Take it, fill it, put it back | 2,564 → 1,631 | 1.6× |
| Fill a new `Vec` with 4,096 `u64` | Start empty | `Vec.with_capacity` | 1,973 → 1,590 | 1.2×, within the noise |
| Count a letter in a `str` | `s.byte(i)` | `let b: [u8] = s` | 2,178 → 2,132 | None |

**Overflow checks stop vectorisation.** The checked sum adds one element at a time, with a conditional jump after each `add`. With `@overflow(wrap)` it becomes `vpaddq` on whole vectors. Use it on small inner functions in which wrapping is right, or in which the size of the input rules out an overflow. Everywhere else, the check is worth its price. Bounds checks mattered much less: in the simple loops tried here, removing them by hand gained nothing.

**Floating point is not vectorised for you.** Adding in a different order changes the rounding, so the compiler keeps the order you wrote. `std.simd` is the way to say that the order does not matter.

**`Map.get` and `Vec.get` copy.** Texts of up to 23 bytes are stored in place, so with short ones the cost stays hidden. Use `get_view` or `v[i]`.

**A loop over a slice of a text copies the slice.** `for c in s[at..].chars()` looks as if it borrowed, but it copies everything from `at` to the end each time. A parser that does this for every token takes time that grows with the square of its input. Giving the slice a name avoids the copy. Reading 1 character at each of 1,000 places in 64 KiB took 1.7 ms with the first form and 2.6 µs with the second, on 0.0.23.

```blood
for c in s[at..].chars() { … }   // copies the rest of `s`

let rest: view str = s[at..]
for c in rest.chars() { … }      // borrows it
```

`std.bytes.of_str(s)` copies the whole text as well. [Comparing the ports with the original crates](../bench/CRATES.md) is what brought this to light: the results were right, only slow.

**Take a buffer out before filling it.** Pushing through a `mut` parameter writes the length back to memory every time. A local variable keeps it in a register.

```blood
priv fn fill(mut v: Vec<u64>, n: u64) {
    let own = std.mem.take(mut v)
    own.clear()
    for i in 0..n { own.push(i) }
    v = move own
}
```

### What brought the ports up to the crates

[The comparison with the crates](../bench/CRATES.md) showed which ports were slow. These are the changes that helped, each with one case where it was measured. The times are from single runs while working on it, so read them as rough sizes.

| Instead of | Write | Case | Before → after |
|---|---|---|---:|
| `s[at..].starts_with(x)`, `s[at..].find(x)` | `s.matches_at(at, x)`, `s.find_from(x, at)`: the slice is a copy of the rest | `winnow` | 845 → 135 µs |
| `std.bytes.of_str(text)` | `let b: [u8] = text`, which borrows | `ron` | 6,522 → 429 µs |
| A table built when it is needed | `const TABLE: [u8; 256] = make_table()`, which is computed when compiling | `cvss` | 1,287 → 109 µs |
| `match v { .List(items) => … items[i] … }` on a value to keep, `opt ?? []` | Borrow: a `match` on a parameter, or `if let` with a view. These forms clone | JSON values | 308 → 151 µs |
| `for c in s.chars()` over text that is mostly ASCII | Go through the bytes, and decode only from 128 up | `caseless` | 0.7 → 1.3 times the speed of the crate |
| A list from a comprehension over a slice | `Vec.with_capacity(n)` and `push`: the comprehension does not reserve | `strsim` | 132 → 85 µs |
| `if c { n += 1 }` in a hot loop | `n += if c { 1 } else { 0 }`: the overflow check keeps the first one a jump | Counting | 264 → 212 µs |
| Error texts with `"${…}"` inside a hot function | A `@cold` function that makes the text | A parser | 109 → 91 µs |
| `std.f64.is_finite`, `std.text.is_ascii_alnum` for every element | The comparison itself, or a table. These are calls | Numbers | 34 → 14 µs |
| `x.min(y)` and `x.max(y)` on `f64` | `if y < x { y } else { x }`, which is one instruction. The methods call `is_nan` | `rtree` | A third of the time |
| `let node = nodes[n]` on a large struct of plain values | Pass `nodes[n]` as a parameter. The `let` copies all of it, 712 bytes here | `rtree` | Part of 0.08 → over 2 times the speed of the crate |
| An exact `ln` for each value | A short series, and the exact one only near an edge | `ddsketch` | 0.5 → 1.1 times the speed of the crate |
| A heap to merge sorted lists | A tournament, with one comparison a level | `itertools` | 0.4 → 0.9 times the speed of the crate |
| Going through text one character at a time to count | `std.simd` masks, 32 bytes at a time | `rope` | 0.07 → 2 times the speed of the crate |
| A new `Vec` for each part, then appended | Write into the output, and fill in the length afterwards | `rlp` | 0.8 → 2.5 times the speed of the crate |
| Reading a Huffman code bit by bit | A table for the next 10 bits, and the slow way only for longer codes | `bzip2` | 2,388 → 1,867 µs |
| One table lookup per byte | Eight tables, and 8 bytes at a time | `crc` | 139 → 32 µs |
| Changing the case of each character while writing | One copy in lower and one in upper case, then whole slices of them. Only for ASCII | `heck` | 409 → 142 µs |
| `sheet.rows[y][x] = c` for each character of a text | Take the row out, write the text, put the row back | `diagnostic` | 4.6 → 4.2 µs |
| A list of children for each node, pushed on a stack | All nodes in one list in the order they are visited, each with the index of its end | `pretty` | 0.6 → 1.0 times the speed of the crate |
| Making a lower-case copy of a name and then looking for it | Look first, and copy only if the text has capitals | `selectors` | 0.6 → 1.1 times the speed of the crate |
| Reading a whole record to use one field | A function that takes the path to the field and skips the rest | `maxminddb` | 0.35 → 1.1 times the speed of the crate |
| `sort_by` with a closure | `sort_by_key`. It takes each key once and sorts pairs of key and index without jumps, and numbers by radix. The closure of `sort_by` is a call for each comparison | Sorting 5,000 pairs | 295 → 41 µs |
| A type with its own `Ord`, and `sort_unstable()` | `sort_by_key` as well. The comparison is inlined only as long as the program sorts that type in one place | Sorting 5,000 pairs, in one place and in two | 102 and 332 → 41 µs |
| `Vec.insert` into a long `Vec` | `insert_copy` if the elements are `Copy`. If not, go once through the rest and swap each element with one that is held. `insert` swaps neighbours | 1,000 inserts at random places | 546 → 109 µs |
| `if` in a binary search | Multiply the step by the result of the comparison, with `.black_box()`. The jump cannot be predicted, and the compiler puts it back without `black_box` | 5,000 searches in 5,000 pairs | 303 → 114 µs |
| A width or a mode as a variable of the inner loop | One `match` outside, with an arm for each value that calls an `@inline(always)` function with a constant | Unpacking bits, `bit_packing` | 6.3 → 3.8 µs |
| A sum in which every vector waits for the one before | Add up inside each vector first, then add the sum so far. `from_array` with `lane` calls becomes a shuffle | `bit_packing` | 3.8 → 2.1 µs |
| `a.wrapping_add(b)` on SIMD vectors | `a + b` in a function with `@overflow(wrap)`. The method can stay a call in a large program, even if it is inlined in a small one | `bit_packing`, among 148 packages | 11.6 → 2.0 µs |
| Return a pair of `u32` from a function in a hot loop | Return one and give the other through a `mut` parameter. The pair is packed into one register, so the next load waits for both | `aho_corasick` | 553 → 455 µs |
| `if c >= 'a' && c <= 'z' { … } else if …` to get the value of a digit | A `const` table with 256 entries, and one value in it that means "not a digit" | `sourcemap` | 238 → 119 µs |
| An enum that can own a `Vec`, cloned onto a stack | A `Copy` enum that holds the index of the parameter | `terminfo` | 223 → 80 µs |
| One pass over all the results for each level | Four levels in one pass, so that each result is loaded and stored a quarter as often | `ndarray` | 12.3 → 8.3 µs |
| `let work: [T; 64] = […]` in a function called for every step | An array the caller makes once and passes as `mut` | `smawk` | 154 → 137 µs |
| `map.remove(key)` and then `map.insert(key, …)` | Only the `insert`, which overwrites | `rangemap` | 975 → 866 µs |
| `if lo < a.lo { 1 } else { 0 }` to carry into the upper half | `a.lo.carrying_add(b.lo, false)` | `rng` | 21.4 → 19.4 µs |
| A sum for each of several tables | All sums in one `u64`, 10 bits each, when they are known to fit | `bzip2` | 11.0 → 10.0 ms |
| `for part in s.split(".")` and a check of each character of each part | One pass with a table of the kinds of characters and a bit for each pair that may not stand together. The slow way only decides which error it is | `email` | 547 → 151 µs |
| Asking for the length of a key once for the hash and again for the comparison | One branch at the start, and the words read there used for both | `interner` | 256 → 196 µs |
| `for n in numbers { w.u16(n) }` into a growing buffer | Four numbers in one `push_u64_le`, as each push checks for room | `borsh` | 29 → 23 µs |

**A closure is only free when it is inlined.** Passed to a generic function that is used in two places of the program, it becomes a call through a pointer: 1.5–2 ns per element, against less than 0.5 ns. The same happens when a closure is called from inside another closure.

**A recursive function keeps the closures it is given as calls.** `smawk` handed a function that computes a cell down through its recursion, and each cell cost two calls. As a loop with its own stack of levels, the compiler could put everything in one place, and it went from 0.63 to 0.84 times the speed of the crate. `@inline(always)` is no way out, because it is refused for a function that calls a closure in several places.

**A `mut` argument stays in memory.** As long as a function that isn't inlined takes `mut x`, every change to `x` is written back. Return the new value, or make the helper `@inline(always)`. For AES in modes where each block depends on the one before, that alone was 6 times as fast.

This matters most for something like a writer, whose position changes with every call. Make its small methods `@inline(always)`, and let the rare step that grows the buffer take the buffer and return it, not the writer. `out.push_u32_le(x)` of the standard library stays a call, so for many small values it pays to make room once, store 8 bytes with `put_u64_le` and move the position by fewer. Together these made writing with `bincode` 1.6 times and with `borsh` 1.9 times as fast.

```blood
@inline(always)
priv fn Writer.put(mut w: Writer, x: u64, size: u64) {
    if w.out.len() - w.at < 8 { w.out = grown(std.mem.replace(mut w.out, [])) }
    w.out.put_u64_le(w.at, x)
    w.at += size
}

@cold
priv fn grown(move out: Vec<u8>) -> Vec<u8> { … }
```

**Copy short texts with two loads that overlap.** From 4 to 7 bytes, load and store the first 4 and the last 4. From 8 to 16, do the same with 8. There is no loop and no call, and names in data are mostly this short.

**A `match` on a number inside a loop is decided again in every round.** `ripemd` picked its function and its tables by the round, 80 times per block. Five calls of an `@inline(always)` function with a constant for the round are twice as fast.

**A branch that depends on the data comes back.** Even when both sides are cheap, the compiler may turn `if a < b { x } else { y }` in a hot loop into a jump, and with random data half of those are guessed wrong. In `itertools.kmerge`, passing the result of the comparison through `black_box` and using it as a mask took 335 → 260 µs. This is a last resort. `@cold` on the rare side is the first thing to try: it gave 120 → 92 µs in `ddsketch`.

**`@inline(always)` can also make things slower.** On the helper that grows a buffer it did, because the rare case then sits in the middle of the loop.

### Look at the machine code

`blood profile ENTRY --fn NAME --asm` shows what a function became. It settled questions that guessing got wrong in both directions. Building an `f32x8` with `from_array` from the lanes of two others was compiled into a single `vunpcklps` in a small test. In [the physics engines](../pkgs/rigid/lanes.blood), which rearrange more vectors at once, the same style was broken up lane by lane and took about 3 times as many instructions, until it was written as `u8x32.swizzle`.

`@inline(always)` helps when a small function is called for every element. In [PERFORMANCE.md](../PERFORMANCE.md#5-try-inlining-where-calls-remain) it saved 25–30%. Measure each use, because it also makes the code larger.

It is not a guarantee. Blood can compile one package as several object files, and a function that lands in another object stays a call even with `@inline(always)`. The split changes with things like the package name: when `rigid` became its own package, two small helpers of the innermost loop became calls and 2D physics took 1.2–2 times as long. `--lto thin` removed the calls. So did writing the two helpers out where they are used, which is what the package does now, because the people who build it may not turn LTO on. After moving code between packages, compare the speed again. The same goes for a new version of Blood. With 0.0.23, 6 of the 201 scenes in [the comparison with the crates](../bench/CRATES.md#how-much-the-version-and-the-options-matter) took 1.5–2.4 times as long as with 0.0.22, from the same source. `--lto thin` undid that for 4 of them.

### Threads

- **Small work does not pay.** In a one-off test on the same machine, splitting a loop into 4 chunks with `par_for_chunks_mut` started to pay at about 15 µs of work. At 600 µs it was about 3 times as fast.
- **Start threads once per step.** Forking for every small phase cost the physics engines 20–60 µs each time. One fork with neighbours waiting for each other was better.
- **Give each thread the same data every time.** When threads took whatever was next, data moved between cores and the total work grew by 20%.

### Make WebAssembly small

[`wasm_bind`](../pkgs/wasm_bind/README.md#size) wrote a module of 48,098 bytes for a handful of functions and two types with `--opt z`. It is 33,809 now, and 29,247 after `wasm-opt`. `--symbols` keeps the names of the functions, so any tool that lists them by size shows where the bytes are. These helped, in this order:

| Change | Bytes |
| --- | ---: |
| `--lto full` in place of `thin`, which is the default for WebAssembly | −6,286 |
| `wasm-opt -Oz` from Binaryen on the finished module | −4,562 |
| One enum for the objects of all types, in place of a generic table for each type, and `@inline(never)` on the functions that use it | −4,231 |
| `from_utf8_slice` where the text is known to be good, in place of `from_utf8_lossy` | −2,165 |
| A key for `std.hot` that the compiler works out. `box_new` brings BLAKE3 along to do it when the program runs | −1,572 |

- **Generic functions are written out again for each type.** This is what makes them fast, and what makes a module grow with every type.
- **Leave SIMD on.** With `BLOOD_CPU=-mno-simd128` the same module took 74,333 bytes in place of 41,812, because the vectors of the standard library are then taken apart lane by lane.
- **Look at what the standard library brings.** A `Map` costs about 6 KB, the check for UTF-8 about 4 KB, and JSON much more.

[How small can WebAssembly from Blood get?](blood-wasm-size.md) measures what is left after that. A standard library with shorter loops would take off another third.

### Keep it fast

- `@budget(max_heap_allocs: 0, max_buffer_copies: 0)` on a helper in a test makes the test fail if someone adds an allocation. Put it on the helper, not on the hot function, because it stops inlining.
- `blood bench --save NAME` and `--compare NAME` compare two versions.
- Write down what did not work as well. [The physics notes](../bench/PHYSICS.md#tried-but-not-adopted) have such a list, and it stops the same idea from being tried again.
