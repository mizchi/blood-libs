//! tests/crates/oracle_math.blood と対になる。
use crate::{row, Case};
use rand_distr::*;
use rand_pcg::rand_core::{Rng, SeedableRng};
use rand_xoshiro::Xoshiro256PlusPlus;

fn draws(mut r: impl Rng) -> String {
    row((0..20).map(|_| r.next_u64()))
}

fn draw(name: &str, r: &mut Xoshiro256PlusPlus, p: &[f64]) -> f64 {
    match name {
        "standard_normal" => StandardNormal.sample(r),
        "standard_exponential" => Exp1.sample(r),
        "normal" => Normal::new(p[0], p[1]).unwrap().sample(r),
        "log_normal" => LogNormal::new(p[0], p[1]).unwrap().sample(r),
        "exponential" => Exp::new(p[0]).unwrap().sample(r),
        "gamma" => Gamma::new(p[0], p[1]).unwrap().sample(r),
        "chi_squared" => ChiSquared::new(p[0]).unwrap().sample(r),
        "fisher_f" => FisherF::new(p[0], p[1]).unwrap().sample(r),
        "student_t" => StudentT::new(p[0]).unwrap().sample(r),
        "beta" => Beta::new(p[0], p[1]).unwrap().sample(r),
        "pert" => Pert::new(0.0, p[0] + p[1]).with_shape(p[2]).with_mode(p[0]).unwrap().sample(r),
        "triangular" => Triangular::new(0.0, p[0] + p[1], p[0]).unwrap().sample(r),
        "cauchy" => Cauchy::new(p[0], p[1]).unwrap().sample(r),
        "gumbel" => Gumbel::new(p[0], p[1]).unwrap().sample(r),
        "frechet" => Frechet::new(p[0], p[1], p[2]).unwrap().sample(r),
        "weibull" => Weibull::new(p[0], p[1]).unwrap().sample(r),
        "pareto" => Pareto::new(p[0], p[1]).unwrap().sample(r),
        "inverse_gaussian" => InverseGaussian::new(p[0], p[1]).unwrap().sample(r),
        "skew_normal" => SkewNormal::new(p[0], p[1], p[2] - 1.0).unwrap().sample(r),
        "poisson" => Poisson::new(p[0]).unwrap().sample(r),
        "binomial" => Binomial::new(p[0] as u64, p[1]).unwrap().sample(r) as f64,
        "geometric" => Geometric::new(p[0]).unwrap().sample(r) as f64,
        "zipf" => Zipf::new(p[0].floor(), p[1]).unwrap().sample(r),
        "zeta" => Zeta::new(p[0]).unwrap().sample(r),
        "on_circle" => Distribution::<[f64; 2]>::sample(&UnitCircle, r)[1],
        "in_disc" => Distribution::<[f64; 2]>::sample(&UnitDisc, r)[1],
        "on_sphere" => Distribution::<[f64; 3]>::sample(&UnitSphere, r)[0],
        "in_ball" => Distribution::<[f64; 3]>::sample(&UnitBall, r)[2],
        other => panic!("{other}"),
    }
}

