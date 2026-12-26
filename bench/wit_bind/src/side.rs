use std::cell::Cell;
use wit_bindgen::StreamReader;

wit_bindgen::generate!({ path: "calls.wit", world: "bench:calls/side" });

use exports::bench::calls::work::{Guest, GuestCounter, Person, Point};

struct Component;
struct Counter(Cell<u32>);

export!(Component);

impl GuestCounter for Counter {
    fn new(n: u32) -> Self {
        Counter(Cell::new(n))
    }
    fn add(&self, by: u32) -> u32 {
        self.0.set(self.0.get().wrapping_add(by));
        self.0.get()
    }
}

impl Guest for Component {
    type Counter = Counter;

    fn add(a: u32, b: u32) -> u32 {
        a.wrapping_add(b)
    }
    fn greet(name: String) -> String {
        format!("Hello, {name}!")
    }
    fn count(text: String) -> u32 {
        text.len() as u32
    }
    fn sum(xs: Vec<f64>) -> f64 {
        xs.iter().sum()
    }
    fn range(n: u32) -> Vec<u32> {
        (0..n).collect()
    }
    fn center(points: Vec<Point>) -> Point {
        let n = points.len() as f64;
        let (x, y) = points.iter().fold((0.0, 0.0), |(x, y), p| (x + p.x, y + p.y));
        Point { x: x / n, y: y / n }
    }
    fn oldest(people: Vec<Person>) -> Option<Person> {
        people.into_iter().reduce(|a, b| if b.age > a.age { b } else { a })
    }
    fn parse(text: String) -> Result<u32, String> {
        text.parse().map_err(|_| format!("not a number: {text}"))
    }
    async fn later(x: u32) -> u32 {
        x
    }
    async fn total(mut bytes: StreamReader<u8>) -> u64 {
        let mut n = 0u64;
        let mut buffer = Vec::with_capacity(65536);
        loop {
            let (result, part) = bytes.read(buffer).await;
            n += part.iter().map(|b| *b as u64).sum::<u64>();
            if result == wit_bindgen::StreamResult::Dropped {
                return n;
            }
            buffer = part;
            buffer.clear();
        }
    }
}
