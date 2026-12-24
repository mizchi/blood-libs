//! statrs の関数と分布
use crate::{row, Case};
use statrs::distribution::*;
use statrs::function::{beta::*, erf::*, gamma::*};
use statrs::statistics::{Distribution as Moments, Max};

const NAN: f64 = f64::NAN;

pub fn special(c: &Case) -> String {
    let mut out = String::new();
    for f in c.fs.chunks_exact(4) {
        let (a, b, x, p) = (f[0], f[1], f[2], f[3]);
        let share = (0.0..=1.0).contains(&p);
        let gamma_law = |p: f64| if !share { NAN } else { Gamma::new(a, 1.0).map_or(NAN, |d| d.inverse_cdf(p)) };
        let tails = |x: f64| if x == 0.0 { (0.0, 1.0) } else { (checked_gamma_lr(a, x).unwrap_or(NAN), checked_gamma_ur(a, x).unwrap_or(NAN)) };
        // Rust 版は、負の整数での値を大きな数で返す。
        let whole = |x: f64, f: fn(f64) -> f64| if x <= 0.0 && x == x.floor() { NAN } else { f(x) };
        let found = [
            ln_gamma(a), whole(x, gamma), whole(-a, gamma), digamma(a), whole(-x, digamma),
            checked_ln_beta(a, b).unwrap_or(NAN), checked_beta(a, b).unwrap_or(NAN), tails(x).0, tails(x).1, checked_beta_reg(a, b, p).unwrap_or(NAN),
            erf_inv(p), erfc_inv(2.0 * p), erf_inv(-p), erfc_inv(p),
            gamma_law(p), gamma_law(1.0 - p), if share { Beta::new(a, b).map_or(NAN, |d| d.inverse_cdf(p)) } else { NAN },
        ];
        out += &row(found.map(f64::to_bits));
    }
    out
}

fn smooth<D: Continuous<f64, f64> + ContinuousCDF<f64, f64> + Moments<f64>>(d: D, fs: &[f64], found: bool) -> String {
    let mut out = row([d.mean(), d.variance()].map(|x| x.filter(|x| x.is_finite()).unwrap_or(NAN).to_bits()));
    for f in fs.chunks_exact(2) {
        let x = f[0];
        out += &row([d.pdf(x), d.ln_pdf(x), d.cdf(x), d.sf(x), if found { f64::from_bits(1) } else { d.inverse_cdf(f[1]) }].map(f64::to_bits));
    }
    out
}

/// `from` は、Rust 版が数え始める値。
fn whole<D: Discrete<u64, f64> + DiscreteCDF<u64, f64> + Max<u64>>(d: D, moments: [Option<f64>; 2], fs: &[f64], from: u64) -> String {
    let shift = from as f64;
    let mut out = row([moments[0].map(|x| x - shift), moments[1]].map(|x| x.filter(|x| x.is_finite()).unwrap_or(NAN).to_bits()));
    for f in fs.chunks_exact(2) {
        let (x, exact) = (f[0].floor() as u64 + from, f[0] == f[0].floor() && f[0] >= 0.0);
        // 超幾何分布の ln_pmf は、最大の値を超えると panic する。
        let (pmf, ln_pmf) = if exact && x <= d.max() { (d.pmf(x), d.ln_pmf(x)) } else { (0.0, f64::NEG_INFINITY) };
        let (cdf, sf) = if f[0] < 0.0 { (0.0, 1.0) } else { (d.cdf(x), d.sf(x)) };
        let k = d.inverse_cdf(f[1]);
        out += &row([pmf, ln_pmf, cdf, sf, if k == u64::MAX { f64::INFINITY } else { k as f64 - shift }].map(f64::to_bits));
    }
    out
}

pub fn stats(c: &Case) -> String {
    let (a, b, d, fs) = (c.fs[0], c.fs[1], c.fs[2], &c.fs[3..]);
    let bad = || row([NAN.to_bits(); 2]) + &row([NAN.to_bits(); 5]).repeat(fs.len() / 2);
    macro_rules! law {
        ($new:expr) => { $new.map_or_else(|_| bad(), |d| smooth(d, fs, (5..=10).contains(&c.n))) };
        ($new:expr, from $first:literal) => { $new.map_or_else(|_| bad(), |d| whole(d, [d.mean(), d.variance()], fs, $first)) };
    }
    match c.n {
        0 => law!(Normal::new(a, b)),
        1 => law!(LogNormal::new(a, b)),
        2 => law!(Uniform::new(a, b)),
        3 => law!(Triangular::new(a, b, d)),
        4 => law!(Exp::new(a)),
        // Rust 版は尺度ではなくその逆数を取る。無限大を渡すと、分位数を探し続けて止まらない。
        5 => law!(Gamma::new(a, if b == 0.0 { NAN } else { 1.0 / b })),
        6 => law!(InverseGamma::new(a, b)),
        7 => law!(ChiSquared::new(a)),
        8 => law!(StudentsT::new(a, b, d)),
        9 => law!(FisherSnedecor::new(a, b)),
        10 => law!(Beta::new(a, b)),
        11 => law!(Cauchy::new(a, b)),
        12 => law!(Laplace::new(a, b)),
        13 => law!(Gumbel::new(a, b)),
        14 => law!(Weibull::new(b, a)),
        15 => law!(Pareto::new(a, b)),
        16 => law!(Levy::new(a, b)),
        17 => law!(Poisson::new(a), from 0),
        18 => law!(Binomial::new(b, a as u64), from 0),
        19 => law!(Geometric::new(b), from 1),
        // Rust 版には平均と分散がない。
        20 => NegativeBinomial::new(a, b).map_or_else(|_| bad(), |d| whole(d, [1.0, b].map(|q| Some(a * (1.0 - b) / b / q)), fs, 0)),
        _ => law!(Hypergeometric::new(a as u64, b as u64, d as u64), from 0),
    }
}
