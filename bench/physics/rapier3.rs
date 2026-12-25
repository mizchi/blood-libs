// bench/physics.blood の pyramid3、pile3、rubble を Rapier で動かす。使い方: rapier3 <pyramid|pile|rubble> <N> <STEPS>
#[path = "clock.rs"]
mod clock;
use rapier3d::prelude::*;
use std::time::Instant;
struct W { b: RigidBodySet, c: ColliderSet }
impl W {
    fn fixed(&mut self, x: f32, y: f32, z: f32, hx: f32, hy: f32, hz: f32) {
        let h = self.b.insert(RigidBodyBuilder::fixed().translation(Vector::new(x, y, z)));
        self.c.insert_with_parent(ColliderBuilder::cuboid(hx, hy, hz).friction(0.6), h, &mut self.b);
    }
    fn body(&mut self, x: f32, y: f32, z: f32, half: f32, c: ColliderBuilder) -> RigidBodyHandle {
        // 軸 (0.6, 0, 0.8) まわりの回転。
        let r = Vector::new(0.6, 0.0, 0.8) * (2.0 * half);
        let h = self.b.insert(RigidBodyBuilder::dynamic().translation(Vector::new(x, y, z)).rotation(r).can_sleep(false));
        self.c.insert_with_parent(c.friction(0.6).density(1.0), h, &mut self.b);
        h
    }
}
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (scene, n, steps) = (a[1].as_str(), a[2].parse::<usize>().unwrap(), a[3].parse::<usize>().unwrap());
    let mut w = W { b: RigidBodySet::new(), c: ColliderSet::new() };
    let mut last = Default::default();
    if scene == "pyramid" {
        w.fixed(0.0, -1.0, 0.0, 100.0, 1.0, 100.0);
        for i in 0..n {
            for j in i..n { last = w.body((i + 1) as f32 * 0.5 + (j - i) as f32 - n as f32 * 0.5, i as f32 + 0.5, 0.0, 0.0, ColliderBuilder::cuboid(0.5, 0.5, 0.5)); }
        }
    } else {
        let r = if scene == "pile" { 7.0 } else { 4.0 };
        w.fixed(0.0, -1.0, 0.0, r + 1.0, 1.0, r + 1.0);
        w.fixed(-r, 50.0, 0.0, 1.0, 50.0, r + 1.0);
        w.fixed(r, 50.0, 0.0, 1.0, 50.0, r + 1.0);
        w.fixed(0.0, 50.0, -r, r + 1.0, 50.0, 1.0);
        w.fixed(0.0, 50.0, r, r + 1.0, 50.0, 1.0);
        for i in 0..n {
            if scene == "pile" {
                let (x, z, y) = ((i % 9) as f32 * 1.25 - 5.0, (i / 9 % 9) as f32 * 1.25 - 5.0, (i / 81) as f32 * 1.25 + 1.0);
                last = w.body(x, y, z, i as f32 * 0.5, if i % 4 == 0 { ColliderBuilder::ball(0.4) } else { ColliderBuilder::cuboid(0.5, 0.35, 0.25) });
            } else {
                let (x, z, y) = ((i % 4) as f32 * 1.4 - 2.1, (i / 4 % 4) as f32 * 1.4 - 2.1, (i / 16) as f32 * 1.4 + 1.0);
                let cut = |a: i32, k: usize| if (i >> k) & 1 == 0 { a < 4 } else { a >= 4 };
                let mut v = vec![];
                for k in 0..512 {
                    let (a, b, c) = (k % 8, k / 8 % 8, k / 64);
                    if !(cut(a, 0) && cut(b, 1) && cut(c, 2)) { v.push(IVector::new(a - 4, b - 4, c - 4)); }
                }
                last = w.body(x, y, z, i as f32 * 0.5, ColliderBuilder::voxels(Vector::splat(0.1), &v));
            }
        }
    }
    let mut p = PhysicsPipeline::new();
    let (mut islands, mut bp, mut np) = (IslandManager::new(), BroadPhaseBvh::new(), NarrowPhase::new());
    let (mut ij, mut mj, mut ccd) = (ImpulseJointSet::new(), MultibodyJointSet::new(), CCDSolver::new());
    let ip = IntegrationParameters::default();
    let mut ns = vec![];
    for _ in 0..steps {
        let s = Instant::now();
        p.step(Vector::new(0.0, -10.0, 0.0), &ip, &mut islands, &mut bp, &mut np, &mut w.b, &mut w.c, &mut ij, &mut mj, &mut ccd, &(), &());
        ns.push(s.elapsed().as_nanos());
    }
    clock::report(&format!("{}.{scene}{n}", if scene == "rubble" { "voxel" } else { "rigid3" }), ns, w.b[last].translation().y);
}
