//! CSS・問い合わせ言語・シンボル名
use crate::Case;

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        _ => return None,
    })
}
