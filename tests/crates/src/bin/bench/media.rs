//! bench/media.blood と対になる。大きなファイルは、ここで小さく組み立てる。
use crate::*;
use std::io::{Cursor, Read, Write};

/// 目の粗い模様。y4m と TIFF と fax の絵に使う。
fn shades(width: usize, height: usize, channels: usize) -> Vec<u8> {
    (0..height).flat_map(|y| (0..width).flat_map(move |x| (0..channels).map(move |c| ((x * (c + 1) + y * 2) / 7 * 3 + (x / 16 + y / 16) % 2 * 40) as u8))).collect()
}

fn film() -> Vec<u8> {
    let mut all = vec![];
    let mut e = y4m::encode(160, 120, y4m::Ratio::new(25, 1)).with_colorspace(y4m::Colorspace::C420).write_header(&mut all).unwrap();
    for _ in 0..20 { e.write_frame(&y4m::Frame::new([&shades(160, 120, 1), &shades(80, 60, 1), &shades(80, 60, 1)], None)).unwrap(); }
    drop(e);
    all
}

fn sound() -> Vec<u8> {
    let mut w = ogg::PacketWriter::new(vec![]);
    for k in 0..200 {
        let end = if k == 199 { ogg::PacketWriteEndInfo::EndStream } else if k % 8 == 7 { ogg::PacketWriteEndInfo::EndPage } else { ogg::PacketWriteEndInfo::NormalPacket };
        w.write_packet(noise(300 + k as usize * 3), 7, end, k * 960).unwrap();
    }
    w.into_inner()
}

/// 200 個の /16 に国の名前を付けた IPv4 の表。
fn countries() -> Vec<u8> {
    fn text(s: &str) -> Vec<u8> { [&[2 << 5 | s.len() as u8], s.as_bytes()].concat() }
    fn whole(kind: u8, n: u64) -> Vec<u8> {
        let b: Vec<u8> = n.to_be_bytes().into_iter().skip_while(|&b| b == 0).collect();
        let head = if kind < 8 { vec![kind << 5 | b.len() as u8] } else { vec![b.len() as u8, kind - 7] };
        [head, b].concat()
    }
    let map = |all: &[(&str, Vec<u8>)]| -> Vec<u8> { all.iter().fold(vec![7 << 5 | all.len() as u8], |out, (k, v)| [out, text(k), v.clone()].concat()) };
    let (mut section, mut places) = (vec![], vec![]);
    for (code, name) in [("JP", "Japan"), ("FR", "France"), ("NO", "Norway"), ("US", "United States")] {
        places.push(section.len());
        section.extend(map(&[("country", map(&[("iso_code", text(code)), ("names", map(&[("en", text(name))]))])), ("geoname_id", whole(6, 1861060))]));
    }
    // 0 は行き先なし。葉は 1 からの番号に印を付けて置く。
    let mut nodes = vec![[0usize; 2]];
    for (k, x) in numbers(200, 1 << 16).into_iter().enumerate() {
        let mut at = 0;
        for bit in (1..16).rev() {
            let side = (x >> bit & 1) as usize;
            if nodes[at][side] == 0 || nodes[at][side] >= 1 << 40 { nodes.push([0; 2]); nodes[at][side] = nodes.len() - 1; }
            at = nodes[at][side];
        }
        if nodes[at][(x & 1) as usize] == 0 { nodes[at][(x & 1) as usize] = (1 << 40) + k % 4 }
    }
    let count = nodes.len();
    let mut out: Vec<u8> = nodes.iter().flatten().flat_map(|&x| {
        let record = if x == 0 { count } else if x >= 1 << 40 { count + 16 + places[x - (1 << 40)] } else { x };
        (record as u32).to_be_bytes()[1..].to_vec()
    }).collect();
    out.extend([0; 16]);
    out.extend(section);
    out.extend(b"\xab\xcd\xefMaxMind.com");
    out.extend(map(&[("binary_format_major_version", whole(5, 2)), ("binary_format_minor_version", whole(5, 0)), ("build_epoch", whole(9, 1700000000)), ("database_type", text("Test-City")),
        ("description", map(&[("en", text("a test"))])), ("ip_version", whole(5, 4)), ("languages", vec![1, 4, 2 << 5 | 2, b'e', b'n']), ("node_count", whole(6, count as u64)), ("record_size", whole(5, 24))]));
    out
}

