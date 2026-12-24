///|
fn channels(img : @pixelmatch.Image) -> String {
  let out : Array[String] = []
  for value in img.data {
    out.push(value.to_string())
  }
  out.join(",")
}

///|
fn main {
  for shape in [(1, 1), (1, 7), (8, 1), (5, 3), (17, 13), (32, 19)] {
    let (w, h) = shape
    let a = @pixelmatch.Image::new(w, h)
    let b = @pixelmatch.Image::new(w, h)
    for i in 0..<(w * h * 4) {
      a.data[i] = (i * 37 + 113) % 256
      b.data[i] = if i % 5 == 1 { (i * 11 + 7) % 256 } else { a.data[i] }
    }
    if w == 5 {
      for y in 0..<h {
        for x in 0..<w {
          let c = if x < 2 { 0 } else { 255 }
          let d = if x == 2 { 128 } else { c }
          a.set_pixel(x, y, @pixelmatch.Color::rgb(d, d, d))
          b.set_pixel(x, y, @pixelmatch.Color::rgb(c, c, c))
        }
      }
    }
    println("\{w} \{h}")
    println(channels(a))
    println(channels(b))
    let defaults = @pixelmatch.Options::default()
    let alt = @pixelmatch.Color::rgb(5, 50, 250)
    for options in [
      defaults,
      { ..defaults, include_aa: true, diff_mask: true, threshold: 0.0 },
      { ..defaults, alpha: 0.7, threshold: 0.23, diff_color_alt: Some(alt) },
    ] {
      let out = @pixelmatch.Image::new(w, h)
      let n = @pixelmatch.pixelmatch(a, b, Some(out), options)
      println(n)
      println(channels(out))
    }
  }
}
