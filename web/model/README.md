# A model of the WAL

Checks the write-ahead log of [`kv_store`](../../pkgs/kv_store) with the model checker of Blood, and shows the states in the browser. It is not a package to add to other projects.

## Comparing WAL recovery in the browser

```sh
just model-web          # build and serve at http://127.0.0.1:8765/
just model-web 9000     # use another port
```

The page is in Japanese. It first shows the counterexample of a model that leaves out a sync. 「再生」 (Play) walks through 5 steps from the initial state. Switching to 「同期あり」 (With sync) compares it with the same steps when the parent directory is synced. You can switch in the middle of the steps too.

| Sync of the parent directory | Result | States and transitions recorded | Last value that succeeded | After power loss |
|---|---|---|---|---|
| No (changed on purpose) | Violated, stopped at the shortest counterexample | 24 states, 84 transitions | new | old |
| Yes (the current procedure) | Proved, the finite model was fully explored | 12 states, 42 transitions | new | new |

Under 「全状態」 (All states), choosing a node shows its values and the transitions from that state. Numbers are in the order each search found the states, and a state that is visited again keeps its number. The arrow keys move back and forth.

[The entry point of the browser version](kv_checker.blood) explores the same [state machine with 1 key](kv_protocol.blood) as the tests, using `verify` of Blood, and returns the verdict, states, transitions and path as JSON. [The page](../app.js) draws the result. The actual store is checked with `just kv-model`.

Building the browser version needs Clang with WebAssembly support and `wasm-ld`, and serving it locally needs Python 3. `just model-wasm` only generates `web/checker.wasm` for `wasm32-unknown-unknown`. The page runs from the static files in `web/`.

The browser tests use Node.js 24 or later, pnpm, Playwright and `wasm-tools`. The test environment is kept apart in `.e2e/`, so that the symbolic links of pnpm do not get in the way when Blood looks for sources.

```sh
pnpm --dir .e2e install --frozen-lockfile
pnpm --dir .e2e exec playwright install chromium
just model-test
```

## Finding a missing sync by model checking

```sh
just kv-model
```

This uses [verify](https://github.com/anomalyco/blood/tree/v0.0.23/pkg/verify) of Blood. `just test` runs these 4 checks too.

1. [Syncing the parent directory](kv_protocol_tests.blood) is modelled as a state machine with 1 key. A successful write counts as one step, and 12 states and 42 transitions are explored, including power loss before and after the replacement, a failed sync, and reopening. It checks that the recovered value is that of the last update that succeeded. Deletions count as updates too.
2. Only the model is changed to leave out the sync, and it checks that the shortest counterexample below appears. Then the same operations are run on the current `Store`, with a power loss from `SimDisk`, to confirm that `new` survives.
3. [The reference model with 2 keys](kv_model_tests.blood) starts with both `x` and `y` set to `old`. Each key is `old`, `new` or deleted. Whether a manual compaction has just happened is distinguished as well, which makes 3 × 3 × 2 = 18 states. From each state, 6 updates and a manual compaction are tried.
4. In [the result returned to the browser](kv_checker.blood), it confirms that the operations are the same with and without the sync, and that only the value after the power loss changes, as expected.

```text
x = old
→ sync the temporary WAL → rename → compact reports success without syncing the parent directory
→ commit x = new with the same Store → power loss brings back the old WAL
→ x = old (the committed update is gone)
```

`try_conform` takes the shortest path to each state, adds one more step, and replays it on the implementation. Reopening on the way would make `Store.open` sync the parent directory, so each sequence of operations uses a new `SimDisk` and a single `Store`. The values of the 2 keys are compared both before the power loss and after reopening. The 126 transitions are checked with automatic compaction thresholds of 0 (off) and 1 byte, and with power loss seeds 0 and 1.

What is explored in full is this finite model. It does not cover every history of operations of the implementation, or corruption in the middle of a write. Tests that vary the point of interruption are run by `just kv-crash`.
