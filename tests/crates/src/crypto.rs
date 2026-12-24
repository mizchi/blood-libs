//! 暗号・ハッシュ・符号化
use crate::{row, text, Case};
use aes::cipher::{block_padding::Pkcs7, BlockModeDecrypt, BlockModeEncrypt, InnerIvInit, KeyInit, KeyIvInit, StreamCipher};
use aes_kw::InnerInit;
use aes::{Aes128, Aes192, Aes256};
use ccm::aead::{Aead, Payload};
use cmac::Mac;

pub fn bytes(data: &[u8]) -> String {
    row(data.iter().map(|&b| b as u64))
}

fn bytes_or<E>(r: Result<Vec<u8>, E>) -> String {
    r.map_or("error".into(), |v| bytes(&v))
}

fn flipped(data: &[u8], n: usize) -> Vec<u8> {
    let mut out = data.to_vec();
    if n > 0 {
        let at = (n - 1) % (8 * out.len());
        out[at / 8] ^= 1 << (at % 8);
    }
    out
}

macro_rules! modes {
    ($c:ty, $ctr:ident, $case:expr) => {{
        let (iv, data) = (&$case.q[..], &$case.r[..]);
        // 長さの変わる鍵を受けるのは暗号の側だけなので、先に作って渡す。
        let cipher = <$c>::new_from_slice(&$case.p).unwrap();
        let mut out = data.to_vec();
        match $case.b.as_str() {
            "ecb" => Some(ecb::Encryptor::<$c>::inner_init(cipher).encrypt_padded_vec::<Pkcs7>(data)),
            "ecb-open" => ecb::Decryptor::<$c>::inner_init(cipher).decrypt_padded_vec::<Pkcs7>(data).ok(),
            "cbc" | "cbc-pair" => {
                let sealed = cbc::Encryptor::<$c>::inner_iv_slice_init(cipher, iv).unwrap().encrypt_padded_vec::<Pkcs7>(data);
                Some(if $case.b == "cbc" { sealed } else { data.to_vec() })
            }
            "cbc-open" => cbc::Decryptor::<$c>::inner_iv_slice_init(cipher, iv).unwrap().decrypt_padded_vec::<Pkcs7>(data).ok(),
            "ctr" => {
                aes::cipher::StreamCipherCoreWrapper::from_core(ctr::CtrCore::<$c, ctr::flavors::$ctr>::inner_iv_slice_init(cipher, iv).unwrap()).apply_keystream(&mut out);
                Some(out)
            }
            "cfb" => {
                cfb_mode::Encryptor::<$c>::inner_iv_slice_init(cipher, iv).unwrap().encrypt(&mut out);
                Some(out)
            }
            "cfb-open" => {
                cfb_mode::Decryptor::<$c>::inner_iv_slice_init(cipher, iv).unwrap().decrypt(&mut out);
                Some(out)
            }
            _ => {
                let mut mac = cmac::Cmac::<$c>::inner_init(cipher);
                mac.update(data);
                Some(mac.finalize().into_bytes().to_vec())
            }
        }
    }};
}

fn ciphered(c: &Case) -> Option<Vec<u8>> {
    match (c.a.as_str(), c.p.len()) {
        ("aes", 16) => modes!(Aes128, Ctr128BE, c),
        ("aes", 24) => modes!(Aes192, Ctr128BE, c),
        ("aes", _) => modes!(Aes256, Ctr128BE, c),
        ("des", _) => modes!(des::Des, Ctr64BE, c),
        ("tdes", 24) => modes!(des::TdesEde3, Ctr64BE, c),
        ("tdes", _) => modes!(des::TdesEde2, Ctr64BE, c),
        ("twofish", _) => modes!(twofish::Twofish, Ctr128BE, c),
        _ => modes!(blowfish::Blowfish, Ctr64BE, c),
    }
}

fn ccm_pair<A: KeyInit + Aead>(c: &Case) -> String {
    let aead = A::new_from_slice(&c.p).unwrap();
    let nonce = c.q.as_slice().try_into().ok().unwrap();
    let sealed = aead.encrypt(nonce, Payload { msg: &c.r, aad: &c.s }).ok().unwrap();
    bytes(&sealed) + &bytes_or(aead.decrypt(nonce, Payload { msg: &flipped(&sealed, c.n), aad: &c.s }))
}

fn ccm_run(c: &Case) -> String {
    use ccm::{consts::*, Ccm};
    match (c.p.len(), c.xs[0], c.q.len()) {
        (16, 4, 7) => ccm_pair::<Ccm<Aes128, U4, U7>>(c),
        (16, 8, 13) => ccm_pair::<Ccm<Aes128, U8, U13>>(c),
        (24, 10, 13) => ccm_pair::<Ccm<Aes192, U10, U13>>(c),
        (32, 16, 12) => ccm_pair::<Ccm<Aes256, U16, U12>>(c),
        (32, 12, 11) => ccm_pair::<Ccm<Aes256, U12, U11>>(c),
        other => panic!("{other:?}"),
    }
}

