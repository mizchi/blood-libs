// sandengine のシミュレーションだけを動かす。SANDENGINE_SIM を src/sim/mod.rs の絶対パスに置き換えて使う。
#[path = "SANDENGINE_SIM"]
#[allow(dead_code)]
pub mod sim;
#[path = "clock.rs"]
mod clock;
use rand::{rngs::StdRng, SeedableRng};
use sim::{block::Block, grid::Grid, physics, scenarios};
use std::time::Instant;

fn main() {
    for (w, h) in [(640usize, 360usize), (1280, 720)] {
        for scene in 0..scenarios::NAMES.len() {
            let name = match scenarios::NAMES[scene].to_lowercase() {
                n if n.contains("circle") => "circle",
                n if n.contains("hourglass") => "hourglass",
                n if n.contains("dam") => "dam",
                _ => continue,
            };
            let mut grid = Grid::new(w, h);
            let mut block = Block::new(0.0, 0.0, 1.0, 1.0);
            let mut rng = StdRng::seed_from_u64(1);
            scenarios::apply(scene, &mut grid, &mut block, &mut rng);
            let mut ns = vec![];
            for _ in 0..600 {
                scenarios::spawner_tick(scene, &mut grid, &mut rng);
                let t = Instant::now();
                physics::step(&mut grid, &mut rng);
                ns.push(t.elapsed().as_nanos());
            }
            clock::report(&format!("sand.{name}.{w}x{h}"), ns, 0.0);
        }
    }
}
