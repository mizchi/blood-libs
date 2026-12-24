///|
// Timed batches follow bench/ports.mbt. Both codecs read the same PNG.
fn measure(label : String, expected : Int32, op : () -> Int32) -> Unit {
  fn batch(n : Int32) -> Double {
    let start = @bench.monotonic_clock_start()
    for _ in 0..<n {
      if op() != expected {
        abort("result changed")
      }
    }
    @bench.monotonic_clock_end(start)
  }
  let mut n = 1
  while batch(n) < 5000.0 {
    n *= 2
  }
  for _ in 0..<3 {
    ignore(batch(n))
  }
  let times = Array::makei(15, fn(_) {
    (batch(n) * 1000.0).to_int64().to_string()
  })
  let samples = times.join(" ")
  println("\{label} \{n} \{samples}")
}

///|
fn main {
  let args = @env.args()
  let png = try! @fs.read_file_to_bytes(args[2])
  let img = try! @image.decode_png(png)
  let bytes = try! @image.encode_png(img)
  if args[1] == "convert" {
    try! @fs.write_bytes_to_file(args[3], img.data)
    try! @fs.write_bytes_to_file(args[4], bytes)
    return
  }
  measure("moon.decode", img.data.length(), fn() {
    let out = try! @image.decode_png(png)
    out.data.length()
  })
  measure("moon.encode", bytes.length(), fn() {
    let out = try! @image.encode_png(img)
    out.length()
  })
}
