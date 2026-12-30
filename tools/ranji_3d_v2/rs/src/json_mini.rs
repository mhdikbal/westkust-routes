//! Parser & serializer JSON stdlib murni (zero external crates).
use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Num(f64),
    Str(String),
    Arr(Vec<Json>),
    Obj(BTreeMap<String, Json>),
}

impl Json {
    pub fn as_str(&self) -> Option<&str> {
        match self {
            Json::Str(s) => Some(s.as_str()),
            _ => None,
        }
    }
    pub fn as_f64(&self) -> Option<f64> {
        match self {
            Json::Num(n) => Some(*n),
            _ => None,
        }
    }
    pub fn as_i64(&self) -> Option<i64> {
        self.as_f64().map(|x| x.round() as i64)
    }
    pub fn as_arr(&self) -> Option<&[Json]> {
        match self {
            Json::Arr(a) => Some(a.as_slice()),
            _ => None,
        }
    }
    pub fn as_obj(&self) -> Option<&BTreeMap<String, Json>> {
        match self {
            Json::Obj(o) => Some(o),
            _ => None,
        }
    }
    pub fn get(&self, k: &str) -> Option<&Json> {
        self.as_obj()?.get(k)
    }
}

pub fn parse(src: &str) -> Result<Json, String> {
    let mut p = Parser { b: src.as_bytes(), i: 0 };
    let v = p.val()?;
    p.ws();
    if p.i != p.b.len() {
        return Err(format!("trailing bytes at {}", p.i));
    }
    Ok(v)
}

struct Parser<'a> {
    b: &'a [u8],
    i: usize,
}

