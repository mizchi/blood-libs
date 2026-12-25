// mizchi/pixel-lab の 3 つの実装を、同じ初期配置で動かす。使い方: node pixellab.mjs <pixel-lab のパス>
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";
import { performance } from "node:perf_hooks";

const src = resolve(process.argv[2], "src");
globalThis.Deno = { readFile: (url) => readFile(url) };
const { WasmSimdPixelBlock } = await import(`${src}/pixel_block_kernel.ts`);
const { WasmActiveSimdPixelBlock } = await import(`${src}/pixel_block_active_kernel.ts`);
const { stepPixelWorldBlock } = await import(`${src}/pixel_block_sim.ts`);
const { createPixelScenario } = await import(`${src}/pixel_sim.ts`);

const SEED = 0x51f15e5d;
const STEPS = 600;
for (const width of [512, 1024]) {
  const height = width * 5 / 8;
  const init = createPixelScenario(width, height, 0.25, SEED, "full");
  const scalar = init.slice();
  const simd = await WasmSimdPixelBlock.create(width, height);
  simd.set(init);
  const active = await WasmActiveSimdPixelBlock.create(init, width, height);
  const kinds = {
    js: (t) => stepPixelWorldBlock(scalar, width, height, t, SEED),
    "wasm-simd": (t) => simd.step(t, SEED),
    "wasm-active": (t) => active.step(t, SEED),
  };
  for (const [engine, step] of Object.entries(kinds)) {
    const ns = [];
    for (let i = 0; i < STEPS; i++) {
      const t = performance.now();
      step(i);
      ns.push((performance.now() - t) * 1e6);
    }
    const mean = Math.round(ns.reduce((a, b) => a + b) / STEPS);
    ns.sort((a, b) => a - b);
    console.log(JSON.stringify({ engine, name: `sand.lab.${width}x${height}`, steps: STEPS, mean_ns: mean, median_ns: Math.round(ns[STEPS / 2]), p95_ns: Math.round(ns[STEPS * 0.95]) }));
  }
}