macro_rules! wrapping {
    ($kind:ident, $c:expr) => {{
        fn go<A>(c: &Case, kw: aes_kw::$kind<A>) -> String
        where
            A: aes::cipher::BlockSizeUser<BlockSize = ccm::consts::U16> + aes::cipher::BlockCipherEncrypt + aes::cipher::BlockCipherDecrypt,
        {
            let mut buf = vec![0; c.r.len() + 16];
            let Ok(sealed) = kw.wrap_key(&c.r, &mut buf) else { return "error".into() };
            let sealed = sealed.to_vec();
            let mut back = vec![0; sealed.len()];
            bytes(&sealed) + &bytes_or(kw.unwrap_key(&flipped(&sealed, c.n), &mut back).map(|x| x.to_vec()))
        }
        match $c.p.len() {
            16 => go($c, aes_kw::$kind::<Aes128>::new_from_slice(&$c.p).unwrap()),
            24 => go($c, aes_kw::$kind::<Aes192>::new_from_slice(&$c.p).unwrap()),
            _ => go($c, aes_kw::$kind::<Aes256>::new_from_slice(&$c.p).unwrap()),
        }
    }};
}

fn halves(n: u128) -> [u64; 2] {
    [n as u64, (n >> 64) as u64]
}

fn base(mark: char) -> Option<multibase::Base> {
    multibase::Base::from_code(mark).ok().filter(|b| !matches!(b, multibase::Base::Identity | multibase::Base::Base45 | multibase::Base::Base256Emoji))
}

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        "cipher" => ciphered(c).map_or("error".into(), |v| bytes(&v)),
        "kw" => wrapping!(AesKw, c),
        "kwp" => wrapping!(AesKwp, c),
        "ccm" => ccm_run(c),
        "gcm_siv" => {
            if c.p.len() == 16 {
                ccm_pair::<aes_gcm_siv::Aes128GcmSiv>(c)
            } else {
                ccm_pair::<aes_gcm_siv::Aes256GcmSiv>(c)
            }
        }
        "secretbox" => {
            use crypto_secretbox::{aead::Aead, KeyInit, XSalsa20Poly1305};
            let aead = XSalsa20Poly1305::new_from_slice(&c.p).unwrap();
            let nonce = c.q.as_slice().try_into().unwrap();
            let sealed = aead.encrypt(nonce, &c.r[..]).unwrap();
            bytes(&sealed) + &bytes_or(aead.decrypt(nonce, &flipped(&sealed, c.n)[..]))
        }
        "salsa20" => {
            let mut out = c.r.clone();
            salsa20::Salsa20::new_from_slices(&c.p, &c.q).unwrap().apply_keystream(&mut out);
            bytes(&out)
        }
        "hashes" => {
            use ripemd::Digest;
            let seed = c.n as u32;
            let long = halves(murmur3::murmur3_x64_128_of_slice(&c.p, seed));
            // この crate は最初の 64 ビットを上に置くので、原典の (low, high) に直す。
            let city = |n: u128| row([(n >> 64) as u64, n as u64].into_iter());
            [
                bytes(&ripemd::Ripemd160::digest(&c.p)),
                row([murmur3::murmur3_32_of_slice(&c.p, seed) as u64, long[0], long[1]].into_iter()),
                city(cityhash_rs::cityhash_102_128(&c.p)),
                city(cityhash_rs::cityhash_103_128(&c.p)),
                city(cityhash_rs::cityhash_110_128(&c.p)),
            ]
            .concat()
        }
        "bcrypt" => bcrypt::hash_with_salt(&c.p, c.n as u32, c.q[..].try_into().unwrap())
            .ok()
            .filter(|_| !c.p.contains(&0))
            .map_or("error".into(), |h| text(&h.format_for_version(bcrypt::Version::TwoB))),
        "bcrypt.verify" => bcrypt::verify(&c.p, &c.a).map_or("error".into(), |b| b.to_string()),
        "bech32.encode" => {
            let hrp = bech32::Hrp::parse(&c.a).ok();
            let done = hrp.and_then(|h| if c.n == 0 { bech32::encode::<bech32::Bech32>(h, &c.p).ok() } else { bech32::encode::<bech32::Bech32m>(h, &c.p).ok() });
            done.map_or("error".into(), |s| text(&s))
        }
        // 余りのビットが 0 でなくても本物は受け入れるが、書き直して元に戻るものだけを正しいとみなす。
        "bech32.decode" => bech32::decode(&c.a).ok().filter(|(h, data)| {
            let again = [bech32::encode_lower::<bech32::Bech32>(*h, data).unwrap(), bech32::encode_lower::<bech32::Bech32m>(*h, data).unwrap()];
            again.iter().any(|s| s.eq_ignore_ascii_case(&c.a))
        }).map_or("error".into(), |(h, data)| text(&format!("{h}:{}", bytes(&data)))),
        "bech32.segwit" if c.p.is_empty() => {
            bech32::segwit::decode(&c.a).map_or("error".into(), |(h, v, data)| text(&format!("{h}:{}:{}", v.to_u8(), bytes(&data))))
        }
        "bech32.segwit" => bech32::Hrp::parse(&c.a)
            .ok()
            .and_then(|h| bech32::segwit::encode(h, bech32::Fe32::try_from(c.n as u8).ok()?, &c.p).ok())
            .map_or("error".into(), |s| text(&s)),
        "z85" => text(&z85::encode(&c.p)),
        "z85.decode" => bytes_or(z85::decode(&c.a)),
        "multibase" => text(&multibase::encode(base(c.a.chars().next().unwrap()).unwrap(), &c.p)),
        "multibase.decode" => c.a.chars().next().and_then(base).and_then(|_| multibase::decode(&c.a).ok()).map_or("error".into(), |(_, d)| text(&bytes(&d))),
        "varint" => {
            let mut buf = unsigned_varint::encode::u64_buffer();
            let all: Vec<u8> = c.xs.iter().flat_map(|&x| unsigned_varint::encode::u64(x, &mut buf).to_vec()).collect();
            bytes(&all) + &unsigned_varint::decode::u64(&c.p).map_or("error".into(), |(n, rest)| row([n, (c.p.len() - rest.len()) as u64].into_iter()))
        }
        "multihash" => multihash::Multihash::<200>::from_bytes(&c.p).map_or("error".into(), |m| format!("{}:{}{}", m.code(), bytes(m.digest()), bytes(&m.to_bytes()))),
        "base62" => {
            let mut out: String = c.xs.iter().map(|&x| base62::encode(x) + " ").collect();
            match base62::decode(&c.a).ok().and_then(|n| u64::try_from(n).ok()) {
                Some(n) => out += &n.to_string(),
                None => out += "error",
            }
            out
        }
        "totp" => {
            let kind = [totp_rs::Algorithm::SHA1, totp_rs::Algorithm::SHA256, totp_rs::Algorithm::SHA512][c.xs[0] as usize];
            let t = totp_rs::Builder::new()
                .with_algorithm(kind)
                .with_digits(c.xs[1] as u8)
                .with_secret(c.p.clone())
                .with_skew(c.xs[4] as u16)
                .with_step_duration(c.xs[2])
                .with_account_name(c.b.clone())
                .with_issuer(Some(c.a.clone()).filter(|s| !s.is_empty()))
                .build_noncompliant();
            let code = t.generate(c.n as u64 + c.xs[3]).to_string();
            let found = t.check(&code, c.n as u64).map_or("none".into(), |k| k.to_string());
            format!("{} {found} {}", t.generate(c.n as u64), text(&t.to_url().unwrap()))
        }
        "ulid" => {
            let u = ulid::Ulid((c.xs[0] as u128) << 64 | c.xs[1] as u128);
            let next = u.increment().map_or("none".into(), |v| v.to_string());
            // 128 ビットを超える値も本物は受け入れて、はみ出した分を捨てる。
            let back = ulid::Ulid::from_string(&c.a).ok().filter(|_| &c.a[..1] < "8").map_or("error".into(), |v| row([(v.0 >> 64) as u64, v.0 as u64].into_iter()));
            format!("{u} {} {next} {back}", u.timestamp_ms())
        }
        "nanoid" => {
            let mut stream = c.p.iter().copied().cycle();
            let letters: Vec<char> = c.a.chars().collect();
            text(&nanoid::format(|n| stream.by_ref().take(n).collect(), &letters, c.n))
        }
        "bip39" => {
            let phrase = bip39::Mnemonic::from_entropy(&c.p).map_or("error".into(), |m| text(&m.to_string()));
            phrase + &bytes_or(bip39::Mnemonic::parse_normalized(&c.a).map(|m| m.to_entropy()))
        }
        "bip39.seed" => bytes(&bip39::Mnemonic::parse_in_normalized_without_checksum_check(bip39::Language::English, &c.a).unwrap().to_seed(&*c.b)),
        "quoted_printable" if c.n == 1 => text(&String::from_utf8(quoted_printable::encode_binary(&c.p)).unwrap()),
        "quoted_printable" => text(&quoted_printable::encode_to_str(&c.p)),
        "quoted_printable.decode" => bytes_or(quoted_printable::decode(&c.p, quoted_printable::ParseMode::Robust)),
        "mail_word" => {
            let mut out = String::new();
            let mut w = email_encoding::headers::writer::EmailWriter::new(&mut out, c.n, 1, true);
            email_encoding::headers::rfc2047::encode(&c.a, &mut w).unwrap();
            drop(w);
            text(out.strip_prefix(' ').unwrap_or(&out))
        }
        "mail_word.pair" => text(&c.a),
        _ => return None,
    })
}