/// 旗 38、数 15、文字列 200 の、古い形の項目。
fn terminal() -> Vec<u8> {
    let names = b"xterm|xterm terminal emulator\0";
    let (mut table, mut offsets) = (vec![], vec![]);
    for k in 0..200 {
        if k % 3 == 0 { offsets.push(-1i16) } else {
            offsets.push(table.len() as i16);
            table.extend(format!("\x1b[%i%p1%d;%p2%d{}\0", (b'A' + k % 26) as char).bytes());
        }
    }
    let mut out: Vec<u8> = [0x011ai16, names.len() as i16, 38, 15, 200, table.len() as i16].iter().flat_map(|n| n.to_le_bytes()).collect();
    out.extend(names);
    out.extend((0..38).map(|k| (k % 2) as u8));
    if out.len() % 2 == 1 { out.push(0) }
    out.extend((0..15i16).chain(offsets).flat_map(|n| n.to_le_bytes()));
    out.extend(table);
    out
}

fn source_map() -> String {
    let mut b = sourcemap::SourceMapBuilder::new(Some("all.js"));
    let mut dice = Dice::new(50);
    for line in 0..200 {
        let mut column = 0;
        for _ in 0..15 {
            b.add(line, column, dice.below(3000) as u32, dice.below(80) as u32, Some(["a.ts", "b.ts", "c.ts"][dice.below(3)]), (dice.below(3) == 0).then_some(WORDS[dice.below(40)]), false);
            column += 1 + dice.below(12) as u32;
        }
    }
    let mut all = vec![];
    b.into_sourcemap().to_writer(&mut all).unwrap();
    String::from_utf8(all).unwrap()
}

fn picture() -> Vec<u8> {
    let mut all = Cursor::new(vec![]);
    let mut e = tiff::encoder::TiffEncoder::new(&mut all).unwrap().with_compression(tiff::encoder::Compression::Lzw);
    e.write_image::<tiff::encoder::colortype::RGB8>(200, 200, &shades(200, 200, 3)).unwrap();
    all.into_inner()
}

/// 1 ビットずつの絵。1 が黒。
fn letterforms() -> Vec<u8> {
    let dark = |x: usize, y: usize| (x / 9 + y / 14) % 3 == 0 && (x * x / 40 + y * y / 50) % 5 < 3;
    (0..400).flat_map(|y| (0..64).map(move |k| (0..8).fold(0, |b, n| b << 1 | dark(8 * k + n, y) as u8))).collect()
}
fn fax_encode(rows: &[u8]) -> Vec<u8> {
    let mut e = fax::encoder::Encoder::new(fax::VecWriter::new());
    for row in rows.chunks(64) { e.encode_line(fax::slice_bits(row).map(|b| if b { fax::Color::Black } else { fax::Color::White }), 512).unwrap(); }
    e.finish().unwrap().finish()
}

fn compound() -> Vec<u8> {
    let mut f = cfb::CompoundFile::create_with_version(cfb::Version::V3, Cursor::new(vec![])).unwrap();
    for k in 0..40 {
        if k % 8 == 0 { f.create_storage(format!("/part{}", k / 8)).unwrap(); }
        f.create_new_stream(format!("/part{}/stream{k}", k / 8)).unwrap().write_all(&noise(if k % 4 == 0 { 9000 } else { 500 })).unwrap();
    }
    f.into_inner().into_inner()
}

