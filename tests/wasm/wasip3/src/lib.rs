// 公式テストが見ていない、量の多い読み書きと同時実行を調べる。tests/wasm/wasi.py が使う。
wit_bindgen::generate!({
    inline: r"
        package t:t;
        world w { include wasi:cli/command@0.3.2; }
    ",
    path: "../../../../webassembly/wasi-testsuite/tests/rust/wasm32-wasip3/wit",
    features: ["clocks-timezone"],
    generate_all
});
use exports::wasi::cli::run::Guest;
use wasi::cli::{environment, stderr, stdin, stdout};
use wasi::clocks::monotonic_clock;
use wasi::filesystem::{preopens, types::*};
use wit_bindgen::StreamResult;

struct C;
export!(C);

// ゲストのメモリを通して写す。
async fn copy() {
    let (mut input, end) = stdin::read_via_stream();
    let (mut tx, rx) = wit_stream::new();
    let done = stdout::write_via_stream(rx);
    futures::join!(async {
        let mut buf = Vec::with_capacity(65536);
        loop {
            let (r, got) = input.read(buf).await;
            buf = tx.write_all(got).await;
            buf.clear();
            if !matches!(r, StreamResult::Complete(_)) { break }
        }
        drop(tx);
        drop(input);
        end.await.unwrap();
    }, async { done.await.unwrap(); });
}

impl Guest for C {
    async fn run() -> Result<(), ()> {
        let args = environment::get_arguments();
        match args[1].as_str() {
            "copy" => copy().await,
            // 標準入力のストリームを、そのまま標準出力に渡す。
            "pass" => {
                let (input, end) = stdin::read_via_stream();
                let r = stdout::write_via_stream(input).await;
                let e = end.await;
                let (mut tx, rx) = wit_stream::new();
                futures::join!(async { let _ = stderr::write_via_stream(rx).await; }, async { tx.write_all(format!("{r:?} {e:?}\n").into_bytes()).await; drop(tx); });
                r.map_err(|_| ())?;
            }
            // 流し続けながら、タイマーが動くか。
            "tick" => {
                let (input, _end) = stdin::read_via_stream();
                let done = stdout::write_via_stream(input);
                let timer = async { monotonic_clock::wait_for(300_000_000).await; };
                futures::pin_mut!(timer);
                futures::future::select(timer, Box::pin(async { let _ = done.await; })).await;
                wasi::cli::exit::exit_with_code(7);
            }
            // ファイルを写し、読み直して比べる。
            "file" => {
                let (dir, _) = preopens::get_directories().remove(0);
                let f = dir.open_at(PathFlags::empty(), args[2].clone(), OpenFlags::empty(), DescriptorFlags::READ).await.unwrap();
                let g = dir.open_at(PathFlags::empty(), args[3].clone(), OpenFlags::CREATE | OpenFlags::TRUNCATE, DescriptorFlags::WRITE).await.unwrap();
                let (s, e) = f.read_via_stream(0);
                g.write_via_stream(s, 0).await.unwrap();
                e.await.unwrap();
                assert_eq!(f.stat().await.unwrap().size, g.stat().await.unwrap().size);
            }
            // 多数の待ちを同時に抱える。
            "many" => {
                let n: u64 = args[2].parse().unwrap();
                let t = monotonic_clock::now();
                futures::future::join_all((0..n).map(|i| monotonic_clock::wait_for(1_000_000 * (i % 100)))).await;
                let ms = (monotonic_clock::now() - t) / 1_000_000;
                assert!(ms >= 99, "{ms}");
            }
            _ => return Err(()),
        }
        Ok(())
    }
}
