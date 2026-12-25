// mizchi/sqlike の差分テスト入力を、エンジンに依存しない JSON Lines に変換する。
//   node tests/sqlite/import-sqlike.mjs ../sqlike
// Node.js 24 以降（TypeScript の型を実行時に取り除く機能を使う）。
import { execFileSync } from "node:child_process";
import { copyFileSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = resolve(process.argv[2] ?? "../sqlike");
const out = join(dirname(fileURLToPath(import.meta.url)), "corpus");
const load = (name) => import(pathToFileURL(join(root, "tests/compatibility", name)));

// 値は 1 キーのオブジェクト。i は 64 ビット整数、r は double、t は文字列、b は 16 進のバイト列。
const cell = (v) => {
  if (v === null || v?.type === "null") return null;
  if (typeof v === "bigint") return { i: String(v) };
  if (typeof v === "number") return { r: Object.is(v, -0) ? "-0.0" : String(v) };
  if (typeof v === "string") return { t: v };
  if (v instanceof Uint8Array) return { b: Buffer.from(v).toString("hex") };
  if (v.type === "integer") return { i: v.value };
  if (v.type === "real") return { r: v.value === "-0" ? "-0.0" : v.value };
  if (v.type === "text") return { t: v.value };
  return { b: Buffer.from(v.value).toString("hex") };
};
const op = (s) =>
  typeof s === "string" ? s : s.params?.length ? [s.sql, ...s.params.map(cell)] : s.sql;
const write = (name, rows) => {
  writeFileSync(join(out, name), rows.map((r) => JSON.stringify(r)).join("\n") + "\n");
  console.log(name, rows.length);
};

const { differentialCorpus } = await load("differential-corpus.ts");
const { releaseScenarios } = await load("release-scenarios.ts");
write(
  "differential.jsonl",
  [...differentialCorpus(), ...releaseScenarios()].map((c) => ({
    id: c.id.includes("/") ? c.id : `${c.family}/${c.id}`,
    setup: [...c.schema, ...(c.seed ?? [])].map(op),
    steps: c.steps.map(op),
    ...(c.observe?.length ? { observe: c.observe.map(op) } : {}),
  })),
);

const { expressionCorpus, floatTextCorpus } = await load("expression-corpus.ts");
const { scalarCorpus } = await load("scalar-corpus.ts");
write("expression.jsonl", expressionCorpus());
write("float.jsonl", floatTextCorpus());
write("scalar.jsonl", scalarCorpus());

const { catalogFeatures } = await load("feature-probes.ts");
const { additionalFeatures } = await load("feature-requirements.ts");
const catalog = JSON.parse(
  readFileSync(join(root, "tests/fixtures/sqlite-catalog/catalog.json"), "utf8"),
);
const features = [...catalogFeatures(catalog), ...additionalFeatures()];
write(
  "features.jsonl",
  features
    .filter((f) => f.steps)
    .map((f) => ({
      id: f.id,
      steps: f.steps.map(op),
      ...(f.steps.some((s) => s.unordered) ? { unordered: true } : {}),
    })),
);

copyFileSync(
  join(root, "tests/fixtures/sqllogictest/select1.test"),
  join(out, "select1.test"),
);
const git = (...args) => execFileSync("git", ["-C", root, ...args], { encoding: "utf8" }).trim();
writeFileSync(
  join(out, "source.json"),
  JSON.stringify(
    {
      repository: "https://github.com/mizchi/sqlike",
      commit: git("rev-parse", "HEAD"),
      license: "MIT",
      select1: JSON.parse(
        readFileSync(join(root, "tests/fixtures/sqllogictest/upstream.json"), "utf8"),
      ),
    },
    null,
    2,
  ) + "\n",
);
