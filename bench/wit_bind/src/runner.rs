wit_bindgen::generate!({ path: "calls.wit", world: "bench:calls/runner", generate_all });

use bench::calls::work::{self, Counter, Person, Point};
use wasi::clocks::monotonic_clock::now;

struct Component;

export!(Component);

/// How long one round takes, in picoseconds: the best of five.
fn time(rounds: u64, mut work: impl FnMut(u64)) -> u64 {
    let once = |work: &mut dyn FnMut(u64)| {
        let start = now();
        for i in 0..rounds {
            work(i);
        }
        (now() - start) * 1000 / rounds
    };
    (0..5).map(|_| once(&mut work)).min().unwrap()
}

impl Guest for Component {
    async fn run() -> Vec<(String, u64)> {
        let mut out: Vec<(String, u64)> = Vec::new();
        let mut sum = 0u32;
        out.push(("numbers".into(), time(100000, |i| sum = work::add(sum, i as u32))));
        let mut length = 0;
        out.push(("text".into(), time(20000, |_| length += work::greet("Taroあ").len() as u64)));
        let long = "abcdefghij".repeat(1000);
        out.push(("long text in".into(), time(5000, |_| sum += work::count(&long))));
        let xs: Vec<f64> = (0..1000).map(|i| i as f64).collect();
        let mut total = 0.0;
        out.push(("1,000 floats in".into(), time(5000, |_| total += work::sum(&xs))));
        out.push(("1,000 integers out".into(), time(5000, |_| length += work::range(1000).len() as u64)));
        let points: Vec<Point> = (0..1000).map(|i| Point { x: i as f64, y: 1.0 }).collect();
        out.push(("1,000 records in".into(), time(2000, |_| total += work::center(&points).x)));
        let people: Vec<Person> =
            (0..100).map(|i| Person { name: format!("person {i}"), age: i, tags: vec!["a".into(), format!("tag {i}")] }).collect();
        out.push(("100 records with text in".into(), time(500, |_| length += work::oldest(&people).unwrap().name.len() as u64)));
        out.push(("a failure".into(), time(20000, |_| length += work::parse("x").unwrap_err().len() as u64)));
        let counter = Counter::new(1);
        out.push(("a method".into(), time(50000, |_| sum = counter.add(1))));
        drop(counter);
        out.push(("an object made and dropped".into(), time(20000, |_| drop(Counter::new(1)))));

        let mut best = u64::MAX;
        for _ in 0..5 {
            let start = now();
            for _ in 0..10000 {
                sum = work::later(sum).await;
            }
            best = best.min((now() - start) * 1000 / 10000);
        }
        out.push(("an async call".into(), best));
        best = u64::MAX;
        for _ in 0..5 {
            let start = now();
            for _ in 0..20 {
                let (mut tx, rx) = wit_stream::new();
                let write = async move {
                    let mut chunk = vec![1u8; 65536];
                    for _ in 0..16 {
                        let (_, left) = tx.write(chunk).await;
                        chunk = left.into_vec();
                        chunk.resize(65536, 1);
                    }
                };
                let (n, ()) = futures::join!(work::total(rx), write);
                length += n;
            }
            best = best.min((now() - start) * 1000 / 20);
        }
        out.push(("1 MB in a stream".into(), best));
        assert!(sum != 0 && length != 0 && total != 0.0);
        out
    }
}
