# Proposals for Blood itself

Things that the ports in this repository would gain from, but that only [Blood](https://github.com/anomalyco/blood) can change. This is a note for whoever carries on with it.

**Nothing here has been posted yet** (26 December 2026). The session that wrote it could read the upstream repository but not write to it. Upstream takes issues, but no pull requests from outside.

## Ready to post

| What | Where | Text |
| --- | --- | --- |
| `s.chars()` is slow on text that isn't ASCII | A new issue. A search on 26 December found none | [`str-chars.md`](str-chars.md) |
| `push_u32_le` and the like are slow | A comment on [#2467](https://github.com/anomalyco/blood/issues/2467), about loops of `push` | [`vec-push.md`](vec-push.md) |
| A third of a small `.wasm` is unrolled loops of `std` | A new issue. Nobody has searched for one yet | [`small-wasm.md`](small-wasm.md) |

Each file is the text as it should appear, so it can be posted as it is:

```bash
gh issue create --repo anomalyco/blood --title '[std] `for c in s.chars()` takes 4 times as long as decoding by hand on Japanese text' --body-file docs/upstream/str-chars.md
```

```bash
gh issue create --repo anomalyco/blood --title '[std] Unrolled loops make up a third of small WebAssembly modules at `--opt z`' --body-file docs/upstream/small-wasm.md
```

```bash
gh issue comment 2467 --repo anomalyco/blood --body-file docs/upstream/vec-push.md
```

Before posting:

1. If there is a newer release than 0.0.23, run the programs in the texts again and update the numbers. Upstream has since changed how small functions of the standard library are inlined ([#5671](https://github.com/anomalyco/blood/pull/5671), [#6897](https://github.com/anomalyco/blood/pull/6897)), so part of it may be better already.
2. Search for `chars` once more, in case somebody has reported it. For `small-wasm.md`, search for `wasm size` and `opt z`. [The measurements](../blood-wasm-size.md) can be repeated with `just wasm-size`.
3. Read the comments on #2467. The two that were there suggest a single check of the capacity before the loop, and note that it wouldn't work for comprehensions. The text here is written to add to that.

Afterwards, put the links here and take out the texts.

## Could be added to open issues

No text has been written for these.

| Issue | What we could add |
| --- | --- |
| [#5126](https://github.com/anomalyco/blood/issues/5126), a public AES block cipher | `aes`, `cipher` and `gcm_siv` run at 0.09 to 0.22 times the speed of their crates. See below |
| [#234](https://github.com/anomalyco/blood/issues/234), const generics | [`smallvec`](../../pkgs/smallvec/smallvec.blood) has one `impl` for each array length |
| [#2904](https://github.com/anomalyco/blood/issues/2904), the module name of a WebAssembly import | It matters for [`wasm_bind`](../../pkgs/wasm_bind) and [`wit_bind`](../../pkgs/wit_bind) |

For AES:

- **Encrypting one block** may not need a new intrinsic. The standard library already has `try_crypto_aes_ctr_xor`, which is private. With the block as the counter and 16 zero bytes as the input, the result is the encrypted block. It also takes the key schedule of AES-192. This comes from reading the source and has not been tried.
- **Decrypting** needs something new. CBC and key wrapping depend on it.
- **Many blocks in one call** matter as much. CTR with other counters, GCM-SIV and decryption in CBC are only fast when several blocks are in flight at once.

## Could be a new issue

- **`u128`.** Random number generators and hashes need the full product of two 64-bit numbers, and have to get it from `mul_hi` or `std.u64.Wide`. How much speed that costs has not been measured. No issue was found.

## Measure again after the next release

Both are changed upstream, but not in 0.0.23.

- **Small functions of the standard library, such as `is_ascii_digit`, stay calls.** A loop over 64 KiB took 119 µs with them and 35 µs with the same comparison written in place. With `--lto thin` both took 34 µs. If this is fixed, the ports no longer need their own `is_digit`.
- **`blood cache prune` leaves `v1/ws` alone** ([#6055](https://github.com/anomalyco/blood/pull/6055)). [The guide](../using-blood.md) describes the old behaviour.

## Already reported, nothing to add

- [#7045](https://github.com/anomalyco/blood/issues/7045): `std.f64.exp` is slower than the one of the C library.
- [#2238](https://github.com/anomalyco/blood/issues/2238): `replace` on a borrowed text is refused with `view_escapes`.
- [#2575](https://github.com/anomalyco/blood/issues/2575): one unbound name hides every type error.
- [#3423](https://github.com/anomalyco/blood/issues/3423): the larger the program, the fewer small functions are inlined.
