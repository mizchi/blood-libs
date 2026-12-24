//! 画像・音声・文書・そのほかのファイル形式
use crate::crypto::bytes;
use crate::Case;
use std::io::Cursor;

fn or_error<E>(r: Result<String, E>) -> String {
    r.unwrap_or("error".into())
}

fn y4m(c: &Case) -> Result<String, y4m::Error> {
    let mut d = y4m::Decoder::new_with_limits(&c.p[..], y4m::Limits { bytes: 1000000 })?;
    let mut out = Vec::new();
    let mut e = y4m::encode(d.get_width(), d.get_height(), d.get_framerate()).with_pixel_aspect(d.get_pixel_aspect()).with_colorspace(d.get_colorspace());
    for f in d.get_raw_params().split(|&b| b == b' ').filter(|f| f.first() == Some(&b'X')) {
        e = e.append_vendor_extension(y4m::VendorExtensionString::new(f[1..].to_vec())?);
    }
    let mut e = e.write_header(&mut out)?;
    // 1 バイトも残っていないときだけを終わりとみなす。本物はフレームの前で切れても終わりとして返す。
    let head = c.p.iter().position(|&b| b == b'\n').unwrap() + 1;
    let mut left = c.p.len() - head;
    while left > 0 {
        let frame = d.read_frame()?;
        left -= 6 + frame.get_raw_params().map_or(0, |p| p.len() + 1) + frame.get_y_plane().len() + 2 * frame.get_u_plane().len();
        e.write_frame(&frame)?;
    }
    drop(e);
    Ok(bytes(&out))
}

fn wav(c: &Case) -> Result<String, hound::Error> {
    let mut r = hound::WavReader::new(&c.p[..])?;
    let s = r.spec();
    let mut out = format!("{} {} {} ", s.sample_rate, s.channels, s.bits_per_sample);
    if s.sample_format == hound::SampleFormat::Float {
        for x in r.samples::<f32>() { out += &format!("f{} ", x?.to_bits()) }
    } else {
        for x in r.samples::<i32>() { out += &format!("{} ", x?) }
    }
    Ok(out)
}

fn wav_write(c: &Case) -> Result<String, hound::Error> {
    let float = c.a == "f";
    let spec = hound::WavSpec {
        channels: c.ys[1] as u16,
        sample_rate: c.ys[0] as u32,
        bits_per_sample: c.ys[2] as u16,
        sample_format: if float { hound::SampleFormat::Float } else { hound::SampleFormat::Int },
    };
    let mut out = Cursor::new(Vec::new());
    let mut w = hound::WavWriter::new(&mut out, spec)?;
    for &x in &c.xs {
        if float { w.write_sample(f32::from_bits(x as u32))? } else { w.write_sample((x as i64 - (1 << 31)) as i32)? }
    }
    w.finalize()?;
    Ok(bytes(out.get_ref()))
}

fn ogg(c: &Case) -> Result<String, ogg::OggReadError> {
    let mut r = ogg::PacketReader::new(Cursor::new(&c.p));
    let mut out = String::new();
    while let Some(p) = r.read_packet()? {
        let position = if p.last_in_page() { p.absgp_page().to_string() } else { "-".into() };
        out += &format!("{} {} {} {position}{}", p.stream_serial(), p.first_in_stream(), p.last_in_stream(), bytes(&p.data));
    }
    // 見出しの途中で切れたページを、本物は黙って終わりとみなす。
    match c.p.windows(4).rposition(|w| w == b"OggS") {
        Some(at) if c.p.len() - at < 27 => Err(ogg::OggReadError::InvalidData),
        _ => Ok(out),
    }
}

fn ogg_write(c: &Case) -> String {
    use ogg::PacketWriteEndInfo::*;
    let mut w = ogg::PacketWriter::new(Vec::new());
    for (i, x) in c.xs.chunks(4).enumerate() {
        let data: Vec<u8> = (0..x[1]).map(|k| (i as u64 + k) as u8).collect();
        w.write_packet(data, x[0] as u32, [NormalPacket, EndPage, EndStream][x[3] as usize], x[2]).unwrap();
    }
    bytes(&w.into_inner())
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "y4m" => or_error(y4m(c)),
        "wav" => or_error(wav(c)),
        "wav.write" => or_error(wav_write(c)),
        "ogg" => or_error(ogg(c)),
        "ogg.write" => ogg_write(c),
        _ => return None,
    })
}