/// 200 個のグリフが、それぞれ 24 点の輪を 2 つずつ持つ TrueType。
fn font() -> Vec<u8> {
    let mut dice = Dice::new(51);
    let count = 200u16;
    let be = |all: &[i32]| -> Vec<u8> { all.iter().flat_map(|&x| (x as u16).to_be_bytes()).collect() };
    let (mut glyf, mut loca) = (vec![], vec![0u32]);
    for _ in 0..count {
        glyf.extend(be(&[2, 0, 0, 1000, 1000, 23, 47, 0]));
        glyf.extend((0..48).map(|k| (k % 2 == 0) as u8));
        glyf.extend(be(&(0..96).map(|_| dice.below(120) as i32 - 60).collect::<Vec<_>>()));
        loca.push(glyf.len() as u32);
    }
    let head = [be(&[1, 0, 1, 0, 0, 0, 0x5F0F, 0x3CF5, 0, 1000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1000, 1000, 0, 8, 2, 1, 0])].concat();
    let cmap = {
        let (first, last) = (0x4E00, 0x4E00 + count as i32 - 2);
        be(&[0, 1, 3, 1, 0, 12, 4, 32, 0, 4, 4, 1, 0, last, 0xFFFF, 0, first, 0xFFFF, 1 - first, 1, 0, 0])
    };
    let tables: Vec<(&[u8; 4], Vec<u8>)> = vec![
        (b"cmap", cmap), (b"glyf", glyf), (b"head", head), (b"hhea", be(&[1, 0, 800, -200, 0, 1000, 0, 0, 1000, 1, 0, 0, 0, 0, 0, 0, 0, count as i32])),
        (b"hmtx", (0..count as i32).flat_map(|k| be(&[500 + k, 0])).collect()), (b"loca", loca.iter().flat_map(|x| x.to_be_bytes()).collect()),
        (b"maxp", be(&[1, 0, count as i32, 48, 2, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0])),
    ];
    let mut at = 12 + 16 * tables.len();
    let (mut out, mut data) = (be(&[1, 0, tables.len() as i32, 64, 2, 48]), vec![]);
    for (tag, table) in tables {
        out.extend(tag);
        for x in [0, at as u32, table.len() as u32] { out.extend(x.to_be_bytes()) }
        data.extend(&table);
        data.resize(data.len().next_multiple_of(4), 0);
        at = at.max(0) + table.len().next_multiple_of(4);
    }
    [out, data].concat()
}

#[derive(Default)]
struct Path(u64, u64);
impl Path {
    fn add(&mut self, points: &[f32]) { points.iter().for_each(|x| self.0 = mix(self.0, (x + 0.0).to_bits().into())); self.1 += 1; }
}
impl ttf_parser::OutlineBuilder for Path {
    fn move_to(&mut self, x: f32, y: f32) { self.add(&[x, y]) }
    fn line_to(&mut self, x: f32, y: f32) { self.add(&[x, y]) }
    fn quad_to(&mut self, x1: f32, y1: f32, x: f32, y: f32) { self.add(&[x1, y1, x, y]) }
    fn curve_to(&mut self, x1: f32, y1: f32, x2: f32, y2: f32, x: f32, y: f32) { self.add(&[x1, y1, x2, y2, x, y]) }
    fn close(&mut self) { self.add(&[]) }
}

const LICENSES: &[&str] = &["MIT OR Apache-2.0", "(MIT AND BSD-3-Clause) OR GPL-2.0-or-later WITH Classpath-exception-2.0", "Apache-2.0 WITH LLVM-exception", "LicenseRef-own AND ISC", "MPL-2.0"];
const VECTORS: &[&str] = &["CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", "CVSS:3.1/AV:L/AC:H/PR:L/UI:R/S:C/C:L/I:N/A:H", "CVSS:3.0/AV:N/AC:L/PR:L/UI:N/S:C/C:L/I:L/A:N", "AV:N/AC:L/Au:N/C:P/I:P/A:C"];

