//! selectors のセレクタを、scraper の木に当てる。
use crate::Case;
use cssparser::{Parser, ParserInput};
use scraper::selector::Simple;
use scraper::{ElementRef, Html};
use selectors::context::{MatchingContext, MatchingForInvalidation, MatchingMode, NeedsSelectorFlags, QuirksMode, SelectorCaches};
use selectors::parser::{ParseRelative, SelectorList, SelectorParseErrorKind};
use selectors::{matching::matches_selector, Element};

// scraper の読み手は of S を読まないので、読む設定で作り直す。
struct Full;

impl<'i> selectors::parser::Parser<'i> for Full {
    type Impl = Simple;
    type Error = SelectorParseErrorKind<'i>;
    fn parse_is_and_where(&self) -> bool {
        true
    }
    fn parse_has(&self) -> bool {
        true
    }
    fn parse_nth_child_of(&self) -> bool {
        true
    }
}

fn html(lines: &[Vec<&str>], at: usize) -> String {
    let node = &lines[at];
    let attributes: String = node[3..].iter().map(|a| a.split_once('=').unwrap()).map(|(k, v)| format!(" {k}=\"{}\"", v.replace('&', "&amp;").replace('"', "&quot;"))).collect();
    let children: String = (at + 1..lines.len()).filter(|&i| lines[i][0] == at.to_string()).map(|i| html(lines, i)).collect();
    format!("<{0} data-n={at}{attributes}>{1}{children}</{0}>", node[1], node[2])
}

fn number(e: &ElementRef) -> usize {
    e.value().attr("data-n").unwrap().parse().unwrap()
}

pub fn select(c: &Case) -> String {
    let lines: Vec<Vec<&str>> = c.b.split('\n').map(|l| l.split('\t').collect()).collect();
    let page = Html::parse_document(&format!("<!doctype html>{}", html(&lines, 0)));
    let mut input = ParserInput::new(&c.a);
    let Ok(list) = SelectorList::parse(&Full, &mut Parser::new(&mut input), ParseRelative::No) else { return "error".into() };
    let all = || page.tree.nodes().filter_map(ElementRef::wrap);
    assert_eq!(all().count(), lines.len());
    let top = all().find(|e| number(e) == c.n as usize).unwrap();
    let hit = |e: &ElementRef| {
        let mut caches = SelectorCaches::default();
        let mut context = MatchingContext::new(MatchingMode::Normal, None, &mut caches, QuirksMode::NoQuirks, NeedsSelectorFlags::No, MatchingForInvalidation::No);
        context.scope_element = Some(top.opaque());
        list.slice().iter().any(|s| matches_selector(s, 0, None, e, &mut context))
    };
    let weights: Vec<String> = list.slice().iter().map(|s| s.specificity()).map(|w| format!("{}.{}.{}", w >> 20, w >> 10 & 1023, w & 1023)).collect();
    let inside: Vec<String> = top.descendent_elements().skip(1).filter(hit).map(|e| number(&e).to_string()).collect();
    format!("{} {} {}", weights.join(","), hit(&top), inside.join(","))
}
