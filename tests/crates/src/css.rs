//! cssparser の字句と規則を、Blood 側と同じ文字列に直す。
use crate::text;
use cssparser::*;

type Fail<'i> = ParseError<'i, ()>;

struct Piece {
    depth: usize,
    kind: char,
    shown: String,
}

fn numeral(raw: &str) -> &str {
    let b = raw.as_bytes();
    let digits = |mut i: usize| {
        while i < b.len() && b[i].is_ascii_digit() {
            i += 1;
        }
        i
    };
    let mut i = digits(usize::from(b"+-".contains(&b[0])));
    if i + 1 < b.len() && b[i] == b'.' && b[i + 1].is_ascii_digit() {
        i = digits(i + 1);
    }
    if i < b.len() && b[i] | 32 == b'e' {
        let from = i + 1 + usize::from(i + 1 < b.len() && b"+-".contains(&b[i + 1]));
        if from < b.len() && b[from].is_ascii_digit() {
            i = digits(from);
        }
    }
    &raw[..i]
}

// closed は、文の終わりで途切れた括弧も閉じたものとして書くこと。
fn pieces(input: &mut Parser, depth: usize, closed: bool, out: &mut Vec<Piece>) {
    loop {
        let start = input.position();
        let Ok(token) = input.next_including_whitespace_and_comments().cloned() else { return };
        let raw = input.slice_from(start);
        let word = |mark: &str, s: &str| format!("{mark}{}{}", text(s), text(&token.to_css_string()));
        let (kind, shown) = match &token {
            Token::Ident(s) => ('i', word("i", s)),
            Token::Function(s) => ('(', word("f", s)),
            Token::AtKeyword(s) => ('@', word("@", s)),
            Token::Hash(s) => ('#', word("#", s)),
            Token::IDHash(s) => ('#', word("##", s)),
            Token::QuotedString(s) => ('s', word("s", s)),
            Token::BadString(s) => ('s', format!("S{}", text(&**s))),
            Token::UnquotedUrl(s) => ('u', word("u", s)),
            Token::BadUrl(s) => ('u', format!("U{}", text(&**s))),
            Token::Number { .. } => ('n', format!("n{raw}")),
            Token::Percentage { .. } => ('n', format!("{raw}")),
            Token::Dimension { unit, .. } => ('n', format!("n{}{}", numeral(raw), text(&**unit))),
            Token::WhiteSpace(_) => (' ', " ".into()),
            Token::Comment(s) => ('/', format!("/{}", text(s))),
            Token::Delim(c) => (*c, format!("d{}", text(&c.to_string()))),
            Token::IncludeMatch => ('~', "d\"~\"d\"=\"".into()),
            Token::DashMatch => ('|', "d\"|\"d\"=\"".into()),
            Token::PrefixMatch => ('^', "d\"^\"d\"=\"".into()),
            Token::SuffixMatch => ('$', "d\"$\"d\"=\"".into()),
            Token::SubstringMatch => ('*', "d\"*\"d\"=\"".into()),
            Token::ParenthesisBlock => ('(', "(".into()),
            Token::SquareBracketBlock => ('[', "[".into()),
            Token::CurlyBracketBlock => ('{', "{".into()),
            _ => (':', token.to_css_string()),
        };
        out.push(Piece { depth, kind, shown });
        if "([{".contains(kind) {
            let mut end = input.position();
            let _ = input.parse_nested_block(|i| -> Result<(), Fail> {
                pieces(i, depth + 1, closed, out);
                end = i.position();
                Ok(())
            });
            if closed || input.position() > end {
                let c = match kind { '(' => ")", '[' => "]", _ => "}" };
                out.push(Piece { depth: depth + 1, kind: ')', shown: c.into() });
            }
        }
    }
}

pub fn tokens(css: &str) -> String {
    let mut out = vec![];
    pieces(&mut Parser::new(&mut ParserInput::new(css)), 0, false, &mut out);
    out.iter().map(|p| p.shown.as_str()).collect()
}

fn values(input: &mut Parser) -> Vec<Piece> {
    let mut out = vec![];
    pieces(input, 0, true, &mut out);
    out.retain(|p| p.kind != '/' || !p.shown.starts_with('/'));
    trimmed(out)
}