impl<'a> Parser<'a> {
    fn ws(&mut self) {
        while self.i < self.b.len() && matches!(self.b[self.i], b' ' | b'\n' | b'\r' | b'\t') {
            self.i += 1;
        }
    }
    fn peek(&mut self) -> Option<u8> {
        self.ws();
        self.b.get(self.i).copied()
    }
    fn next(&mut self) -> Result<u8, String> {
        let c = *self.b.get(self.i).ok_or("unexpected eof")?;
        self.i += 1;
        Ok(c)
    }
    fn val(&mut self) -> Result<Json, String> {
        match self.peek().ok_or("unexpected eof")? {
            b'{' => self.obj(),
            b'[' => self.arr(),
            b'"' => self.str_val().map(Json::Str),
            b't' => { self.lit(b"true")?; Ok(Json::Bool(true)) }
            b'f' => { self.lit(b"false")?; Ok(Json::Bool(false)) }
            b'n' => { self.lit(b"null")?; Ok(Json::Null) }
            b'-' | b'0'..=b'9' => self.num(),
            c => Err(format!("unexpected byte {} at {}", c, self.i)),
        }
    }
    fn lit(&mut self, w: &[u8]) -> Result<(), String> {
        if self.b[self.i..].starts_with(w) {
            self.i += w.len();
            Ok(())
        } else {
            Err(format!("expected literal at {}", self.i))
        }
    }
    fn str_val(&mut self) -> Result<String, String> {
        if self.next()? != b'"' {
            return Err("expected quote".into());
        }
        let mut out = String::new();
        loop {
            let c = self.next()?;
            if c == b'"' {
                return Ok(out);
            }
            if c == b'\\' {
                let esc = self.next()?;
                match esc {
                    b'"' => out.push('"'),
                    b'\\' => out.push('\\'),
                    b'/' => out.push('/'),
                    b'b' => out.push('\u{0008}'),
                    b'f' => out.push('\u{000c}'),
                    b'n' => out.push('\n'),
                    b'r' => out.push('\r'),
                    b't' => out.push('\t'),
                    b'u' => {
                        let hex = std::str::from_utf8(self.b.get(self.i..self.i + 4).ok_or("eof in u16")?)
                            .map_err(|e| e.to_string())?;
                        let code = u16::from_str_radix(hex, 16).map_err(|e| e.to_string())?;
                        self.i += 4;
                        if (0xD800..=0xDBFF).contains(&code) {
                            if self.b.get(self.i..self.i + 2) == Some(b"\\u") {
                                self.i += 2;
                                let h2 = std::str::from_utf8(self.b.get(self.i..self.i + 4).ok_or("eof u16")?)
                                    .map_err(|e| e.to_string())?;
                                let c2 = u16::from_str_radix(h2, 16).map_err(|e| e.to_string())?;
                                self.i += 4;
                                let cp = 0x10000 + (((code as u32 - 0xD800) << 10) | (c2 as u32 - 0xDC00));
                                out.push(char::from_u32(cp).unwrap_or('\u{FFFD}'));
                            }
                        } else {
                            out.push(char::from_u32(code as u32).unwrap_or('\u{FFFD}'));
                        }
                    }
                    other => out.push(other as char),
                }
            } else if c < 0x80 {
                out.push(c as char);
            } else {
                let start = self.i - 1;
                while self.i < self.b.len() && (self.b[self.i] & 0xC0) == 0x80 {
                    self.i += 1;
                }
                let s = std::str::from_utf8(&self.b[start..self.i]).map_err(|e| e.to_string())?;
                out.push_str(s);
            }
        }
    }
    fn num(&mut self) -> Result<Json, String> {
        let start = self.i;
        if self.b[self.i] == b'-' { self.i += 1; }
        while self.i < self.b.len() && matches!(self.b[self.i], b'0'..=b'9' | b'.' | b'e' | b'E' | b'+' | b'-') {
            self.i += 1;
        }
        let s = std::str::from_utf8(&self.b[start..self.i]).map_err(|e| e.to_string())?;
        let n: f64 = s.parse().map_err(|e| format!("bad num {s}: {e}"))?;
        Ok(Json::Num(n))
    }
    fn arr(&mut self) -> Result<Json, String> {
        self.next()?;
        let mut out = Vec::new();
        if self.peek() == Some(b']') {
            self.next()?;
            return Ok(Json::Arr(out));
        }
        loop {
            out.push(self.val()?);
            match self.peek() {
                Some(b',') => { self.next()?; }
                Some(b']') => { self.next()?; return Ok(Json::Arr(out)); }
                _ => return Err(format!("expected , or ] at {}", self.i)),
            }
        }
    }
    fn obj(&mut self) -> Result<Json, String> {
        self.next()?;
        let mut out = BTreeMap::new();
        if self.peek() == Some(b'}') {
            self.next()?;
            return Ok(Json::Obj(out));
        }
        loop {
            self.ws();
            let k = self.str_val()?;
            if self.peek() != Some(b':') {
                return Err(format!("expected : at {}", self.i));
            }
            self.next()?;
            let v = self.val()?;
            out.insert(k, v);
            match self.peek() {
                Some(b',') => { self.next()?; }
                Some(b'}') => { self.next()?; return Ok(Json::Obj(out)); }
                _ => return Err(format!("expected , or }} at {}", self.i)),
            }
        }
    }
}

pub fn escape_str(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
}

pub fn write_compact(v: &Json, out: &mut String) {
    match v {
        Json::Null => out.push_str("null"),
        Json::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        Json::Num(n) => {
            if n.fract() == 0.0 && n.abs() < 1e15 {
                out.push_str(&format!("{}", *n as i64));
            } else {
                let s = format!("{:.3}", n);
                let trimmed = s.trim_end_matches('0').trim_end_matches('.');
                out.push_str(if trimmed.is_empty() { "0" } else { trimmed });
            }
        }
        Json::Str(s) => escape_str(s, out),
        Json::Arr(a) => {
            out.push('[');
            for (i, item) in a.iter().enumerate() {
                if i > 0 { out.push(','); }
                write_compact(item, out);
            }
            out.push(']');
        }
        Json::Obj(o) => {
            out.push('{');
            for (i, (k, val)) in o.iter().enumerate() {
                if i > 0 { out.push(','); }
                escape_str(k, out);
                out.push(':');
                write_compact(val, out);
            }
            out.push('}');
        }
    }
}
