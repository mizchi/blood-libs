///|
fn main {
  let db = @ripple.Database::new()
  let rt = db.runtime()
  let input : @ripple.Input[Int32, Int32] = db.input()
  input.register(rt)
  let mut picks = 0
  let mut decades = 0
  let mut totals = 0
  let pick : @ripple.Query[Int32, Int32] = db.query(fn(rt, _) {
    picks += 1
    input.get(rt, input.get(rt, 0).unwrap() + 1).unwrap()
  })
  pick.register(rt)
  let decade : @ripple.Query[Int32, Int32] = db.query(fn(rt, key) {
    decades += 1
    pick.fetch(rt, key) / 10
  })
  decade.register(rt)
  let total : @ripple.Query[Int32, Int32] = db.query(fn(rt, key) {
    totals += 1
    decade.fetch(rt, key) * 10
  })
  total.register(rt)
  input.set(rt, 0, 0) |> ignore
  input.set(rt, 2, 24) |> ignore
  println("value,pick,decade,total")
  for event in [(1, 10), (1, 10), (1, 11), (1, 20), (0, 1), (1, 40), (2, 32)] {
    input.set(rt, event.0, event.1) |> ignore
    let value = total.fetch(rt, 0)
    println("\{value},\{picks},\{decades},\{totals}")
  }
}
