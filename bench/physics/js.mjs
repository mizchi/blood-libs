// bench/physics.blood の pyramid2 / pyramid3 を JavaScript と wasm のエンジンで動かす。
// 使い方: node js.mjs <matter|planck|rapier2d|cannon|rapier3d> <段数> <STEPS>
// 重力 10 m/s²、摩擦係数 0.6 は Blood 側と同じ。
import { performance } from "node:perf_hooks";

const [engine, base, steps] = [process.argv[2], Number(process.argv[3]), Number(process.argv[4])];

function pyramid(add) {
  for (let i = 0; i < base; i++) {
    for (let j = i; j < base; j++) add((i + 1) * 0.5 + (j - i) - base * 0.5, i + 0.5);
  }
}
const friction = 0.6;

const engines = {
  async matter() {
    const { default: M } = await import("matter-js");
    const px = 40;
    const e = M.Engine.create({ enableSleeping: false, gravity: { x: 0, y: 1, scale: 10 * px / 1e6 } });
    M.Composite.add(e.world, M.Bodies.rectangle(0, 20, 200 * px, 40, { isStatic: true, friction }));
    let last;
    pyramid((x, y) => M.Composite.add(e.world, last = M.Bodies.rectangle(x * px, -y * px, px, px, { friction })));
    return [() => M.Engine.update(e, 1000 / 60), () => -last.position.y / px];
  },
  async planck() {
    const P = await import("planck");
    const w = new P.World({ gravity: { x: 0, y: -10 }, allowSleep: false });
    w.createBody({ position: { x: 0, y: -1 } }).createFixture({ shape: new P.Box(100, 1), friction });
    let last;
    pyramid((x, y) => {
      last = w.createBody({ type: "dynamic", position: { x, y } });
      last.createFixture({ shape: new P.Box(0.5, 0.5), density: 1, friction });
    });
    return [() => w.step(1 / 60, 8, 3), () => last.getPosition().y];
  },
  async rapier2d() {
    const { default: R } = await import("@dimforge/rapier2d-compat");
    await R.init();
    const w = new R.World({ x: 0, y: -10 });
    w.createCollider(R.ColliderDesc.cuboid(100, 1).setFriction(friction), w.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(0, -1)));
    let last;
    pyramid((x, y) => {
      last = w.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(x, y).setCanSleep(false));
      w.createCollider(R.ColliderDesc.cuboid(0.5, 0.5).setFriction(friction), last);
    });
    return [() => w.step(), () => last.translation().y];
  },
  async cannon() {
    const C = await import("cannon-es");
    const w = new C.World({ gravity: new C.Vec3(0, -10, 0) });
    w.broadphase = new C.SAPBroadphase(w);
    w.allowSleep = false;
    w.defaultContactMaterial.friction = friction;
    w.solver.iterations = 10;
    w.addBody(new C.Body({ mass: 0, position: new C.Vec3(0, -1, 0), shape: new C.Box(new C.Vec3(100, 1, 100)) }));
    const shape = new C.Box(new C.Vec3(0.5, 0.5, 0.5));
    let last;
    pyramid((x, y) => w.addBody(last = new C.Body({ mass: 1, position: new C.Vec3(x, y, 0), shape })));
    return [() => w.step(1 / 60), () => last.position.y];
  },
  async rapier3d() {
    const { default: R } = await import("@dimforge/rapier3d-compat");
    await R.init();
    const w = new R.World({ x: 0, y: -10, z: 0 });
    w.createCollider(R.ColliderDesc.cuboid(100, 1, 100).setFriction(friction), w.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(0, -1, 0)));
    let last;
    pyramid((x, y) => {
      last = w.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(x, y, 0).setCanSleep(false));
      w.createCollider(R.ColliderDesc.cuboid(0.5, 0.5, 0.5).setFriction(friction), last);
    });
    return [() => w.step(), () => last.translation().y];
  },
};

const [step, top] = await engines[engine]();
const ns = [];
for (let i = 0; i < steps; i++) {
  const t = performance.now();
  step();
  ns.push((performance.now() - t) * 1e6);
}
const mean = Math.round(ns.reduce((a, b) => a + b) / steps);
ns.sort((a, b) => a - b);
const kind = engine === "cannon" || engine === "rapier3d" ? "rigid3" : "rigid2";
console.log(JSON.stringify({
  name: `${kind}.pyramid${base}`, steps, mean_ns: mean, median_ns: Math.round(ns[steps >> 1]), p95_ns: Math.round(ns[Math.floor(steps * 0.95)]), last_y: top(),
}));
