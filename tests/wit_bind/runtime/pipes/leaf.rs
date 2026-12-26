include!(env!("BINDINGS"));

use std::sync::atomic::{AtomicU32, Ordering::Relaxed};

static ALIVE: AtomicU32 = AtomicU32::new(0);

struct Component;
struct Thing(String);

export!(Component);

impl exports::my::pipes::things::Guest for Component {
    type Thing = Thing;
    fn alive() -> u32 {
        ALIVE.load(Relaxed)
    }
}

impl exports::my::pipes::things::GuestThing for Thing {
    fn new(name: String) -> Self {
        ALIVE.fetch_add(1, Relaxed);
        Thing(name)
    }
    fn name(&self) -> String {
        self.0.clone()
    }
}

impl Drop for Thing {
    fn drop(&mut self) {
        ALIVE.fetch_sub(1, Relaxed);
    }
}
