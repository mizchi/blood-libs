# flatbuffers

Reads and writes [FlatBuffers](https://flatbuffers.dev/). The code and the `.fbs` schema are generated from Blood structs with `@derive`. It is written from the format, and is not a port of a crate.

Written for [Blood](https://blood-lang.org/) 0.0.23. The `just` commands here run in a checkout of [the repository](https://github.com/mizchi/blood_libs).

```sh
blood pkg add github:mizchi/blood_libs@flatbuffers-v0.1.0 --path pkgs/flatbuffers
```

```blood
@derive(flatbuffers.FlatBuffers, Eq)
pub struct Entry { pub key: str, pub value: str }

@derive(flatbuffers.FlatBuffers, Eq)
@flatbuffers.FlatBuffers(fbs_namespace: "Example", identifier: "EXMP", extension: "exmp")
pub struct Entries { pub revision: u64 = 0, pub entries: Vec<Entry> }

let value = Entries { entries: [Entry { key: "name", value: "Blood" }] }
let id = flatbuffers.FlatBuffers.file_identifier<Entries>()
let bytes = flatbuffers.encode(value, id)?
flatbuffers.decode<Entries>(bytes.view_of(), id)? == value // => true
let fbs = flatbuffers.FlatBuffers.schema<Entries>() // the .fbs, for flatc
```

## Generating the .fbs, reading and writing from structs

[`Entry` and `Snapshot`](../snapshot/flat_snapshot.blood) are where the schema is defined. With `@derive`, [a deriver written in Blood](flat_derive.blood) reads the types and defaults at compile time, and generates [the text of the .fbs](flat_schema.blood) from the same information as `read_table` and `write_table`.

```blood excerpt
@derive(flatbuffers.FlatBuffers, std.Json, Eq)
@std.Json(deny_unknown_fields)
@flatbuffers.FlatBuffers(fbs_namespace: "BloodLibs.KV", identifier: "BKVS", extension: "bkvs")
pub struct Snapshot {
    pub revision: u64 = 0
    pub entries: Vec<Entry>
}
```

Given a root type, the tables it refers to are also written, once each. The namespace, the 4-byte identifier and the extension come from the attributes of the root type. Reading and writing `Snapshot` as binary data takes the identifier from the same attributes.

```blood excerpt
let fbs = flatbuffers.FlatBuffers.schema<Snapshot>()
let id = flatbuffers.FlatBuffers.file_identifier<Snapshot>()
let bytes = flatbuffers.encode(value, id)?
let restored = flatbuffers.decode<Snapshot>(bytes.view_of(), id)?
```

| Field in Blood | In the .fbs | Rules for reading and writing |
|---|---|---|
| `u64` | `ulong` | Uses a default given as an integer literal, or 0 if there is none. A value equal to the default is not written |
| `str` | `string (required)` | Required. Empty strings are stored too |
| `Vec<T>` | `[T] (required)` | Required. The element type needs `FlatBuffers` too |

After changing a type, regenerate [the schema to distribute](../../examples/snapshot.fbs) with `just flat-schema`. Generating it needs only Blood. `just flat-test` fails if the saved file differs from the generated text, and passes the generated text to `flatc` if they match.

Fields are numbered from 0 in the order they are declared. Following [the rules for changing a schema](https://flatbuffers.dev/evolution/), [the tests](../snapshot/flat_snapshot_tests.blood) include an example that adds `epoch: u64 = 7` at the end without moving the existing fields. Reading old data with the new type gives an `epoch` of 7. Reading new data with the old type skips the added field.

## Layout specialised at compile time

[`emit_header`](flat_derive.blood) computes the length of the vtable, the length of the fixed part of the body and the position of each reference from the field types, and packs them into little-endian 64-bit constants and a final 32-bit constant. For `Entry`, the 16-bit values `[8, 12, 4, 8]` become one constant, which is written only for the first element of the vector. `just flat-derive` shows the expanded code.

When [writing `Snapshot`](flat_writer.blood), the position of `revision`, which can be left out when it has its default value, starts as 0. The body size and the field position are filled in only when there is a value. Relative offsets, such as those of strings, are filled in once the positions of the children are known. [Reading](flatbuffers.blood) follows [the binary format of FlatBuffers](https://flatbuffers.dev/internals/) and finds positions from the vtable of the input.

## Speed

With the official C++ version as 1, on snapshots of 1,000 to 10,000 entries of 64 bytes (Apple M5). Above 1, this package is faster.

| What is measured | Speed |
| --- | ---: |
| Write | 2.3–2.6 |
| Check, and restore everything | 1.1–1.2 |

[How it was measured](../../bench/README.md).

## Licence

MIT. See [LICENSE](LICENSE).
