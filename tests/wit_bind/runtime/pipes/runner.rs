//@ wasmtime-flags = '-Wcomponent-model-async'

include!(env!("BINDINGS"));

use my::pipes::i::{self, Counter, Item, Note};
use my::pipes::things::{alive, Thing};
use wit_bindgen::StreamResult;

struct Component;

export!(Component);

fn things(names: &[&str]) -> Vec<Thing> {
    names.iter().map(|n| Thing::new(n)).collect()
}

fn names(xs: Vec<Thing>) -> Vec<String> {
    xs.iter().map(|x| x.name()).collect()
}

impl Guest for Component {
    async fn run() {
        let (mut tx, rx) = wit_stream::new();
        let back = i::pass(rx).await;
        let write = async move { assert!(tx.write_all(things(&["a", "b", "c"])).await.is_empty()) };
        let (got, ()) = futures::join!(back.collect(), write);
        assert_eq!(names(got), ["a", "b", "c"]);
        assert_eq!(alive(), 0);

        let (mut tx, rx) = wit_stream::new();
        let write = async move {
            let left = tx.write_all(things(&["a", "b", "c", "d"])).await;
            assert_eq!(names(left), ["c", "d"]);
        };
        let (taken, ()) = futures::join!(i::take(rx, 2), write);
        assert_eq!(taken, ["a", "b"]);
        assert_eq!(alive(), 0);

        let (tx, rx) = wit_future::new(|| unreachable!());
        let (name, sent) = futures::join!(i::later(rx), tx.write(Thing::new("late")));
        assert_eq!(name, "late");
        sent.unwrap();
        let (tx, rx) = wit_future::new(|| unreachable!());
        i::drop_later(rx).await;
        assert_eq!(tx.write(Thing::new("back")).await.unwrap_err().value.name(), "back");
        assert_eq!(alive(), 0);

        assert_eq!(i::soon("soon".into()).await.await.name(), "soon");

        let (mut tx, rx) = wit_stream::new();
        let (mut bytes, bytes_end) = wit_stream::new();
        let write = async move {
            let all = vec![Item::Empty, Item::One(Thing::new("x")), Item::Many(things(&["y", "z"])), Item::Bytes(bytes_end)];
            assert!(tx.write_all(all).await.is_empty());
            drop(tx);
            assert!(bytes.write_all(vec![7; 100000]).await.is_empty());
        };
        let (out, ()) = futures::join!(i::items(rx), write);
        assert_eq!(out, ["empty", "x", "y", "z", "100000 bytes"]);
        assert_eq!(alive(), 0);

        let notes = [
            Note { id: 1, text: "one".into(), tags: vec!["a".into(), "bc".into()] },
            Note { id: 2, text: "".into(), tags: vec![] },
        ];
        let got = i::notes(notes.to_vec()).await.collect().await;
        assert_eq!(format!("{got:?}"), format!("{notes:?}"));

        let (mut tx, rx) = wit_stream::new();
        let sum = i::nested(rx).await;
        let mut writers = Vec::new();
        for part in [vec![1u8, 2], vec![], vec![3]] {
            let (inner, inner_end) = wit_stream::new();
            assert_eq!(tx.write(vec![inner_end]).await.0, StreamResult::Complete(1));
            writers.push((inner, part));
        }
        drop(tx);
        for (mut inner, part) in writers {
            inner.write_all(part).await;
        }
        assert_eq!(sum.await, [1, 2, 3]);

        let lent = Thing::new("lent");
        let (wait, wait_end) = wit_future::new(|| unreachable!());
        let (name, sent) = futures::join!(i::lend(&lent, wait_end), wait.write(()));
        sent.unwrap();
        assert_eq!(name, "lent");
        let (wait, wait_end) = wit_future::new(|| unreachable!());
        let (back, sent) = futures::join!(i::give(lent, wait_end), wait.write(()));
        sent.unwrap();
        assert_eq!(back.name(), "lent");
        drop(back);

        let c = Counter::new(1);
        assert_eq!(c.add(2).await, 3);
        assert_eq!(Counter::sum(&c, Counter::new(10)).await, 13);
        assert_eq!(alive(), 0);
    }
}
