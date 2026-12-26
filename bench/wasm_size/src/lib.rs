use std::alloc::{alloc, dealloc, Layout};
#[no_mangle] pub unsafe extern "C" fn blood_alloc(n: usize, a: usize) -> *mut u8 { alloc(Layout::from_size_align_unchecked(n.max(1), a)) }
#[no_mangle] pub unsafe extern "C" fn blood_free(p: *mut u8, n: usize) { dealloc(p, Layout::from_size_align_unchecked(n.max(1), 16)) }
#[allow(dead_code)] unsafe fn view<'a>(p: *const u8, n: usize) -> &'a [u8] { std::slice::from_raw_parts(p, n) }
#[cfg(feature = "add")] #[no_mangle] pub extern "C" fn w_add(a: u32, b: u32) -> u32 { a + b }
#[cfg(feature = "bytes")] #[no_mangle] pub unsafe extern "C" fn w_sum(p: *const u8, n: usize) -> u32 { view(p, n).iter().fold(0u32, |h, b| h.wrapping_mul(31).wrapping_add(*b as u32)) }
#[cfg(feature = "upper")] #[no_mangle] pub unsafe extern "C" fn w_upper(p: *const u8, n: usize) -> u32 {
    let mut out: Vec<u8> = Vec::new();
    for &b in view(p, n) { out.push(if (97..=122).contains(&b) { b - 32 } else { b }) }
    out.iter().fold(0u32, |h, b| h.wrapping_mul(31).wrapping_add(*b as u32))
}
#[cfg(feature = "fmt")] #[no_mangle] pub extern "C" fn w_fmt(a: u32, b: i64) -> u32 { format!("a={a} b={b}").len() as u32 }
#[cfg(feature = "map")] #[no_mangle] pub unsafe extern "C" fn w_words(p: *const u8, n: usize) -> u32 {
    let text = std::str::from_utf8(view(p, n)).unwrap_or("");
    let mut seen: std::collections::HashMap<String, u32> = Default::default();
    for w in text.split(' ') { *seen.entry(w.to_string()).or_insert(0) += 1 }
    seen.values().copied().max().unwrap_or(0)
}
#[cfg(feature = "json")] #[derive(serde::Serialize, serde::Deserialize)] struct Item { id: u32, name: String, tags: Vec<String> }
#[cfg(feature = "json")] #[no_mangle] pub unsafe extern "C" fn w_json(p: *const u8, n: usize) -> u32 {
    match serde_json::from_slice::<Item>(view(p, n)) { Ok(x) => serde_json::to_string(&x).unwrap().len() as u32, Err(_) => 0 }
}
