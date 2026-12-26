//! bench/basic.blood と対になる。
use crate::*;
use heck::{ToSnakeCase, ToUpperCamelCase};
use itertools::Itertools;
use unicode_normalization::UnicodeNormalization;
use unicode_segmentation::UnicodeSegmentation;

fn factor(i: &mut &str) -> winnow::ModalResult<u64> {
    use winnow::{ascii::{dec_uint, space0}, combinator::{alt, delimited}, prelude::*};
    delimited(space0, alt((dec_uint, delimited('(', sum, ')'))), space0).parse_next(i)
}
fn sum(i: &mut &str) -> winnow::ModalResult<u64> {
    use winnow::{combinator::{preceded, repeat}, prelude::*, token::one_of};
    let first = factor(i)?;
    repeat(0.., preceded(one_of('+'), factor)).fold(move || first, |a: u64, b: u64| a.wrapping_add(b)).parse_next(i)
}

fn formula(len: usize) -> String {
    let (mut dice, mut out) = (Dice::new(7), String::from("1"));
    while out.len() < len {
        out += &format!(" + {} + ({} + (7 + {}))", dice.below(1000), dice.below(100000), dice.below(10));
    }
    out
}

fn pairs(count: usize) -> Vec<String> {
    let all = names(count);
    all.iter().enumerate().flat_map(|(k, a)| [a.clone(), if k % 2 == 0 { a.replace('e', "a") } else { all[k * 7 % count].clone() }]).collect()
}

fn bidi_text() -> String {
    sentences(&["שלום", "עולם", "(עברית)", "العربية", "مرحبا", "١٢٣", "hello", "abc-1", "12.5", "world"], 1 << 16, 8)
}

fn packed(data: &[u8]) -> Vec<u8> {
    use std::io::Write;
    let mut w = bzip2::write::BzEncoder::new(Vec::new(), bzip2::Compression::new(9));
    w.write_all(data).unwrap();
    w.finish().unwrap()
}

