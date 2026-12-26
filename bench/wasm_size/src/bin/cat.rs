use std::io::{Read, Write};
fn main() -> std::io::Result<()> { let mut t = vec![]; std::io::stdin().read_to_end(&mut t)?; let n = t.iter().filter(|b| **b == 10).count(); write!(std::io::stdout(), "{n} lines\n") }