pub fn run(c: &Case) -> Option<String> {
    let mut out = String::new();
    match c.op.as_str() {
        "rng" => {
            let seed = c.n as u64;
            out += &draws(rand_pcg::Pcg32::seed_from_u64(seed));
            out += &draws(rand_pcg::Pcg64::seed_from_u64(seed));
            out += &draws(rand_pcg::Pcg64Mcg::seed_from_u64(seed));
            out += &draws(rand_pcg::Pcg64Dxsm::seed_from_u64(seed));
            out += &draws(rand_xoshiro::Xoroshiro128PlusPlus::seed_from_u64(seed));
            out += &draws(rand_xoshiro::Xoshiro128PlusPlus::seed_from_u64(seed));
            out += &draws(rand_xorshift::XorShiftRng::seed_from_u64(seed));
            let mut r = Xoshiro256PlusPlus::seed_from_u64(seed);
            out += &draws(r.clone());
            r.jump();
            out += &draws(r.clone());
            r.long_jump();
            out += &draws(r);
        }
        "rng.new" => {
            let wide = |i: usize| (c.xs[i] as u128) << 64 | c.xs[i + 1] as u128;
            out += &draws(rand_pcg::Pcg32::new(c.xs[0], c.xs[1]));
            out += &draws(rand_pcg::Pcg64::new(wide(0), wide(2)));
            out += &draws(rand_pcg::Pcg64Mcg::new(wide(0)));
            out += &draws(rand_pcg::Pcg64Dxsm::new(wide(0), wide(2)));
            let state: Vec<u8> = [c.xs[0] | 1, c.xs[1], c.xs[2], c.xs[3]].iter().flat_map(|x| x.to_le_bytes()).collect();
            out += &draws(Xoshiro256PlusPlus::from_seed(state.try_into().unwrap()));
        }
        "distr" => {
            let mut r = Xoshiro256PlusPlus::seed_from_u64(c.n as u64);
            let params: Vec<f64> = c.xs.iter().map(|&x| f64::from_bits(x)).collect();
            out = row((0..12).map(|_| draw(&c.a, &mut r, &params).to_bits()));
        }
        "distr.weighted" => {
            let mut r = Xoshiro256PlusPlus::seed_from_u64(c.n as u64);
            let w = weighted::WeightedAliasIndex::new(c.fs.clone()).unwrap();
            let mut counts = vec![0u64; c.fs.len()];
            (0..40000).for_each(|_| counts[w.sample(&mut r)] += 1);
            let sum: f64 = c.fs.iter().sum();
            out = counts.iter().zip(&c.fs).map(|(&n, x)| {
                let p = x / sum;
                if (n as f64 - 40000.0 * p).powi(2) <= 40.0 * 40000.0 * p * (1.0 - p) { "ok " } else { "off " }
            }).collect();
        }
        "seahash" => {
            let data: Vec<u8> = c.xs.iter().map(|&x| x as u8).collect();
            out = row([seahash::hash(&data), seahash::hash_seeded(&data, 1, 2, 3, c.n as u64)]);
        }
        "approx" => {
            use approx::{AbsDiffEq, RelativeEq, UlpsEq};
            let [a, b, limit] = [0, 1, 2].map(|i| f64::from_bits(c.xs[i]));
            let (x, y) = (a as f32, b as f32);
            let n = c.n as u32;
            // 無限大と最大値は 1 ulp 違いとされるので、そこだけ外す。0 と -0 は符号が違うとされる。
            let finite = a.is_finite() && b.is_finite();
            let finite32 = x.is_finite() && y.is_finite();
            for ok in [
                a == b || a.abs_diff_eq(&b, limit),
                a.relative_eq(&b, 0.0, limit),
                a == b || finite && a.ulps_eq(&b, 0.0, n),
                a == b || finite && a.ulps_eq(&b, f64::EPSILON, 4),
                a == b,
                x == y || finite32 && x.ulps_eq(&y, 0.0, n),
                x == y || finite32 && x.ulps_eq(&y, f32::EPSILON, 4),
            ] {
                out += if ok { " 1" } else { " 0" };
            }
        }
        "js_number" => {
            let x = f64::from_bits(c.xs[0]);
            let mut buffer = [ryu_js::Buffer::new(), ryu_js::Buffer::new()];
            let mut fixed = ryu_js::Buffer::new();
            let [a, b] = &mut buffer;
            out = format!("{} {} {}", a.format(x), b.format(x as f32), fixed.format_to_fixed(x, c.n as u8));
        }
        "color_quant" => {
            let pixels: Vec<u8> = c.xs.iter().map(|&x| x as u8).collect();
            let net = color_quant::NeuQuant::new(c.ys[0] as i32, c.n, &pixels);
            let map = net.color_map_rgba();
            out = row(map.iter().map(|&x| x as u64));
            // index_of は近い色を取りこぼすことがあるので、総当たりの最善と比べる。
            let far = |p: &[u8], q: &[u8]| p.iter().zip(q).map(|(&a, &b)| (a as i64 - b as i64).pow(2) as u64).sum::<u64>();
            out += &row(pixels.chunks(4).map(|p| map.chunks(4).map(|q| far(p, q)).min().unwrap()));
        }
        "ddsketch" => {
            use sketches_ddsketch::{Config, DDSketch};
            let config = Config::new(f64::from_bits(c.ys[0]), c.ys[1] as u32, 1e-9);
            let (mut s, mut t) = (DDSketch::new(config), DDSketch::new(config));
            for (i, &x) in c.xs.iter().enumerate() {
                let x = f64::from_bits(x);
                if i < c.n { s.add(x) } else { t.add_with_count(x, i as u64 % 3 + 1) }
            }
            s.merge(&t).unwrap();
            let some = |x: Option<f64>| x.unwrap_or(0.0).to_bits();
            let mut bits = vec![s.count() as u64, some(s.min()), some(s.max()), some(s.sum())];
            bits.extend([0.0, 0.01, 0.25, 0.5, 0.75, 0.9, 0.99, 1.0].map(|q| some(s.quantile(q).unwrap())));
            out = row(bits);
        }
        "ddsketch.encode" => {
            let mut s = sketches_ddsketch::DDSketch::default();
            for &x in &c.xs {
                s.add_with_count(f64::from_bits(x), c.n as u64);
            }
            out = row(s.to_java_bytes().iter().map(|&b| b as u64));
        }
        "ddsketch.decode" => {
            let data: Vec<u8> = c.xs.iter().map(|&x| x as u8).collect();
            out = match sketches_ddsketch::DDSketch::from_java_bytes(&data) {
                Ok(s) => row(s.to_java_bytes().iter().map(|&b| b as u64)),
                Err(_) => "error".into(),
            };
        }
        "ndarray" => out = arrays(c),
        _ => return None,
    }
    Some(out)
}

