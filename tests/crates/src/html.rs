//! html5ever の木を、節ごとに 1 行の形で書き出す。
use crate::{text, Case};
use html5ever::serialize::{serialize, SerializeOpts, TraversalScope};
use html5ever::tendril::TendrilSink;
use html5ever::tree_builder::{QuirksMode, TreeBuilderOpts};
use html5ever::{ns, parse_document, parse_fragment, LocalName, Namespace, ParseOpts, QualName};
use markup5ever_rcdom::{Handle, NodeData, RcDom, SerializableHandle};

fn space(ns: &Namespace) -> &'static str {
    match *ns {
        ns!(svg) => "svg ",
        ns!(mathml) => "math ",
        _ => "",
    }
}

fn prefix(ns: &Namespace) -> &'static str {
    match *ns {
        ns!(xlink) => "xlink ",
        ns!(xml) => "xml ",
        ns!(xmlns) => "xmlns ",
        _ => "",
    }
}

fn show(out: &mut String, node: &Handle, depth: usize) {
    let data = match &node.data {
        NodeData::Document => "top".to_string(),
        NodeData::Doctype { name, public_id, system_id } => format!("doctype {} {} {}", text(&name[..]), text(&public_id[..]), text(&system_id[..])),
        NodeData::Text { contents } => text(&contents.borrow()[..]),
        NodeData::Comment { contents } => format!("comment {}", text(&contents[..])),
        NodeData::Element { name, attrs, .. } => {
            let attrs: String = attrs.borrow().iter().map(|a| format!(" {}{}={}", prefix(&a.name.ns), a.name.local, text(&a.value[..]))).collect();
            format!("<{}{}{attrs}>", space(&name.ns), name.local)
        }
        NodeData::ProcessingInstruction { .. } => unreachable!(),
    };
    out.push_str(&format!("|{depth} {data}"));
    if let NodeData::Element { template_contents, .. } = &node.data {
        if let Some(inside) = &*template_contents.borrow() {
            inside.children.borrow().iter().for_each(|c| show(out, c, depth + 1));
        }
    }
    node.children.borrow().iter().for_each(|c| show(out, c, depth + 1));
}

fn has_template(node: &Handle) -> bool {
    matches!(&node.data, NodeData::Element { template_contents, .. } if template_contents.borrow().is_some()) || node.children.borrow().iter().any(has_template)
}

fn words(out: &mut String, node: &Handle) {
    if let NodeData::Text { contents } = &node.data {
        out.push_str(&contents.borrow());
    }
    node.children.borrow().iter().for_each(|c| words(out, c));
}

/// scraper で探した要素の、名前と中の文字。
pub fn find(c: &Case) -> String {
    let page = scraper::Html::parse_document(&c.a);
    let list = scraper::Selector::parse(&c.b).unwrap();
    page.root_element().select(&list).map(|e| format!("{} {} ", e.value().name(), text(&e.text().collect::<String>()))).collect()
}

pub fn parse(c: &Case) -> String {
    let scripting = c.n == 0;
    let opts = ParseOpts { tree_builder: TreeBuilderOpts { scripting_enabled: scripting, ..Default::default() }, ..Default::default() };
    let fragment = c.op == "html.fragment";
    let dom = if fragment {
        let (ns, name) = match c.b.split_once(' ') {
            Some(("svg", name)) => (ns!(svg), name),
            Some((_, name)) => (ns!(mathml), name),
            None => (ns!(html), &c.b[..]),
        };
        parse_fragment(RcDom::default(), opts, QualName::new(None, ns, LocalName::from(name)), vec![], scripting).one(c.a.as_str())
    } else {
        parse_document(RcDom::default(), opts).one(c.a.as_str())
    };
    let root = dom.document.children.borrow().first().cloned();
    let top = if fragment { root.unwrap() } else { dom.document.clone() };
    let mut out = match dom.quirks_mode.get() {
        QuirksMode::NoQuirks => "none",
        QuirksMode::LimitedQuirks => "limited",
        QuirksMode::Quirks => "full",
    }
    .to_string();
    top.children.borrow().iter().for_each(|n| show(&mut out, n, 0));
    let mut inside = String::new();
    words(&mut inside, &top);
    out.push_str(&format!(" {} ", text(&inside)));
    // 実物の木は、書き出すとき <template> の中身を落とす。
    if has_template(&top) {
        return out + "template";
    }
    let mut html = vec![];
    let opts = SerializeOpts { scripting_enabled: scripting, traversal_scope: TraversalScope::ChildrenOnly(None), create_missing_parent: false };
    serialize(&mut html, &SerializableHandle::from(top), opts).unwrap();
    out + &text(std::str::from_utf8(&html).unwrap())
}
