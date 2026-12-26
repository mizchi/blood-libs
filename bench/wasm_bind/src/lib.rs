use std::collections::BTreeMap;
use wasm_bindgen::prelude::*;

#[wasm_bindgen]
pub fn add(a: u32, b: u32) -> u32 { a.wrapping_add(b) }

#[wasm_bindgen]
pub fn greet(name: &str) -> String { format!("Hello, {name}!") }

#[wasm_bindgen]
pub fn count(text: &str) -> usize { text.bytes().filter(|&b| b == b'a').count() }

#[wasm_bindgen]
pub fn sum(xs: &[f64]) -> f64 { xs.iter().sum() }

#[wasm_bindgen]
pub fn squares(n: u32) -> Vec<u32> { (0..n).map(|i| i * i).collect() }

#[wasm_bindgen]
pub fn root(x: f64) -> Result<f64, JsError> { if x < 0.0 { Err(JsError::new("negative")) } else { Ok(x.sqrt()) } }

#[wasm_bindgen]
pub fn each(n: u32, f: &js_sys_like::Function) -> u32 {
    (0..n).map(|i| f.call1(&JsValue::NULL, &i.into()).unwrap().as_f64().unwrap() as u32).fold(0, |a, b| a.wrapping_add(b))
}

mod js_sys_like {
    use wasm_bindgen::prelude::*;
    #[wasm_bindgen]
    extern "C" {
        pub type Function;
        #[wasm_bindgen(method, catch, js_name = call)]
        pub fn call1(this: &Function, context: &JsValue, a: &JsValue) -> Result<JsValue, JsValue>;
    }
}

#[wasm_bindgen]
pub struct Counter { n: u32 }

#[wasm_bindgen]
impl Counter {
    #[wasm_bindgen(constructor)]
    pub fn new(n: u32) -> Counter { Counter { n } }
    pub fn add(&mut self, by: u32) -> u32 { self.n = self.n.wrapping_add(by); self.n }
}

#[wasm_bindgen]
pub struct Words { all: BTreeMap<String, u32> }

#[wasm_bindgen]
impl Words {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Words { Words { all: BTreeMap::new() } }
    pub fn push(&mut self, word: &str) { *self.all.entry(word.to_string()).or_insert(0) += 1; }
    pub fn get(&self, word: &str) -> Option<u32> { self.all.get(word).copied() }
}
