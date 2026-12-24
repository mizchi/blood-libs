// 1 step ごとの時間から、Blood 版と同じ形の JSON を 1 行出す。
pub fn report(name: &str, mut ns: Vec<u128>, last_y: f32) {
    let steps = ns.len();
    let mean = ns.iter().sum::<u128>() / steps as u128;
    ns.sort();
    println!("{{\"name\":\"{name}\",\"steps\":{steps},\"mean_ns\":{mean},\"median_ns\":{},\"p95_ns\":{},\"last_y\":{last_y:.4}}}", ns[steps / 2], ns[steps * 95 / 100]);
}
