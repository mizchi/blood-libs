use crate::{row, Case};
use deltae::*;

fn bits<const N: usize>(xs: [f32; N]) -> String { row(xs.map(|x| f64::from(x).to_bits())) }

pub fn lab(c: &Case) -> String {
    let f: Vec<f32> = c.fs.iter().map(|&x| x as f32).collect();
    let (x, y) = (LabValue { l: f[0], a: f[1], b: f[2] }, LabValue { l: f[3], a: f[4], b: f[5] });
    let mut out = String::new();
    for method in [DE1976, DE1994T, DE1994G, DECMC(f[6], f[7])] {
        out += &bits([*DeltaE::new(x, y, method).value()]);
    }
    // CIEDE2000 は 2 色を入れ替えても変わらないが、Rust 版は色相が 180 度より大きく減ると符号を誤る。色相の順に渡して避ける。
    let hue = |v: LabValue| LchValue::from(v).h;
    let (from, to) = if hue(x) <= hue(y) { (x, y) } else { (y, x) };
    out += &bits([*DeltaE::new(from, to, DE2000).value()]);
    let (lch, xyz) = (LchValue::from(x), XyzValue::from(x));
    out += &(bits([lch.l, lch.c, lch.h]) + &bits([xyz.x, xyz.y, xyz.z]));
    let (xyz, lch) = (XyzValue { x: f[8], y: f[9], z: f[10] }, LchValue { l: f[11], c: f[12], h: f[13] });
    for lab in [LabValue::from(xyz), LabValue::from(lch)] {
        out += &bits([lab.l, lab.a, lab.b]);
    }
    out
}