fn put_array(out: &mut String, a: ndarray::ArrayViewD<u64>) {
    *out += &row(a.shape().iter().map(|&x| x as u64));
    *out += &row(a.iter().copied());
}

fn arrays(c: &Case) -> String {
    use ndarray::*;
    let shape: Vec<usize> = c.xs.iter().map(|&x| x as usize).collect();
    let base = ArrayD::from_shape_fn(shape, |at| (0..at.ndim()).fold(7u64, |n, k| n * 10 + at[k] as u64));
    let mut out = String::new();
    if !base.is_empty() {
        out += &row([base[c.xs.iter().map(|&x| x as usize - 1).collect::<Vec<_>>().as_slice()]]);
    }
    let mut v = base.view();
    for op in c.ys.chunks(3) {
        let (axis, k) = (Axis(op[1] as usize), op[2] as usize);
        match op[0] {
            0 => v.slice_axis_inplace(axis, Slice::new(k.min(v.len_of(axis)) as isize, None, (k % 3 + 1) as isize)),
            1 if v.len_of(axis) > 0 => v = v.clone().index_axis_move(axis, k % v.len_of(axis)),
            1 => {}
            2 => v.invert_axis(axis),
            3 => v = v.reversed_axes(),
            4 => v = v.insert_axis(axis),
            _ => v.swap_axes(axis.0, k % v.ndim()),
        }
    }
    put_array(&mut out, v.view());
    let axis = Axis(c.n % v.ndim());
    put_array(&mut out, v.fold_axis(axis, 1, |a, x| (a * 3 + x) % 1000003).view());
    let sums = v.sum_axis(axis).insert_axis(axis);
    put_array(&mut out, (&v * 2 + &sums).view());
    let mut flipped = v.view();
    flipped.invert_axis(axis);
    put_array(&mut out, concatenate(axis, &[v.view(), flipped]).unwrap().view());
    if let Ok(m) = v.into_dimensionality::<Ix2>() {
        let f = m.mapv(|x| x as f64);
        out += &row(f.dot(&f.t()).iter().map(|&x| x as u64));
    }
    out
}