fn trimmed(mut out: Vec<Piece>) -> Vec<Piece> {
    while out.last().is_some_and(|p| p.kind == ' ') {
        out.pop();
    }
    let lead = out.iter().take_while(|p| p.kind == ' ').count();
    out.split_off(lead)
}

fn shown(values: &[Piece]) -> String {
    format!("[{}]", values.iter().map(|p| p.shown.as_str()).collect::<String>())
}

struct Sheet;

impl<'i> DeclarationParser<'i> for Sheet {
    type Declaration = String;
    type Error = ();
    fn parse_value<'t>(&mut self, name: CowRcStr<'i>, input: &mut Parser<'i, 't>, _: &ParserState) -> Result<String, Fail<'i>> {
        let mut value = values(input);
        let marks: Vec<usize> = (0..value.len()).filter(|&i| value[i].kind != ' ').collect();
        let mut important = "";
        if let [.., mark, word] = marks[..] {
            if value[mark].kind == '!' && value[word].kind == 'i' && value[word].shown.to_lowercase().starts_with("i\"important\"") {
                important = "!";
                value.truncate(mark);
                value = trimmed(value);
            }
        }
        let braces = value.iter().any(|p| p.depth == 0 && p.kind == '{');
        let blocks = value.iter().filter(|p| p.depth == 0).count();
        if braces && blocks > 1 && !name.starts_with("--") {
            return Err(input.new_custom_error(()));
        }
        Ok(format!("{}:{}{important}", text(&*name), shown(&value)))
    }
}

impl<'i> AtRuleParser<'i> for Sheet {
    type Prelude = String;
    type AtRule = String;
    type Error = ();
    fn parse_prelude<'t>(&mut self, name: CowRcStr<'i>, input: &mut Parser<'i, 't>) -> Result<String, Fail<'i>> {
        Ok(format!("@{}{}", text(&*name), shown(&values(input))))
    }
    fn rule_without_block(&mut self, prelude: String, _: &ParserState) -> Result<String, ()> {
        Ok(prelude)
    }
    fn parse_block<'t>(&mut self, prelude: String, _: &ParserState, input: &mut Parser<'i, 't>) -> Result<String, Fail<'i>> {
        Ok(prelude + &body(input))
    }
}

impl<'i> QualifiedRuleParser<'i> for Sheet {
    type Prelude = String;
    type QualifiedRule = String;
    type Error = ();
    fn parse_prelude<'t>(&mut self, input: &mut Parser<'i, 't>) -> Result<String, Fail<'i>> {
        Ok(shown(&values(input)))
    }
    fn parse_block<'t>(&mut self, prelude: String, _: &ParserState, input: &mut Parser<'i, 't>) -> Result<String, Fail<'i>> {
        Ok(prelude + &body(input))
    }
}

impl<'i> RuleBodyItemParser<'i, String, ()> for Sheet {
    fn parse_qualified(&self) -> bool {
        true
    }
    fn parse_declarations(&self) -> bool {
        true
    }
}

fn body(input: &mut Parser) -> String {
    let items: Vec<String> = RuleBodyParser::new(input, &mut Sheet).flatten().collect();
    format!("{{{}}}", items.join(";"))
}

pub fn sheet(css: &str) -> String {
    let mut input = ParserInput::new(css);
    StyleSheetParser::new(&mut Parser::new(&mut input), &mut Sheet).flatten().collect::<Vec<_>>().join(";")
}

pub fn items(css: &str) -> String {
    body(&mut Parser::new(&mut ParserInput::new(css)))
}

pub fn nth(css: &str) -> String {
    let mut input = ParserInput::new(css);
    let mut input = Parser::new(&mut input);
    match input.parse_entirely(|i| parse_nth(i).map_err(Fail::from)) {
        Ok((a, b)) => format!("{a} {b}"),
        Err(_) => "error".into(),
    }
}

pub fn number(css: &str) -> String {
    match Parser::new(&mut ParserInput::new(css)).next() {
        Ok(Token::Number { value, .. }) => format!("{value:e}"),
        _ => "error".into(),
    }
}
