//! 計測の入力。種が決まっているので、いつも同じものができる。
#[derive(Clone, Default)]
pub struct Input {
    pub s: String,
    pub ss: Vec<String>,
    pub b: Vec<u8>,
    pub xs: Vec<u64>,
    pub fs: Vec<f64>,
    pub n: u64,
}

impl Input {
    pub fn text(s: impl Into<String>) -> Self { Self { s: s.into(), ..Self::default() } }
    pub fn texts(ss: Vec<String>) -> Self { Self { ss, ..Self::default() } }
    pub fn bytes(b: impl Into<Vec<u8>>) -> Self { Self { b: b.into(), ..Self::default() } }
    pub fn nums(xs: Vec<u64>) -> Self { Self { xs, ..Self::default() } }
    pub fn floats(fs: Vec<f64>) -> Self { Self { fs, ..Self::default() } }
    /// 大文字にしたものを添える。
    pub fn upper(self) -> Self { Self { ss: vec![self.s.to_uppercase()], ..self } }
    pub fn n(self, n: u64) -> Self { Self { n, ..self } }
    /// 同じ数を除き、はじめの `count` 個だけを残す。
    pub fn distinct(mut self, count: usize) -> Self {
        let mut seen = std::collections::HashSet::new();
        self.xs.retain(|&x| seen.insert(x));
        self.xs.truncate(count);
        self
    }
}

pub struct Dice(u64);

impl Dice {
    pub fn new(seed: u64) -> Self { Self(seed.wrapping_mul(0x9E37_79B9_7F4A_7C15) | 1) }
    pub fn next(&mut self) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0.wrapping_mul(0x2545_F491_4F6C_DD1D)
    }
    pub fn below(&mut self, n: usize) -> usize { ((self.next() >> 32) * n as u64 >> 32) as usize }
    pub fn unit(&mut self) -> f64 { (self.next() >> 11) as f64 / (1u64 << 53) as f64 }
    pub fn pick<'a, T: ?Sized>(&mut self, all: &[&'a T]) -> &'a T { all[self.below(all.len())] }
}

pub const WORDS: &[&str] = &[
    "the", "of", "and", "a", "to", "in", "is", "that", "for", "it", "as", "was", "with", "be", "by", "on", "not", "are", "from", "at",
    "library", "value", "parser", "stream", "buffer", "compress", "message", "window", "session", "directory", "response", "header",
    "encoding", "well-known", "number", "language", "character", "boundary", "sentence", "running", "normalization", "quickly", "house",
];
const OTHERS: &[&str] = &[
    "café", "naïve", "Größe", "Ελληνικά", "привет", "мир", "日本語", "の", "文字列", "東京", "한국어", "가각", "שלום", "عربي", "e\u{301}te\u{301}",
    "ﬁle", "①②", "ｶﾞｷﾞ", "🎉", "👨‍👩‍👧", "🇯🇵", "नमस्ते", "Å", "1,234.5", "(ok)",
];

/// `len` バイトほどの英語風の文章。
pub fn prose(len: usize) -> String { sentences(WORDS, len, 1) }
/// いろいろな文字が混ざった文章。
pub fn mixed(len: usize) -> String { sentences(&[OTHERS, WORDS, OTHERS].concat(), len, 2) }

pub fn sentences(words: &[&str], len: usize, seed: u64) -> String {
    let (mut dice, mut out) = (Dice::new(seed), String::new());
    while out.len() < len {
        for k in 0..5 + dice.below(12) {
            let word = dice.pick(words);
            if k == 0 {
                out.extend(word.chars().next().unwrap().to_uppercase());
                out.push_str(&word[word.chars().next().unwrap().len_utf8()..]);
            } else {
                out.push_str(dice.pick(&[" ", " ", " ", " ", ", "]));
                out.push_str(word);
            }
        }
        out.push_str(dice.pick(&[". ", ". ", ". ", "? ", ".\n"]));
    }
    out
}

/// 2 語から 4 語をつないだ名前。
pub fn names(count: usize) -> Vec<String> {
    let mut dice = Dice::new(3);
    (0..count).map(|n| {
        let words: Vec<&str> = (0..2 + dice.below(3)).map(|_| dice.pick(&WORDS[20..])).collect();
        match n % 4 {
            0 => words.join("_"),
            1 => words.iter().map(|w| w[..1].to_uppercase() + &w[1..]).collect(),
            2 => words.join("-"),
            _ => words.join(" "),
        }
    }).collect()
}

pub fn noise(len: usize) -> Vec<u8> {
    let mut dice = Dice::new(4);
    (0..len).map(|_| (dice.next() >> 40) as u8).collect()
}
pub fn numbers(count: usize, below: usize) -> Vec<u64> {
    let mut dice = Dice::new(5);
    (0..count).map(|_| dice.below(below) as u64).collect()
}
/// 桁がばらばらの正の数と負の数。
pub fn floats(count: usize) -> Vec<f64> {
    let mut dice = Dice::new(6);
    (0..count).map(|_| {
        let size = 10f64.powi(dice.below(9) as i32 - 4);
        (dice.unit() - 0.5) * size
    }).collect()
}
/// FNV と同じ混ぜ方。並びの全体を 1 つの数にする。
pub fn mix(sum: u64, x: u64) -> u64 { (sum ^ x).wrapping_mul(0x100_0000_01B3) }

/// 注文の一覧。見出しはあいうえお順で、そろえずに書いても同じ順になる。
pub fn orders(count: usize) -> serde_json::Value {
    let mut dice = Dice::new(30);
    (0..count).map(|k| serde_json::json!({
        "active": dice.below(2) == 0,
        "id": k,
        "name": format!("{} {}", dice.pick(WORDS), dice.pick(OTHERS)),
        "note": if dice.below(3) == 0 { serde_json::Value::Null } else { prose(20 + dice.below(60)).into() },
        "price": (dice.below(100_000) * 2 + 1) as f64 / 8.0,
        "tags": (0..dice.below(4)).map(|_| dice.pick(WORDS)).collect::<Vec<_>>(),
        "to": {"city": dice.pick(&["東京", "Paris", "Oslo", "New York"]), "zip": format!("{:05}", dice.below(100_000))},
    })).collect()
}
