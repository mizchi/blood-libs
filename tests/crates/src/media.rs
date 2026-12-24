//! 画像・音声・文書・そのほかのファイル形式
use crate::Case;

pub fn run(c: &Case) -> Option<String> {
    Some(match c.op.as_str() {
        _ => return None,
    })
}
