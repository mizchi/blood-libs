# primes

Primality tests for 64-bit integers (never wrong), factorization, and detection of perfect powers.

A port of the Rust crate [`primal-check`](https://crates.io/crates/primal-check) 0.3.4. Written for [Blood](https://blood-lang.org/) 0.0.23.

```sh
blood pkg add github:mizchi/blood_libs@primes-v0.1.0 --path pkgs/primes
```

```blood
primes.is_prime(18446744073709551557) // => true
primes.factor(360) // => [(2, 3), (3, 2), (5, 1)]
primes.prime_power(1 << 63) // => .Some((2, 63))
```

<!-- speed -->
## Speed

How fast the port is when the crate is 1: above 1 it is faster, below 1 slower. Both got the same input and gave the same output. [How it was measured](../../bench/CRATES.md).

| | What is measured | Crate | Speed |
| --- | --- | --- | ---: |
| `is_prime` | 1,000 odd numbers of 56 bits | `primal-check` 0.3.4 | 16.10 |
<!-- /speed -->

## Differences from the crate

Factorization (Pollard's rho) is not in the crate and was added.

## Licence

MIT. The copyright notice of the original is in [LICENSE](LICENSE).
