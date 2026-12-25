//! bench/crypto.blood と対になる。
use crate::*;
use aes::cipher::{block_padding::Pkcs7, BlockModeDecrypt, BlockModeEncrypt, KeyInit, KeyIvInit, StreamCipher};
use cmac::Mac;

const KEY: [u8; 32] = *b"0123456789abcdefFEDCBA9876543210";
const IV: [u8; 16] = *b"initial-vector-1";



pub fn all() -> Vec<Bench> {
    let block = || Input::bytes(noise(1 << 16));
    vec![
        bench("aes.ctr", "aes", "AES-128-CTR of 64 KiB", block(), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let mut data = i.b.clone();
                ctr::Ctr128BE::<aes::Aes128>::new_from_slices(&KEY[..16], &IV).unwrap().apply_keystream(&mut data);
                data
            }))
        }),
        bench("cipher.cbc_encrypt", "cbc", "AES-256-CBC of 64 KiB", block(), |i, t, out| {
            out.bytes(&t.time(i, |i| cbc::Encryptor::<aes::Aes256>::new_from_slices(&KEY, &IV).unwrap().encrypt_padded_vec::<Pkcs7>(&i.b)))
        }),
        bench("cipher.cbc_decrypt", "cbc", "AES-256-CBC of 64 KiB", Input::bytes(cbc::Encryptor::<aes::Aes256>::new_from_slices(&KEY, &IV).unwrap().encrypt_padded_vec::<Pkcs7>(&noise(1 << 16))), |i, t, out| {
            out.bytes(&t.time(i, |i| cbc::Decryptor::<aes::Aes256>::new_from_slices(&KEY, &IV).unwrap().decrypt_padded_vec::<Pkcs7>(&i.b).unwrap()))
        }),
        bench("cipher.cmac", "cmac", "AES-128-CMAC of 64 KiB", block(), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let mut mac = <cmac::Cmac<aes::Aes128> as KeyInit>::new_from_slice(&KEY[..16]).unwrap();
                mac.update(&i.b);
                mac.finalize().into_bytes()
            }))
        }),
        bench("cipher.ccm", "ccm", "AES-128-CCM of 64 KiB", block(), |i, t, out| {
            use ccm::{aead::Aead, consts::*};
            out.bytes(&t.time(i, |i| ccm::Ccm::<aes::Aes128, U16, U12>::new_from_slice(&KEY[..16]).unwrap().encrypt(IV[..12].try_into().unwrap(), &i.b[..]).unwrap()))
        }),
        bench("cipher.key_wrap", "aes-kw", "Wrap 200 keys of 32 bytes", Input::bytes(noise(6400)), |i, t, out| {
            t.time(i, |i| {
                let kw = aes_kw::AesKw::<aes::Aes128>::new_from_slice(&KEY[..16]).unwrap();
                i.b.chunks(32).map(|k| { let mut w = [0; 40]; kw.wrap_key(k, &mut w).unwrap(); w }).collect::<Vec<_>>()
            }).iter().for_each(|w| out.bytes(w))
        }),
        bench("gcm_siv.seal", "aes-gcm-siv", "AES-256-GCM-SIV of 64 KiB", block(), |i, t, out| {
            use ccm::aead::Aead;
            out.bytes(&t.time(i, |i| aes_gcm_siv::Aes256GcmSiv::new_from_slice(&KEY).unwrap().encrypt(IV[..12].try_into().unwrap(), &i.b[..]).unwrap()))
        }),
        bench("des.triple_cbc", "des", "3DES-CBC of 16 KiB", Input::bytes(noise(1 << 14)), |i, t, out| {
            out.bytes(&t.time(i, |i| cbc::Encryptor::<des::TdesEde3>::new_from_slices(&KEY[..24], &IV[..8]).unwrap().encrypt_padded_vec::<Pkcs7>(&i.b)))
        }),
        bench("twofish.cbc", "twofish", "Twofish-256-CBC of 64 KiB", block(), |i, t, out| {
            out.bytes(&t.time(i, |i| cbc::Encryptor::<twofish::Twofish>::new_from_slices(&KEY, &IV).unwrap().encrypt_padded_vec::<Pkcs7>(&i.b)))
        }),
        bench("blowfish.cbc", "blowfish", "Blowfish-CBC of 64 KiB", block(), |i, t, out| {
            use aes::cipher::{InnerIvInit};
            out.bytes(&t.time(i, |i| {
                let key = <blowfish::Blowfish as KeyInit>::new_from_slice(&KEY[..16]).unwrap();
                cbc::Encryptor::<blowfish::Blowfish>::inner_iv_slice_init(key, &IV[..8]).unwrap().encrypt_padded_vec::<Pkcs7>(&i.b)
            }))
        }),
        bench("blowfish.bcrypt", "bcrypt", "bcrypt with cost 5", Input::text("correct horse battery staple"), |i, t, out| {
            out.text(&t.time(i, |i| bcrypt::hash_with_salt(i.s.as_bytes(), 5, IV).unwrap().format_for_version(bcrypt::Version::TwoB)))
        }),
        bench("salsa20.stream", "salsa20", "64 KiB", block(), |i, t, out| {
            out.bytes(&t.time(i, |i| {
                let mut data = i.b.clone();
                salsa20::Salsa20::new_from_slices(&KEY, &IV[..8]).unwrap().apply_keystream(&mut data);
                data
            }))
        }),
        bench("salsa20.secretbox", "crypto_secretbox", "XSalsa20-Poly1305 of 64 KiB", block(), |i, t, out| {
            use crypto_secretbox::{aead::Aead, KeyInit};
            out.bytes(&t.time(i, |i| crypto_secretbox::XSalsa20Poly1305::new_from_slice(&KEY).unwrap().encrypt(KEY[..24].try_into().unwrap(), &i.b[..]).unwrap()))
        }),
        bench("ripemd.hash", "ripemd", "RIPEMD-160 of 64 KiB", block(), |i, t, out| {
            use ripemd::Digest;
            out.bytes(&t.time(i, |i| ripemd::Ripemd160::digest(&i.b)))
        }),
        bench("murmur3.32", "murmur3", "64 KiB", block(), |i, t, out| out.num(t.time(i, |i| murmur3::murmur3_32_of_slice(&i.b, 7)).into())),
        bench("murmur3.128", "murmur3", "64 KiB", block(), |i, t, out| {
            let x = t.time(i, |i| murmur3::murmur3_x64_128_of_slice(&i.b, 7));
            out.nums([x as u64, (x >> 64) as u64])
        }),
        bench("cityhash.128", "cityhash-rs", "64 KiB, version 1.1.0", block(), |i, t, out| {
            let x = t.time(i, |i| cityhash_rs::cityhash_110_128(&i.b));
            out.nums([(x >> 64) as u64, x as u64])
        }),
        bench("bech32.encode", "bech32", "200 keys of 32 bytes", Input::bytes(noise(6400)), |i, t, out| {
            out.texts(t.time(i, |i| i.b.chunks(32).map(|k| bech32::encode::<bech32::Bech32m>(bech32::Hrp::parse("key").unwrap(), k).unwrap()).collect::<Vec<_>>()))
        }),
        bench("bech32.decode", "bech32", "200 keys of 32 bytes", Input::texts(noise(6400).chunks(32).map(|k| bech32::encode::<bech32::Bech32m>(bech32::Hrp::parse("key").unwrap(), k).unwrap()).collect()), |i, t, out| {
            t.time(i, |i| i.ss.iter().map(|s| bech32::decode(s).unwrap().1).collect::<Vec<_>>()).iter().for_each(|k| out.bytes(k))
        }),
        bench("z85.encode", "z85", "64 KiB", block(), |i, t, out| out.text(&t.time(i, |i| z85::encode(&i.b)))),
        bench("z85.decode", "z85", "80 KiB of text", Input::text(z85::encode(noise(1 << 16))), |i, t, out| out.bytes(&t.time(i, |i| z85::decode(&i.s).unwrap()))),
        bench("multibase.base32", "multibase", "Encode 64 KiB", block(), |i, t, out| out.text(&t.time(i, |i| multibase::encode(multibase::Base::Base32Lower, &i.b)))),
        bench("multibase.base32_decode", "multibase", "Decode 102 KiB of text", Input::text(multibase::encode(multibase::Base::Base32Lower, noise(1 << 16))), |i, t, out| {
            out.bytes(&t.time(i, |i| multibase::decode(&i.s).unwrap().1))
        }),
        bench("multibase.varint", "unsigned-varint", "Write and read 10,000 numbers", Input::nums(numbers(10000, 1 << 31)), |i, t, out| {
            out.num(t.time(i, |i| {
                let (mut all, mut buf) = (Vec::new(), unsigned_varint::encode::u64_buffer());
                i.xs.iter().for_each(|&x| all.extend_from_slice(unsigned_varint::encode::u64(x, &mut buf)));
                let (mut rest, mut s) = (&all[..], 0);
                while !rest.is_empty() {
                    let (x, tail) = unsigned_varint::decode::u64(rest).unwrap();
                    (s, rest) = (mix(s, x), tail);
                }
                s
            }))
        }),
        bench("multibase.base62", "base62", "1,000 numbers", Input::nums(numbers(1000, 1 << 31)), |i, t, out| {
            out.texts(t.time(i, |i| i.xs.iter().map(|&x| base62::encode(x)).collect::<Vec<_>>()))
        }),
        bench("otp.totp", "totp-rs", "500 codes with SHA-1", Input::nums(numbers(500, 1 << 31)), |i, t, out| {
            out.texts(t.time(i, |i| {
                let totp = totp_rs::Builder::new().with_secret(KEY[..20].to_vec()).build_noncompliant();
                i.xs.iter().map(|&x| totp.generate(x).to_string()).collect::<Vec<_>>()
            }))
        }),
        bench("ulid.format", "ulid", "1,000 identifiers", Input::nums(numbers(2000, 1 << 31)), |i, t, out| {
            out.texts(t.time(i, |i| i.xs.chunks(2).map(|x| ulid::Ulid((x[0] as u128) << 64 | x[1] as u128).to_string()).collect::<Vec<_>>()))
        }),
        bench("ulid.parse", "ulid", "1,000 identifiers", Input::texts(numbers(2000, 1 << 31).chunks(2).map(|x| ulid::Ulid((x[0] as u128) << 80 | x[1] as u128).to_string()).collect()), |i, t, out| {
            out.num(t.time(i, |i| i.ss.iter().fold(0, |s, x| { let u = ulid::Ulid::from_string(x).unwrap(); mix(mix(s, (u.0 >> 64) as u64), u.0 as u64) })))
        }),
        bench("nanoid.generate", "nanoid", "1,000 identifiers of 21 letters", Input::bytes(noise(1 << 16)), |i, t, out| {
            out.texts(t.time(i, |i| {
                (0..1000).map(|k| nanoid::format(|n| i.b[60 * k..60 * k + n].to_vec(), &nanoid::alphabet::SAFE, 21)).collect::<Vec<_>>()
            }))
        }),
        bench("bip39.encode", "bip39", "200 phrases of 24 words", Input::bytes(noise(6400)), |i, t, out| {
            out.texts(t.time(i, |i| i.b.chunks(32).map(|k| bip39::Mnemonic::from_entropy(k).unwrap().to_string()).collect::<Vec<_>>()))
        }),
        bench("bip39.seed", "bip39", "One seed, 2,048 rounds of HMAC-SHA-512", Input::text(bip39::Mnemonic::from_entropy(&KEY).unwrap().to_string()), |i, t, out| {
            out.bytes(&t.time(i, |i| bip39::Mnemonic::parse_in_normalized_without_checksum_check(bip39::Language::English, &i.s).unwrap().to_seed_normalized("pass")))
        }),
        bench("quoted_printable.encode", "quoted_printable", "64 KiB of UTF-8 text", Input::text(mixed(1 << 16)), |i, t, out| out.text(&t.time(i, |i| quoted_printable::encode_to_str(&i.s)))),
        bench("quoted_printable.decode", "quoted_printable", "64 KiB of UTF-8 text, encoded", Input::bytes(quoted_printable::encode(mixed(1 << 16))), |i, t, out| {
            out.bytes(&t.time(i, |i| quoted_printable::decode(&i.b, quoted_printable::ParseMode::Robust).unwrap()))
        }),
        bench("mail_word.encode", "email-encoding", "500 subjects in many scripts", Input::texts(mixed(1 << 15).split(". ").filter(|s| !s.is_ascii()).take(500).map(|s| s.replace('\n', "")).collect()), |i, t, out| {
            out.texts(t.time(i, |i| i.ss.iter().map(|s| {
                let mut word = String::new();
                let mut w = email_encoding::headers::writer::EmailWriter::new(&mut word, 1, 1, true);
                email_encoding::headers::rfc2047::encode(s, &mut w).unwrap();
                drop(w);
                word
            }).collect::<Vec<_>>()).iter().map(|s| s.trim_start()))
        }),
    ]
}
