# iso8601

- `iso8601`: Reads ISO 8601 dates (calendar, week and ordinal), times and durations. Dates are returned as `std.time.Date`.
- `ixdtf`: Reads date-times with the annotations of RFC 9557 (time zone, calendar). In the same module as iso8601.

Ports of the Rust crates [`ixdtf`](https://crates.io/crates/ixdtf) 0.6.7 and [`iso8601`](https://crates.io/crates/iso8601) 0.6.6. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@iso8601-v0.1.1 --path pkgs/iso8601
```

## iso8601

```blood
iso8601.parse("2024-W01-1")?.date == iso8601.parse("20240101")?.date // => true
let d = iso8601.parse_duration("P1DT1.5H")?
(d.days, d.hours, d.minutes) // => (1, 1, 30)
let twice = iso8601.Duration { days: 2 * d.days, ..d }
twice.text() // => "P2DT1H30M"
```

Differences: Week and ordinal dates are checked against the calendar and become ordinary dates. Errors: anything left over at the end, a date with only some of its separators, hour 24, and a time with a fraction on a unit above seconds. There are no durations in the form `P0003-06-04T12:30:05`.

## ixdtf

```blood
let m = iso8601.parse("2024-05-01T10:00+09:00[Asia/Tokyo][u-ca=japanese]")?
m.zone // => .Some(iso8601.Zone { name: "Asia/Tokyo", critical: false })
m.calendar // => .Some("japanese")
m.timestamp().map({ move t => std.time.format_rfc3339(t) }) // => .Some("2024-05-01T01:00:00Z")
```

Differences: Unknown annotations go into `tags`, and are an error if marked with `!` (they cannot be handled by a function of your own as in the crate). `parse_time` takes even `1030`, which could also be a month and day, as a time. There are no forms with only a year and month or only a month and day. UTF-16 input is not supported.

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `parse` | 1,000 moments | `ixdtf` 0.6.7 | 1.09 |
<!-- /speed -->

## Licence

MIT and Unicode-3.0. The copyright notices of the originals are in [LICENSE](LICENSE).
