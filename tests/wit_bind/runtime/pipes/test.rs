include!(env!("BINDINGS"));

use exports::my::pipes::i::{Counter, CounterBorrow, Item, Note};
use my::pipes::things::Thing;
use std::cell::Cell;
use wit_bindgen::{FutureReader, StreamReader, StreamResult};

struct Component;
struct MyCounter(Cell<u32>);

export!(Component);

impl exports::my::pipes::i::GuestCounter for MyCounter {
    fn new(start: u32) -> Self {
        MyCounter(Cell::new(start))
    }
    async fn add(&self, n: u32) -> u32 {
        wit_bindgen::yield_async().await;
        self.0.set(self.0.get() + n);
        self.0.get()
    }
    async fn sum(a: CounterBorrow<'_>, b: Counter) -> u32 {
        wit_bindgen::yield_async().await;
        a.get::<MyCounter>().0.get() + b.get::<MyCounter>().0.get()
    }
}

impl exports::my::pipes::i::Guest for Component {
    type Counter = MyCounter;

    async fn pass(mut s: StreamReader<Thing>) -> StreamReader<Thing> {
        let (mut tx, rx) = wit_stream::new();
        wit_bindgen::spawn_local(async move {
            loop {
                let (result, part) = s.read(Vec::with_capacity(2)).await;
                if result == StreamResult::Dropped || !tx.write_all(part).await.is_empty() {
                    break;
                }
            }
        });
        rx
    }

    async fn take(mut s: StreamReader<Thing>, n: u32) -> Vec<String> {
        let mut names = Vec::new();
        while names.len() < n as usize {
            let (result, part) = s.read(Vec::with_capacity(n as usize - names.len())).await;
            names.extend(part.iter().map(|x| x.name()));
            if result == StreamResult::Dropped {
                break;
            }
        }
        names
    }

    async fn later(f: FutureReader<Thing>) -> String {
        f.await.name()
    }

    async fn drop_later(f: FutureReader<Thing>) {
        drop(f);
    }

    async fn soon(name: String) -> FutureReader<Thing> {
        let (tx, rx) = wit_future::new(|| unreachable!());
        wit_bindgen::spawn_local(async move {
            let _ = tx.write(Thing::new(&name)).await;
        });
        rx
    }

    async fn items(s: StreamReader<Item>) -> Vec<String> {
        let mut out = Vec::new();
        for item in s.collect().await {
            match item {
                Item::Empty => out.push("empty".to_string()),
                Item::One(x) => out.push(x.name()),
                Item::Many(xs) => out.extend(xs.iter().map(|x| x.name())),
                Item::Bytes(b) => out.push(format!("{} bytes", b.collect().await.len())),
            }
        }
        out
    }

    async fn notes(notes: Vec<Note>) -> StreamReader<Note> {
        let (mut tx, rx) = wit_stream::new();
        wit_bindgen::spawn_local(async move {
            tx.write_all(notes).await;
        });
        rx
    }

    async fn nested(s: StreamReader<StreamReader<u8>>) -> FutureReader<Vec<u8>> {
        let (tx, rx) = wit_future::new(|| unreachable!());
        wit_bindgen::spawn_local(async move {
            let mut out = Vec::new();
            for x in s.collect().await {
                out.extend(x.collect().await);
            }
            tx.write(out).await.unwrap();
        });
        rx
    }

    async fn give(x: Thing, wait: FutureReader<()>) -> Thing {
        wait.await;
        x
    }

    async fn lend(x: &Thing, wait: FutureReader<()>) -> String {
        wait.await;
        x.name()
    }

    fn hold(on: bool) {
        if on {
            wit_bindgen::backpressure_inc();
        } else {
            wit_bindgen::backpressure_dec();
        }
    }
}
