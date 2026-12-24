//! WASI 0.2 の層を std 越しに試す。同じ処理をネイティブでも実行し、出力を照合する。
use std::fs::{self, File, OpenOptions};
use std::io::{self, BufRead, Read, Seek, SeekFrom, Write};
use std::time::{Duration, Instant, SystemTime};

fn kind<T: std::fmt::Debug>(r: io::Result<T>) -> String {
    match r { Ok(v) => format!("ok {v:?}"), Err(e) => format!("{:?}", e.kind()) }
}

fn main() -> io::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    println!("args {args:?}");
    println!("env {:?} {:?}", std::env::var("GREETING"), std::env::var("MISSING"));
    let mut lines = 0;
    let mut bytes = 0;
    for line in io::stdin().lock().lines() { lines += 1; bytes += line?.len(); }
    println!("stdin {lines} lines {bytes} bytes");

    fs::create_dir("d")?;
    println!("mkdir again {}", kind(fs::create_dir("d")));
    fs::write("d/a.txt", "hello 世界")?;
    println!("read {}", fs::read_to_string("d/a.txt")?);
    let mut f = OpenOptions::new().append(true).open("d/a.txt")?;
    f.write_all(b" appended")?;
    f.write_all(b" twice")?;
    drop(f);
    println!("append {}", fs::read_to_string("d/a.txt")?);
    let mut f = OpenOptions::new().read(true).write(true).open("d/a.txt")?;
    f.seek(SeekFrom::Start(6))?;
    f.write_all(b"WORLD!")?;
    f.seek(SeekFrom::End(-5))?;
    let mut tail = String::new();
    f.read_to_string(&mut tail)?;
    println!("tail {tail} at {}", f.stream_position()?);
    f.set_len(8)?;
    println!("len {}", f.metadata()?.len());
    let when = SystemTime::UNIX_EPOCH + Duration::new(1_000_000_000, 123_000_000);
    f.set_modified(when)?;
    println!("mtime {:?}", f.metadata()?.modified()?.duration_since(SystemTime::UNIX_EPOCH).unwrap());
    f.sync_all()?;
    drop(f);

    fs::hard_link("d/a.txt", "d/link")?;
    fs::rename("d/a.txt", "d/b.txt")?;
    println!("copy {}", kind(fs::copy("d/b.txt", "d/c.txt")));
    let mut names: Vec<_> = fs::read_dir("d")?.map(|e| { let e = e.unwrap(); (e.file_name().into_string().unwrap(), e.file_type().unwrap().is_file()) }).collect();
    names.sort();
    println!("entries {names:?}");
    println!("missing {} {}", kind(File::open("d/none")), kind(fs::metadata("none/x")));
    println!("rmdir full {}", kind(fs::remove_dir("d")));
    println!("open dir for write {}", fs::write("d", "x").is_err());
    println!("create_new {}", kind(OpenOptions::new().write(true).create_new(true).open("d/b.txt").map(|_| ())));
    let big: Vec<u8> = (0..3_000_000u32).map(|i| (i * 31 >> 3) as u8).collect();
    fs::write("d/big", &big)?;
    println!("big {}", fs::read("d/big")? == big);
    fs::remove_dir_all("d")?;
    println!("gone {}", kind(fs::metadata("d").map(|_| ())));

    let start = Instant::now();
    std::thread::sleep(Duration::from_millis(20));
    let slept = start.elapsed();
    println!("sleep {}", slept >= Duration::from_millis(20) && slept < Duration::from_millis(500));
    println!("clock {}", SystemTime::now() > when);
    let hasher = std::collections::hash_map::RandomState::new();
    println!("random {}", std::hash::BuildHasher::hash_one(&hasher, 1) != std::hash::BuildHasher::hash_one(&std::collections::hash_map::RandomState::new(), 2));
    let caught = std::net::TcpStream::connect("127.0.0.1:1").is_err();
    println!("tcp refused {caught}");
    io::stdout().flush()?;
    eprintln!("to stderr");
    std::process::exit(args.len() as i32);
}
