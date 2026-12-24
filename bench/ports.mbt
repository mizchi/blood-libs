///|
// Match the Blood harness: ~5 ms per batch, three warmups, fifteen samples.
fn measure(label : String, expected : Int32, op : () -> Int32) -> Unit {
  fn batch(n : Int32) -> Double {
    let start = @bench.monotonic_clock_start()
    for _ in 0..<n {
      if op() != expected {
        abort("result changed in \{label}")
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
fn pixels(kind : String, dump? : String, packed~ : Bool = false) -> Unit {
  let w = 1920
  let h = 1080
  let a = @pixelmatch.Image::new(w, h)
  let b = @pixelmatch.Image::new(w, h)
  for i in 0..<(w * h) {
    let x = i % w
    let rgb = (i * 91337 + 7919) & 0xffffff
    let alpha = if kind == "alpha" { i % 256 } else { 255 }
    let same = kind == "equal" || (kind == "sparse" && i % 997 != 0)
    let y = i / w
    if kind == "edges" {
      let bg = if x % 20 < 10 { 16 } else { 238 }
      let fg = if x % 20 == 10 { 136 } else { bg }
      a.set_pixel(x, y, @pixelmatch.Color::rgb(fg, fg, fg))
      b.set_pixel(x, y, @pixelmatch.Color::rgb(bg, bg, bg))
    } else {
      let r = rgb & 255
      let g = (rgb >> 8) & 255
      let blue = rgb >> 16
      let color = @pixelmatch.Color::rgba(r, g, blue, alpha)
      a.set_pixel(x, y, color)
      b.set_pixel(
        x,
        y,
        if same {
          color
        } else {
          @pixelmatch.Color::rgba(255 - r, 255 - g, 255 - blue, alpha)
        },
      )
    }
  }
  let defaults = @pixelmatch.Options::default()
  let opts = { ..defaults, include_aa: kind == "dense", }
  if packed {
    let len = w * h * 4
    let left = FixedArray::makei(len, fn(i) { a.data[i].to_byte() })
    let right = FixedArray::makei(len, fn(i) { b.data[i].to_byte() })
    fn compare(out : FixedArray[Byte]?) -> Int32 {
      @pixelmatch.pixelmatch_rgba(left, right, out, opts, width=w, height=h)
    }
    let output : FixedArray[Byte] = FixedArray::make(len, 0)
    let n = compare(Some(output))
    let mut sum = 0L
    for i, value in output {
      sum += (value.to_int() * (1 + i % 65521)).to_int64()
    }
    println("verify \{kind} \{n} \{sum}")
    if dump is Some(path) {
      try! @fs.write_bytes_to_file(path, Bytes::makei(len, fn(i) { output[i] }))
      return
    }
    measure("\{kind}.byte.1.count", n, fn() { compare(None) })
    if kind != "equal" {
      measure("\{kind}.byte.1.diff", n + output[w * h].to_int(), fn() {
        let buf : FixedArray[Byte] = FixedArray::make(len, 0)
        compare(Some(buf)) + buf[w * h].to_int()
      })
    }
    return
  }
  let reference = @pixelmatch.Image::new(w, h)
  let changed = @pixelmatch.pixelmatch(a, b, Some(reference), opts)
  let mut checksum = 0L
  for i, value in reference.data {
    checksum += (value.to_int() * (1 + i % 65521)).to_int64()
  }
  println("verify \{kind} \{changed} \{checksum}")
  if dump is Some(path) {
    let rgba = Bytes::makei(w * h * 4, fn(i) {
      reference.data[i].to_int().to_byte()
    })
    try! @fs.write_bytes_to_file(path, rgba)
    return
  }
  measure("\{kind}.moon.1.count", changed, fn() {
    @pixelmatch.pixelmatch(a, b, None, opts)
  })
  if kind != "equal" {
    measure("\{kind}.moon.1.diff", changed + reference.data[w * h].to_int(), fn() {
      let out = @pixelmatch.Image::new(w, h)
      @pixelmatch.pixelmatch(a, b, Some(out), opts) + out.data[w * h].to_int()
    })
  }
  if kind == "dense" || kind == "equal" {
    // Native pixelmatch_fast uses 35215 * threshold^4. Match the full API's 35215 * 0.1^2.
    measure("\{kind}.fast.1.count", changed, fn() {
      @pixelmatch.pixelmatch_fast(a, b, 0.31622776601683794)
    })
  }
}

///|
fn other(path : String) -> Unit {
  let db = @ripple.Database::new()
  let rt = db.runtime()
  let input : @ripple.Input[Int32, UInt64] = db.input()
  input.register(rt)
  let half : @ripple.Query[Int32, UInt64] = db.query(fn(rt, k) {
    input.get(rt, k).unwrap() / 2
  })
  half.register(rt)
  let double : @ripple.Query[Int32, UInt64] = db.query(fn(rt, k) {
    half.fetch(rt, k) * 2
  })
  double.register(rt)
  let mut n = 0UL
  measure("ripple.moon.1.1024", 1, fn() {
    let mut last = 0UL
    for _ in 0..<1024 {
      n += 1
      input.set(rt, 0, n) |> ignore
      last = double.fetch(rt, 0)
    }
    if last == n {
      1
    } else {
      0
    }
  })
  let data = try! @fs.read_file_to_bytes(path)
  fn read() -> Array[Int64?] {
    let file = try! @parquet.read_bytes_columnar(data)
    match file.column_data()[0] {
      NullableInt64Values(values) => values
      _ => abort("expected nullable INT64")
    }
  }
  let values = read()
  if values.length() != 100000 {
    abort("length")
  }
  for i, value in values {
    let expected = if i % 16 == 0 { None } else { Some(i.to_int64()) }
    if value != expected {
      abort("value")
    }
  }
  measure("parquet.moon.1.open100000", 100000, fn() {
    let column = read()
    if column[99999] != Some(99999L) {
      abort("value")
    }
    column.length()
  })
}

///|
fn main {
  if @env.args()[1] == "byte" {
    if @env.args().length() == 4 {
      pixels(@env.args()[2], packed=true, dump=@env.args()[3])
    } else {
      pixels(@env.args()[2], packed=true)
    }
    return
  }
  if @env.args()[1] == "rgba" {
    pixels(@env.args()[2], dump=@env.args()[3])
    return
  }
  if @env.args()[1] == "other" {
    other(@env.args()[2])
    return
  }
  for kind in @env.args()[1:] {
    pixels(kind)
  }
}