pub fn all() -> Vec<Bench> {
    let paragraph = || prose(1 << 16).replace('\n', " ");
    vec![
        bench("itertools.combinations", "itertools", "4 out of 24 items, 10,626 combinations", Input::nums(numbers(24, 1000)), |i, t, out| {
            out.num(t.time(i, |i| i.xs.iter().copied().combinations(4).fold(0, |s, r| r.iter().fold(s, |s, &x| mix(s, x)))))
        }),
        bench("itertools.kmerge", "itertools", "Merge 64 sorted lists of 128 numbers", Input::nums(numbers(8192, 1 << 20)).n(128), |i, t, out| {
            let lists: Vec<Vec<u64>> = i.xs.chunks(i.n as usize).map(|r| r.iter().copied().sorted().collect()).collect();
            out.num(t.time(&lists, |l| l.iter().kmerge().fold(0, |s, &x| mix(s, x))))
        }),
        bench("itertools.unique", "itertools", "Unique values of 10,000 numbers", Input::nums(numbers(10000, 3000)), |i, t, out| {
            out.nums(t.time(i, |i| i.xs.iter().copied().unique().collect::<Vec<u64>>()))
        }),
        bench("smallvec.push", "smallvec", "Fill 2,000 lists of 4 numbers without the heap", Input::nums(numbers(8000, 1000)), |i, t, out| {
            out.num(t.time(i, |i| {
                i.xs.chunks(4).fold(0, |s, row| {
                    let mut v: smallvec::SmallVec<[u64; 4]> = smallvec::SmallVec::new();
                    row.iter().for_each(|&x| v.push(x));
                    v.iter().fold(s, |s, &x| mix(s, x))
                })
            }))
        }),
        bench("smallvec.spill", "smallvec", "Fill 1,000 lists of 8 numbers, 4 of them without the heap", Input::nums(numbers(8000, 1000)), |i, t, out| {
            out.num(t.time(i, |i| {
                i.xs.chunks(8).fold(0, |s, row| {
                    let mut v: smallvec::SmallVec<[u64; 4]> = smallvec::SmallVec::new();
                    row.iter().for_each(|&x| v.push(x));
                    v.iter().fold(s, |s, &x| mix(s, x))
                })
            }))
        }),
        bench("shlex.split", "shlex", "Split 1,000 quoted words", Input::text(shlex::try_join(names(1000).iter().map(String::as_str)).unwrap()), |i, t, out| {
            out.texts(t.time(i, |i| shlex::split(&i.s).unwrap()))
        }),
        bench("shlex.join", "shlex", "Quote and join 1,000 words", Input::texts(names(1000)), |i, t, out| {
            out.text(&t.time(i, |i| shlex::try_join(i.ss.iter().map(String::as_str)).unwrap()))
        }),
        bench("heck.snake", "heck", "1,000 names to snake_case", Input::texts(names(1000)), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| s.to_snake_case()).collect::<Vec<_>>()))
        }),
        bench("heck.camel", "heck", "1,000 names to UpperCamelCase", Input::texts(names(1000)), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| s.to_upper_camel_case()).collect::<Vec<_>>()))
        }),
        bench("strsim.levenshtein", "strsim", "200 pairs of names", Input::texts(pairs(200)), |i, t, out| {
            out.nums(t.time(i, |i| i.ss.chunks(2).map(|p| strsim::levenshtein(&p[0], &p[1]) as u64).collect::<Vec<_>>()))
        }),
        bench("strsim.damerau", "strsim", "Damerau-Levenshtein, 200 pairs of names", Input::texts(pairs(200)), |i, t, out| {
            out.nums(t.time(i, |i| i.ss.chunks(2).map(|p| strsim::damerau_levenshtein(&p[0], &p[1]) as u64).collect::<Vec<_>>()))
        }),
        bench("strsim.jaro_winkler", "strsim", "200 pairs of names", Input::texts(pairs(200)), |i, t, out| {
            t.time(i, |i| i.ss.chunks(2).map(|p| strsim::jaro_winkler(&p[0], &p[1])).collect::<Vec<_>>()).into_iter().for_each(|x| out.float(x))
        }),
        bench("normalization.nfc", "unicode-normalization", "64 KiB of text in many scripts", Input::text(mixed(1 << 16)), |i, t, out| {
            out.text(&t.time(i, |i| i.s.nfc().collect::<String>()))
        }),
        bench("normalization.nfd", "unicode-normalization", "64 KiB of text in many scripts", Input::text(mixed(1 << 16)), |i, t, out| {
            out.text(&t.time(i, |i| i.s.nfd().collect::<String>()))
        }),
        bench("normalization.nfkc_ascii", "unicode-normalization", "64 KiB of ASCII text", Input::text(prose(1 << 16)), |i, t, out| {
            out.text(&t.time(i, |i| i.s.nfkc().collect::<String>()))
        }),
        bench("segmentation.words", "unicode-segmentation", "64 KiB of text in many scripts", Input::text(mixed(1 << 16)), |i, t, out| {
            out.num(t.time(i, |i| i.s.unicode_words().fold(0, |s, w| mix(s, w.len() as u64))))
        }),
        bench("segmentation.words_ascii", "unicode-segmentation", "64 KiB of ASCII text", Input::text(prose(1 << 16)), |i, t, out| {
            out.num(t.time(i, |i| i.s.unicode_words().fold(0, |s, w| mix(s, w.len() as u64))))
        }),
        bench("segmentation.sentences", "unicode-segmentation", "64 KiB of text in many scripts", Input::text(mixed(1 << 16)), |i, t, out| {
            out.num(t.time(i, |i| i.s.split_sentence_bounds().fold(0, |s, w| mix(s, w.len() as u64))))
        }),
        bench("humantime.parse", "humantime", "1,000 durations", Input::texts(numbers(1000, 1 << 31).iter().map(|&x| humantime::format_duration(std::time::Duration::from_millis(x)).to_string()).collect()), |i, t, out| {
            out.nums(t.time(i, |i| i.ss.iter().map(|s| humantime::parse_duration(s).unwrap().as_nanos() as u64).collect::<Vec<_>>()))
        }),
        bench("humantime.format", "humantime", "1,000 durations", Input::nums(numbers(1000, 1 << 31)), |i, t, out| {
            out.texts(t.time(i, |i| i.xs.iter().map(|&x| humantime::format_duration(std::time::Duration::from_nanos(x * 999_983)).to_string()).collect::<Vec<_>>()))
        }),
        bench("winnow.sum", "winnow", "Evaluate 16 KiB of nested sums", Input::text(formula(1 << 14)), |i, t, out| {
            out.num(t.time(i, |i| sum(&mut i.s.as_str()).unwrap()))
        }),
        bench("crc.32", "crc", "CRC-32/ISO-HDLC of 64 KiB", Input::bytes(noise(1 << 16)), |i, t, out| {
            const CRC: crc::Crc<u32> = crc::Crc::<u32>::new(&crc::CRC_32_ISO_HDLC);
            out.num(t.time(i, |i| CRC.checksum(&i.b)).into())
        }),
        bench("crc.16", "crc", "CRC-16/XMODEM of 64 KiB", Input::bytes(noise(1 << 16)), |i, t, out| {
            const CRC: crc::Crc<u16> = crc::Crc::<u16>::new(&crc::CRC_16_XMODEM);
            out.num(t.time(i, |i| CRC.checksum(&i.b)).into())
        }),
        bench("encoding.sjis_decode", "encoding_rs", "48 KiB of Japanese in Shift_JIS", Input::bytes(encoding_rs::SHIFT_JIS.encode(&japanese(1 << 16)).0), |i, t, out| {
            out.text(&t.time(i, |i| encoding_rs::SHIFT_JIS.decode(&i.b).0.into_owned()))
        }),
        bench("encoding.sjis_encode", "encoding_rs", "64 KiB of Japanese to Shift_JIS", Input::text(japanese(1 << 16)), |i, t, out| {
            out.bytes(&t.time(i, |i| encoding_rs::SHIFT_JIS.encode(&i.s).0.into_owned()))
        }),
        bench("encoding.latin_decode", "encoding_rs", "64 KiB of windows-1252", Input::bytes(prose(1 << 16).replace("e ", "é ").chars().map(|c| c as u8).collect::<Vec<_>>()), |i, t, out| {
            out.text(&t.time(i, |i| encoding_rs::WINDOWS_1252.decode(&i.b).0.into_owned()))
        }),
        bench("bs58.encode", "bs58", "200 keys of 32 bytes", Input::bytes(noise(6400)), |i, t, out| {
            out.texts(t.time(i, |i| i.b.chunks(32).map(|k| bs58::encode(k).into_string()).collect::<Vec<_>>()))
        }),
        bench("bs58.decode", "bs58", "200 keys of 32 bytes", Input::texts(noise(6400).chunks(32).map(|k| bs58::encode(k).into_string()).collect()), |i, t, out| {
            t.time(i, |i| i.ss.iter().map(|s| bs58::decode(s).into_vec().unwrap()).collect::<Vec<_>>()).iter().for_each(|k| out.bytes(k))
        }),
        bench("cobs.encode", "cobs", "64 KiB", Input::bytes(noise(1 << 16)), |i, t, out| out.bytes(&t.time(i, |i| cobs::encode_vec(&i.b)))),
        bench("cobs.decode", "cobs", "64 KiB", Input::bytes(cobs::encode_vec(&noise(1 << 16))), |i, t, out| {
            out.bytes(&t.time(i, |i| cobs::decode_vec(&i.b).unwrap()))
        }),
        bench("bzip2.compress", "bzip2", "128 KiB of English text, level 9", Input::bytes(prose(1 << 17)), |i, t, out| out.bytes(&t.time(i, |i| packed(&i.b)))),
        bench("bzip2.decompress", "bzip2", "128 KiB of English text", Input::bytes(packed(prose(1 << 17).as_bytes())), |i, t, out| {
            use std::io::Read;
            out.bytes(&t.time(i, |i| {
                let mut plain = Vec::new();
                bzip2::read::MultiBzDecoder::new(&i.b[..]).read_to_end(&mut plain).unwrap();
                plain
            }))
        }),
        // 1 つの列に続く文字が 17 種類を超えると、weezl は項目を 1 つ登録し損ねて出力が変わる。16 色なら起きない。
        bench("lzw.encode", "weezl", "256 x 256 pixels in 16 colours, GIF order", Input::bytes(palette_image(256)), |i, t, out| {
            out.bytes(&t.time(i, |i| weezl::encode::Encoder::new(weezl::BitOrder::Lsb, 8).encode(&i.b).unwrap()))
        }),
        bench("lzw.decode", "weezl", "256 x 256 pixels in 16 colours, GIF order", Input::bytes(weezl::encode::Encoder::new(weezl::BitOrder::Lsb, 8).encode(&palette_image(256)).unwrap()), |i, t, out| {
            out.bytes(&t.time(i, |i| weezl::decode::Decoder::new(weezl::BitOrder::Lsb, 8).decode(&i.b).unwrap()))
        }),
        bench("email.parse", "email_address", "1,000 addresses", Input::texts(names(1000).iter().map(|n| format!("{}@{}.example.com", n.replace(' ', "."), n.replace([' ', '_'], "-"))).collect()), |i, t, out| {
            use std::str::FromStr;
            out.texts(t.time(i, |i| i.ss.iter().map(|s| email_address::EmailAddress::from_str(s).unwrap()).collect::<Vec<_>>()).iter().map(|a| a.domain().to_ascii_lowercase()))
        }),
        bench("unit_prefix.decimal", "unit-prefix", "10,000 numbers", Input::nums(numbers(10000, 1 << 31)), |i, t, out| {
            use unit_prefix::NumberPrefix;
            out.near(t.time(i, |i| i.xs.iter().fold(0.0, |s, &x| match NumberPrefix::decimal(x as f64) {
                NumberPrefix::Standalone(x) | NumberPrefix::Prefixed(_, x) => s + x,
            })))
        }),
        bench("complex.arithmetic", "num-complex", "10,000 steps of z * w + c, then a division", Input::floats(floats(20000)), |i, t, out| {
            use num_complex::Complex;
            let z = t.time(i, |i| i.fs.chunks(2).fold(Complex::new(0.5, 0.25), |z, c| {
                let c = Complex::new(c[0], c[1]);
                (z * Complex::new(0.3, -0.4) + c) / Complex::new(1.5, 0.5)
            }));
            out.float(z.re);
            out.float(z.im)
        }),
        bench("complex.exp", "num-complex", "exp and ln of 1,000 numbers", Input::floats(floats(2000)), |i, t, out| {
            use num_complex::Complex;
            let z = t.time(i, |i| i.fs.chunks(2).fold(Complex::new(0.0, 0.0), |z, c| z + Complex::new(c[0].sin(), c[1]).exp().ln()));
            out.near(z.re);
            out.near(z.im)
        }),
        bench("bidi.levels", "unicode-bidi", "64 KiB of Hebrew, Arabic and English", Input::text(bidi_text()), |i, t, out| {
            out.bytes(&t.time(i, |i| unicode_bidi::BidiInfo::new(&i.s, None).levels.iter().map(|l| l.number()).collect::<Vec<u8>>()))
        }),
        bench("linebreak.find", "icu_segmenter", "64 KiB of English text", Input::text(prose(1 << 16)), |i, t, out| {
            thread_local! {
                static LINES: icu_segmenter::LineSegmenter = icu_segmenter::LineSegmenter::try_new_17_for_non_complex_script_unstable(
                    &icu_segmenter::provider::Baked, Default::default(),
                ).unwrap();
            }
            let found = LINES.with(|lines| t.time(i, |i| lines.as_borrowed().segment_str(&i.s).collect::<Vec<usize>>()));
            out.nums(found.into_iter().filter(|&at| at > 0).map(|at| at as u64))
        }),
        bench("smawk.online", "smawk", "Online column minima of 2,000 columns", Input::nums(numbers(2000, 1 << 20).into_iter().sorted().collect()).n(1000), |i, t, out| {
            let square = |a: u64, b: u64| a.abs_diff(b) * a.abs_diff(b);
            let found = t.time(i, |i| smawk::online_column_minima(i.n, i.xs.len(), |known, a, b| known[a].1 + square(i.xs[b], i.xs[a] + i.n)));
            out.nums(found.into_iter().map(|(_, x)| x))
        }),
        bench("textwrap.first_fit", "textwrap", "64 KiB of English to 72 columns", Input::text(paragraph()), |i, t, out| {
            let options = textwrap::Options::new(72).wrap_algorithm(textwrap::WrapAlgorithm::FirstFit).word_separator(textwrap::WordSeparator::AsciiSpace);
            out.texts(t.time(i, |i| textwrap::wrap(&i.s, &options)))
        }),
        bench("textwrap.optimal_fit", "textwrap", "64 KiB of English to 72 columns", Input::text(paragraph()), |i, t, out| {
            let options = textwrap::Options::new(72).word_separator(textwrap::WordSeparator::AsciiSpace);
            out.texts(t.time(i, |i| textwrap::wrap(&i.s, &options)))
        }),
        bench("half.from_f32", "half", "10,000 numbers to binary16", Input::floats(floats(10000)), |i, t, out| {
            out.num(t.time(i, |i| i.fs.iter().fold(0, |s, &x| mix(s, half::f16::from_f32(x as f32).to_bits().into()))))
        }),
        bench("half.to_f32", "half", "10,000 numbers from binary16", Input::nums(numbers(10000, 31743)), |i, t, out| {
            out.num(t.time(i, |i| i.xs.iter().fold(0, |s, &x| mix(s, half::f16::from_bits(x as u16).to_f32().to_bits().into()))))
        }),
        bench("ucd.identifiers", "unicode-ident", "Which characters of 64 KiB can start or continue a name", Input::text(mixed(1 << 16)), |i, t, out| {
            out.num(t.time(i, |i| i.s.chars().fold(0, |n, c| n + u64::from(unicode_ident::is_xid_start(c)) + u64::from(unicode_ident::is_xid_continue(c)))))
        }),
        bench("ucd.script", "unicode-script", "The script of each character in 64 KiB", Input::text(mixed(1 << 16)), |i, t, out| {
            use unicode_script::{Script, UnicodeScript};
            out.num(t.time(i, |i| i.s.chars().filter(|c| c.script() == Script::Han).count()) as u64)
        }),
        bench("stringprep.saslprep", "stringprep", "1,000 names in many scripts", Input::texts(mixed(1 << 14).split([' ', '\n']).filter(|s| stringprep::saslprep(s).is_ok()).take(1000).map(String::from).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| stringprep::saslprep(s).unwrap().into_owned()).collect::<Vec<_>>()))
        }),
        bench("truncate.end", "unicode-truncate", "1,000 names to 12 columns", Input::texts(names(1000)).n(12), |i, t, out| {
            use unicode_truncate::UnicodeTruncateStr;
            out.num(t.time(i, |i| i.ss.iter().fold(0, |n, s| mix(n, s.unicode_truncate(i.n as usize).0.len() as u64))))
        }),
        bench("rng.pcg64", "rand_pcg", "10,000 numbers", Input::default().n(42), |i, t, out| {
            use rand_pcg::rand_core::{Rng, SeedableRng};
            out.num(t.time(i, |i| { let mut r = rand_pcg::Pcg64::seed_from_u64(i.n); (0..10000).fold(0, |s, _| mix(s, r.next_u64())) }))
        }),
        bench("rng.xoshiro256", "rand_xoshiro", "10,000 numbers", Input::default().n(42), |i, t, out| {
            use rand_pcg::rand_core::{Rng, SeedableRng};
            out.num(t.time(i, |i| { let mut r = rand_xoshiro::Xoshiro256PlusPlus::seed_from_u64(i.n); (0..10000).fold(0, |s, _| mix(s, r.next_u64())) }))
        }),
        bench("distr.normal", "rand_distr", "10,000 numbers", Input::default().n(42), |i, t, out| {
            use rand_distr::Distribution;
            use rand_pcg::rand_core::SeedableRng;
            out.near(t.time(i, |i| {
                let mut r = rand_xoshiro::Xoshiro256PlusPlus::seed_from_u64(i.n);
                let normal = rand_distr::Normal::new(10.0, 2.0).unwrap();
                (0..10000).fold(0.0, |s, _| s + normal.sample(&mut r))
            }))
        }),
        bench("distr.gamma", "rand_distr", "10,000 numbers", Input::default().n(42), |i, t, out| {
            use rand_distr::Distribution;
            use rand_pcg::rand_core::SeedableRng;
            out.near(t.time(i, |i| {
                let mut r = rand_xoshiro::Xoshiro256PlusPlus::seed_from_u64(i.n);
                let gamma = rand_distr::Gamma::new(2.5, 1.5).unwrap();
                (0..10000).fold(0.0, |s, _| s + gamma.sample(&mut r))
            }))
        }),
        bench("seahash.hash", "seahash", "64 KiB", Input::bytes(noise(1 << 16)), |i, t, out| out.num(t.time(i, |i| seahash::hash(&i.b)))),
        bench("approx.near", "approx", "Compare 5,000 pairs", Input::floats(floats(5000).into_iter().flat_map(|x| [x, x * (1.0 + 1e-12)]).collect()), |i, t, out| {
            out.num(t.time(i, |i| i.fs.chunks(2).filter(|p| approx::ulps_eq!(p[0], p[1], epsilon = 0.0, max_ulps = 5000)).count()) as u64)
        }),
        bench("js_number.format", "ryu-js", "10,000 numbers", Input::floats(floats(10000)), |i, t, out| {
            out.texts(t.time(i, |i| i.fs.iter().map(|&x| ryu_js::Buffer::new().format(x).to_string()).collect::<Vec<_>>()))
        }),
        bench("color_quant.learn", "color_quant", "256 colours for 128 x 128 pixels", Input::bytes(pixels(128)), |i, t, out| {
            out.bytes(&t.time(i, |i| color_quant::NeuQuant::new(10, 256, &i.b).color_map_rgba()))
        }),
        bench("ddsketch.add", "sketches-ddsketch", "Add 10,000 numbers, read 4 quantiles", Input::floats(floats(10000).iter().map(|x| x.abs()).collect()), |i, t, out| {
            t.time(i, |i| {
                let mut s = sketches_ddsketch::DDSketch::default();
                i.fs.iter().for_each(|&x| s.add(x));
                [0.5, 0.9, 0.99, 0.999].map(|q| s.quantile(q).unwrap().unwrap())
            }).into_iter().for_each(|x| out.near(x))
        }),
        bench("ndarray.dot", "ndarray", "Multiply 64 x 64 matrices", Input::floats(floats(8192).iter().map(|x| x.round()).collect()).n(64), |i, t, out| {
            let n = i.n as usize;
            let half = |k: usize| ndarray::Array2::from_shape_vec((n, n), i.fs[k * n * n..][..n * n].to_vec()).unwrap();
            t.time(&(half(0), half(1)), |(a, b)| a.dot(b)).iter().for_each(|&x| out.float(x))
        }),
        bench("ndarray.fold_axis", "ndarray", "Sum the columns of a 256 x 256 array", Input::nums(numbers(65536, 1000)).n(256), |i, t, out| {
            let n = i.n as usize;
            let a = ndarray::Array2::from_shape_vec((n, n), i.xs.clone()).unwrap();
            out.nums(t.time(&a, |a| a.fold_axis(ndarray::Axis(0), 0u64, |s, x| s + x)))
        }),
    ]
}

pub fn japanese(len: usize) -> String {
    sentences(&["日本語", "の", "文字", "コード", "を", "変換", "する", "ライブラリ", "は", "速い", "ｶﾅ", "abc", "東京都", "です。"], len, 9).replace(' ', "")
}

/// なだらかな色の変化に、少しだけ雑音を足した RGBA。
pub fn pixels(side: usize) -> Vec<u8> {
    let mut dice = Dice::new(10);
    (0..side * side).flat_map(|k| {
        let (x, y) = (k % side, k / side);
        [x * 255 / side, y * 255 / side, (x + y) * 127 / side + dice.below(9), 255].map(|c| c as u8)
    }).collect()
}

/// 16 色の画像。
pub fn palette_image(side: usize) -> Vec<u8> {
    let mut dice = Dice::new(11);
    (0..side * side).map(|k| ((k % side / 24 + k / side / 16 + dice.below(8) / 7) % 16) as u8).collect()
}
