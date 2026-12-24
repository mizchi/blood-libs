// bench/physics.blood の pyramid2 と pile2 を Rapier で動かす。使い方: rapier2 <pyramid|pile> <N> <STEPS>
#[path = "clock.rs"]
mod clock;
use rapier2d::prelude::*;
use std::time::Instant;
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (scene, n, steps) = (a[1].as_str(), a[2].parse::<usize>().unwrap(), a[3].parse::<usize>().unwrap());
    let (mut b, mut c) = (RigidBodySet::new(), ColliderSet::new());
    let fixed = |x: f32, y: f32, hx: f32, hy: f32, b: &mut RigidBodySet, c: &mut ColliderSet| {
        let h = b.insert(RigidBodyBuilder::fixed().translation(Vector::new(x, y)));
        c.insert_with_parent(ColliderBuilder::cuboid(hx, hy).friction(0.6), h, b);
    };
    let mut last = Default::default();
    let mut body = |x: f32, y: f32, r: f32, s: ColliderBuilder, b: &mut RigidBodySet, c: &mut ColliderSet| {
        last = b.insert(RigidBodyBuilder::dynamic().translation(Vector::new(x, y)).rotation(r).can_sleep(false));
        c.insert_with_parent(s.friction(0.6).density(1.0), last, b);
    };
    if scene == "pyramid" {
        fixed(0.0, -1.0, 100.0, 1.0, &mut b, &mut c);
        for i in 0..n {
            for j in i..n { body((i + 1) as f32 * 0.5 + (j - i) as f32 - n as f32 * 0.5, i as f32 + 0.5, 0.0, ColliderBuilder::cuboid(0.5, 0.5), &mut b, &mut c); }
        }
    } else {
        fixed(0.0, -1.0, 27.0, 1.0, &mut b, &mut c);
        fixed(-26.0, 200.0, 1.0, 200.0, &mut b, &mut c);
        fixed(26.0, 200.0, 1.0, 200.0, &mut b, &mut c);
        for i in 0..n { body((i % 40) as f32 * 1.2 - 23.4, (i / 40) as f32 * 1.2 + 1.0, i as f32, ColliderBuilder::cuboid(0.5, 0.3), &mut b, &mut c); }
    }
    let mut p = PhysicsPipeline::new();
    let (mut islands, mut bp, mut np) = (IslandManager::new(), BroadPhaseBvh::new(), NarrowPhase::new());
    let (mut ij, mut mj, mut ccd) = (ImpulseJointSet::new(), MultibodyJointSet::new(), CCDSolver::new());
    let ip = IntegrationParameters::default();
    let mut ns = vec![];
    for _ in 0..steps {
        let s = Instant::now();
        p.step(Vector::new(0.0, -10.0), &ip, &mut islands, &mut bp, &mut np, &mut b, &mut c, &mut ij, &mut mj, &mut ccd, &(), &());
        ns.push(s.elapsed().as_nanos());
    }
    clock::report(&format!("rigid2.{scene}{n}"), ns, b[last].translation().y);
}
