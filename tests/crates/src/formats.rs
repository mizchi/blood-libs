//! データ形式と HTTP・メールの見出し
use crate::Case;

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        _ => return None,
    })
}