pub fn all() -> Vec<Bench> {
    vec![
        bench("y4m.copy", "y4m", "Read and write 20 frames of 160 x 120", Input::bytes(film()), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let mut d = y4m::decode(&i.b[..]).unwrap();
                let mut all = vec![];
                let mut e = y4m::encode(d.get_width(), d.get_height(), d.get_framerate()).with_pixel_aspect(d.get_pixel_aspect()).with_colorspace(d.get_colorspace()).write_header(&mut all).unwrap();
                while let Ok(f) = d.read_frame() { e.write_frame(&f).unwrap() }
                drop(e);
                all
            }))
        }),
        bench("ogg.read", "ogg", "200 packets, 120 KiB", Input::bytes(sound()), |i, t, out| {
            t.time(i, |i| {
                let (mut r, mut all) = (ogg::PacketReader::new(Cursor::new(&i.b)), vec![]);
                while let Some(p) = r.read_packet().unwrap() { all.push(p.data) }
                all
            }).iter().for_each(|p| out.bytes(p))
        }),
        bench("ogg.write", "ogg", "200 packets, 120 KiB", Input::bytes(noise(1000)), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let mut w = ogg::PacketWriter::new(vec![]);
                for k in 0..200 { w.write_packet(&i.b[..300 + 3 * k as usize], 7, if k % 8 == 7 { ogg::PacketWriteEndInfo::EndPage } else { ogg::PacketWriteEndInfo::NormalPacket }, k * 960).unwrap(); }
                w.into_inner()
            }))
        }),
        bench("cvss.score", "cvss", "500 vectors", Input::texts(VECTORS.iter().cycle().take(500).map(|s| s.to_string()).collect()), |i, t, out| {
            out.nums(t.time(i, |i| i.ss.iter().map(|s| (s.parse::<cvss::Cvss>().unwrap().score() * 10.0).round() as u64).collect::<Vec<_>>()))
        }),
        bench("spdx.allows", "spdx", "Parse and decide 500 expressions", Input::texts(LICENSES.iter().cycle().take(500).map(|s| s.to_string()).collect()), |i, t, out| {
            out.nums(t.time(i, |i| {
                let accepted = ["MIT", "Apache-2.0", "ISC"].map(|s| spdx::Licensee::parse(s).unwrap());
                i.ss.iter().map(|s| spdx::Expression::parse(s).unwrap().evaluate(|r| accepted.iter().any(|l| l.satisfies(r))) as u64).collect::<Vec<_>>()
            }))
        }),
        bench("terminfo.parse", "terminfo", "One entry with 133 strings", Input::bytes(terminal()), |i, t, out| {
            let d = t.time(i, |i| terminfo::Database::from_buffer(&i.b).unwrap());
            for name in ["cup", "smcup", "cols", "bold"] {
                out.text(&d.raw(name).map_or("-".into(), |v| match v { terminfo::Value::String(s) => String::from_utf8(s.clone()).unwrap(), terminfo::Value::Number(n) => n.to_string(), _ => "yes".into() }))
            }
        }),
        bench("terminfo.expand", "terminfo", "Move the cursor 200 times, set 200 colours", Input::nums(numbers(400, 200)), |i, t, out| {
            use terminfo::{expand::Parameter, Expand};
            out.bytes(&t.time(i, |i| {
                let mut all = vec![];
                for p in i.xs.chunks(2) {
                    let p = [Parameter::Number(p[0] as i32), Parameter::Number(p[1] as i32)];
                    b"\x1b[%i%p1%d;%p2%dH"[..].expand(&mut all, &p, &mut Default::default()).unwrap();
                    b"\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m"[..].expand(&mut all, &p, &mut Default::default()).unwrap();
                }
                all
            }))
        }),
        bench("maxminddb.lookup", "maxminddb", "1,000 addresses, 200 networks", Input { b: countries(), ss: numbers(2000, 1 << 16).chunks(2).enumerate().map(|(k, x)| {
            let x = if k % 2 == 0 { x[0] } else { numbers(200, 1 << 16)[k % 200] };
            format!("{}.{}.1.2", x >> 8, x & 255)
        }).collect(), ..Input::default() }, |i, t, out| {
            #[derive(serde::Deserialize)]
            struct Country<'a> { iso_code: &'a str }
            #[derive(serde::Deserialize)]
            struct City<'a> { #[serde(borrow)] country: Country<'a> }
            let db = maxminddb::Reader::from_source(&i.b[..]).unwrap();
            let addresses: Vec<std::net::IpAddr> = i.ss.iter().map(|s| s.parse().unwrap()).collect();
            out.texts(t.time(&(db, addresses), |(db, all)| all.iter().map(|&a| db.lookup(a).unwrap().decode::<City>().unwrap().map_or("-".to_string(), |c| c.country.iso_code.to_string())).collect::<Vec<_>>()))
        }),
        bench("iso8601.parse", "ixdtf", "1,000 moments", Input::texts((0..1000).map(|k| format!("20{:02}-{:02}-{:02}T{:02}:{:02}:09.{k:03}{}", k % 90 + 10, k % 12 + 1, k % 28 + 1, k % 24, k % 60, ["Z", "+09:00", "-03:30[America/St_Johns]", "+01:00[Europe/Paris][u-ca=gregory]"][k % 4])).collect()), |i, t, out| {
            out.num(t.time(i, |i| i.ss.iter().fold(0, |s, x| {
                let r = ixdtf::parsers::IxdtfParser::from_str(x).parse().unwrap();
                let (d, c) = (r.date.unwrap(), r.time.unwrap());
                [d.year as u64, d.month as u64, d.day as u64, c.hour as u64, c.minute as u64, c.second as u64, c.fraction.unwrap().to_truncated_nanoseconds() as u64].into_iter().fold(s, mix)
            })))
        }),
        bench("sourcemap.parse", "sourcemap", "3,000 mappings", Input::text(source_map()), |i, t, out| {
            let m = t.time(i, |i| sourcemap::SourceMap::from_slice(i.s.as_bytes()).unwrap());
            out.nums(m.tokens().flat_map(|t| [t.get_dst_line(), t.get_dst_col(), t.get_src_line(), t.get_src_col()]).map(u64::from))
        }),
        bench("sourcemap.lookup", "sourcemap", "1,000 places among 3,000 mappings", Input { s: source_map(), xs: numbers(2000, 200), ..Input::default() }, |i, t, out| {
            let m = sourcemap::SourceMap::from_slice(i.s.as_bytes()).unwrap();
            out.num(t.time(&(m, i), |(m, i)| i.xs.chunks(2).fold(0, |s, p| m.lookup_token(p[0] as u32, p[1] as u32).map_or(s, |t| mix(mix(s, t.get_src_line().into()), t.get_src_col().into())))))
        }),
        bench("zopfli.deflate", "zopfli", "8 KiB of text, 5 iterations", Input::text(prose(1 << 13)), |i, t, out| {
            let options = zopfli::Options { iteration_count: 5.try_into().unwrap(), ..Default::default() };
            out.bytes(&t.time(&(options, i), |(options, i)| { let mut all = vec![]; zopfli::compress(*options, zopfli::Format::Deflate, i.s.as_bytes(), &mut all).unwrap(); all }))
        }),
        bench("tiff.read", "tiff", "200 x 200 pixels in RGB, LZW", Input::bytes(picture()), |i, t, out| {
            let tiff::decoder::DecodingResult::U8(all) = t.time(i, |i| tiff::decoder::Decoder::new(Cursor::new(&i.b)).unwrap().read_image().unwrap()) else { unreachable!() };
            out.bytes(&all)
        }),
        bench("fax.encode", "fax", "512 x 400 pixels, Group 4", Input::bytes(letterforms()), |i, t, out| out.bytes(&t.time(i, |i| fax_encode(&i.b)))),
        bench("fax.decode", "fax", "512 x 400 pixels, Group 4", Input::bytes(fax_encode(&letterforms())), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let (mut all, mut at) = (vec![0u8; 64 * 400], 0);
                fax::decoder::decode_g4(i.b.iter().copied(), 512, Some(400), |row| {
                    for (x, color) in fax::decoder::pels(row, 512).enumerate() { all[at + x / 8] |= ((color == fax::Color::Black) as u8) << (7 - x % 8) }
                    at += 64;
                }).unwrap();
                all
            }))
        }),
        bench("cfb.read", "cfb", "40 streams, 105 KiB", Input::bytes(compound()), |i, t, out| {
            t.time(i, |i| {
                let mut f = cfb::CompoundFile::open(Cursor::new(&i.b[..])).unwrap();
                let paths: Vec<_> = f.walk().filter(|e| e.is_stream()).map(|e| e.path().to_owned()).collect();
                paths.into_iter().map(|p| { let mut data = vec![]; f.open_stream(p).unwrap().read_to_end(&mut data).unwrap(); data }).collect::<Vec<_>>()
            }).iter().for_each(|d| out.bytes(d))
        }),
        bench("ttf.outline", "ttf-parser", "Outlines of 200 characters", Input::bytes(font()), |i, t, out| {
            let r = t.time(i, |i| {
                let f = ttf_parser::Face::parse(&i.b, 0).unwrap();
                let mut path = Path::default();
                for k in 0..199 { f.outline_glyph(f.glyph_index(char::from_u32(0x4E00 + k).unwrap()).unwrap(), &mut path).unwrap(); }
                path
            });
            out.nums([r.0, r.1])
        }),
    ]
}
