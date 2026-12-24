use std::collections::BTreeMap;

/// Parse RFC-4180 CSV text (supporting UTF-8 BOM, quoted fields, "" escapes,
/// and embedded newlines inside quotes) into ordered header-keyed maps.
pub fn parse_csv(input: &str) -> Result<Vec<BTreeMap<String, String>>, String> {
    let text = input.strip_prefix('\u{FEFF}').unwrap_or(input);
    let mut rows: Vec<Vec<String>> = Vec::new();
    let mut row: Vec<String> = Vec::new();
    let mut field = String::new();
    let mut chars = text.chars().peekable();
    let mut in_quotes = false;
    let mut field_started = false;

    while let Some(c) = chars.next() {
        if in_quotes {
            if c == '"' {
                if chars.peek() == Some(&'"') {
                    chars.next();
                    field.push('"');
                } else {
                    in_quotes = false;
                }
            } else {
                field.push(c);
            }
        } else {
            match c {
                '"' if !field_started => {
                    in_quotes = true;
                    field_started = true;
                }
                ',' => {
                    row.push(std::mem::take(&mut field));
                    field_started = false;
                }
                '\r' => {
                    if chars.peek() == Some(&'\n') {
                        chars.next();
                    }
                    row.push(std::mem::take(&mut field));
                    if !(row.len() == 1 && row[0].is_empty() && rows.is_empty()) {
                        rows.push(std::mem::take(&mut row));
                    } else {
                        row.clear();
                    }
                    field_started = false;
                }
                '\n' => {
                    row.push(std::mem::take(&mut field));
                    if !(row.len() == 1 && row[0].is_empty()) || !rows.is_empty() {
                        rows.push(std::mem::take(&mut row));
                    } else {
                        row.clear();
                    }
                    field_started = false;
                }
                _ => {
                    field.push(c);
                    field_started = true;
                }
            }
        }
    }
    if in_quotes {
        return Err("Unterminated quoted CSV field".to_string());
    }
    if field_started || !row.is_empty() {
        row.push(field);
        rows.push(row);
    }

    // Drop trailing completely-empty rows caused by trailing newline
    while let Some(last) = rows.last() {
        if last.len() == 1 && last[0].is_empty() {
            rows.pop();
        } else {
            break;
        }
    }
    if rows.is_empty() {
        return Ok(Vec::new());
    }

    let headers = rows[0].clone();
    let mut out = Vec::with_capacity(rows.len().saturating_sub(1));
    for (idx, r) in rows.iter().enumerate().skip(1) {
        if r.len() != headers.len() {
            return Err(format!(
                "CSV row {} has {} columns, expected {}",
                idx + 1,
                r.len(),
                headers.len()
            ));
        }
        let mut map = BTreeMap::new();
        for (h, v) in headers.iter().zip(r.iter()) {
            map.insert(h.clone(), v.clone());
        }
        out.push(map);
    }
    Ok(out)
}

#[allow(dead_code)]
#[derive(Clone, Debug, PartialEq)]
pub enum Json {
    Null,
    Bool(bool),
    Int(i64),
    Str(String),
    Arr(Vec<Json>),
    Obj(BTreeMap<String, Json>),
}

impl Json {
    pub fn obj(pairs: Vec<(&str, Json)>) -> Json {
        let mut map = BTreeMap::new();
        for (k, v) in pairs {
            map.insert(k.to_string(), v);
        }
        Json::Obj(map)
    }

    pub fn s(v: &str) -> Json {
        Json::Str(v.to_string())
    }

    pub fn to_pretty_string(&self) -> String {
        let mut buf = String::new();
        write_json(self, &mut buf, Some(0));
        buf.push('\n');
        buf
    }

    #[allow(dead_code)]
    pub fn to_compact_string(&self) -> String {
        let mut buf = String::new();
        write_json(self, &mut buf, None);
        buf
    }
}

pub fn parse_json(input: &str) -> Result<Json, String> {
    let bytes = input.as_bytes();
    let mut pos = 0usize;
    let skip_ws = |p: &mut usize| {
        while *p < bytes.len() && matches!(bytes[*p], b' ' | b'\n' | b'\r' | b'\t') {
            *p += 1;
        }
    };
    fn parse_str(input: &str, p: &mut usize) -> Result<String, String> {
        let bytes = input.as_bytes();
        if *p >= bytes.len() || bytes[*p] != b'"' {
            return Err(format!("Expected '\"' at byte {}", *p));
        }
        *p += 1;
        let mut out = String::new();
        while *p < bytes.len() {
            let b = bytes[*p];
            if b == b'"' {
                *p += 1;
                return Ok(out);
            } else if b == b'\\' {
                *p += 1;
                if *p >= bytes.len() {
                    return Err("Unterminated escape in JSON string".to_string());
                }
                match bytes[*p] {
                    b'"' => out.push('"'),
                    b'\\' => out.push('\\'),
                    b'/' => out.push('/'),
                    b'n' => out.push('\n'),
                    b'r' => out.push('\r'),
                    b't' => out.push('\t'),
                    b'u' => {
                        if *p + 4 >= bytes.len() {
                            return Err("Invalid \\u escape in JSON".to_string());
                        }
                        let hex = &input[*p + 1..*p + 5];
                        let code = u32::from_str_radix(hex, 16)
                            .map_err(|_| format!("Invalid hex in \\u{}", hex))?;
                        let ch = char::from_u32(code).ok_or_else(|| "Invalid unicode scalar".to_string())?;
                        out.push(ch);
                        *p += 4;
                    }
                    other => return Err(format!("Unsupported JSON escape \\{}", other as char)),
                }
                *p += 1;
            } else {
                let ch = input[*p..].chars().next().ok_or_else(|| "EOF in JSON string".to_string())?;
                out.push(ch);
                *p += ch.len_utf8();
            }
        }
        Err("Unterminated JSON string".to_string())
    }
    fn parse_val(input: &str, p: &mut usize, skip_ws: &dyn Fn(&mut usize)) -> Result<Json, String> {
        skip_ws(p);
        let bytes = input.as_bytes();
        if *p >= bytes.len() {
            return Err("Unexpected EOF in JSON".to_string());
        }
        match bytes[*p] {
            b'"' => Ok(Json::Str(parse_str(input, p)?)),
            b'{' => {
                *p += 1;
                skip_ws(p);
                let mut map = BTreeMap::new();
                if *p < bytes.len() && bytes[*p] == b'}' {
                    *p += 1;
                    return Ok(Json::Obj(map));
                }
                loop {
                    skip_ws(p);
                    let k = parse_str(input, p)?;
                    skip_ws(p);
                    if *p >= bytes.len() || bytes[*p] != b':' {
                        return Err(format!("Expected ':' after key '{}'", k));
                    }
                    *p += 1;
                    let v = parse_val(input, p, skip_ws)?;
                    map.insert(k, v);
                    skip_ws(p);
                    if *p < bytes.len() && bytes[*p] == b',' {
                        *p += 1;
                    } else if *p < bytes.len() && bytes[*p] == b'}' {
                        *p += 1;
                        break;
                    } else {
                        return Err("Expected ',' or '}' in JSON object".to_string());
                    }
                }
                Ok(Json::Obj(map))
            }
            b'[' => {
                *p += 1;
                skip_ws(p);
                let mut arr = Vec::new();
                if *p < bytes.len() && bytes[*p] == b']' {
                    *p += 1;
                    return Ok(Json::Arr(arr));
                }
                loop {
                    let v = parse_val(input, p, skip_ws)?;
                    arr.push(v);
                    skip_ws(p);
                    if *p < bytes.len() && bytes[*p] == b',' {
                        *p += 1;
                    } else if *p < bytes.len() && bytes[*p] == b']' {
                        *p += 1;
                        break;
                    } else {
                        return Err("Expected ',' or ']' in JSON array".to_string());
                    }
                }
                Ok(Json::Arr(arr))
            }
            b't' if input[*p..].starts_with("true") => { *p += 4; Ok(Json::Bool(true)) }
            b'f' if input[*p..].starts_with("false") => { *p += 5; Ok(Json::Bool(false)) }
            b'n' if input[*p..].starts_with("null") => { *p += 4; Ok(Json::Null) }
            b'-' | b'0'..=b'9' => {
                let start = *p;
                if bytes[*p] == b'-' { *p += 1; }
                while *p < bytes.len() && bytes[*p].is_ascii_digit() { *p += 1; }
                let num = input[start..*p].parse::<i64>()
                    .map_err(|e| format!("Invalid JSON integer '{}': {}", &input[start..*p], e))?;
                Ok(Json::Int(num))
            }
            other => Err(format!("Unexpected byte '{}' in JSON at {}", other as char, *p)),
        }
    }
    let val = parse_val(input, &mut pos, &skip_ws)?;
    skip_ws(&mut pos);
    if pos != bytes.len() {
        return Err(format!("Trailing characters in JSON at byte {}", pos));
    }
    Ok(val)
}

fn push_escaped_str(s: &str, out: &mut String) {
    out.push('"');
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out.push('"');
}

fn write_json(val: &Json, out: &mut String, indent: Option<usize>) {
    match val {
        Json::Null => out.push_str("null"),
        Json::Bool(b) => out.push_str(if *b { "true" } else { "false" }),
        Json::Int(n) => out.push_str(&n.to_string()),
        Json::Str(s) => push_escaped_str(s, out),
        Json::Arr(items) => {
            if items.is_empty() {
                out.push_str("[]");
                return;
            }
            out.push('[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                if let Some(d) = indent {
                    out.push('\n');
                    for _ in 0..d + 2 {
                        out.push(' ');
                    }
                    write_json(item, out, Some(d + 2));
                } else {
                    write_json(item, out, None);
                }
            }
            if let Some(d) = indent {
                out.push('\n');
                for _ in 0..d {
                    out.push(' ');
                }
            }
            out.push(']');
        }
        Json::Obj(map) => {
            if map.is_empty() {
                out.push_str("{}");
                return;
            }
            out.push('{');
            for (i, (k, v)) in map.iter().enumerate() {
                if i > 0 {
                    out.push(',');
                }
                if let Some(d) = indent {
                    out.push('\n');
                    for _ in 0..d + 2 {
                        out.push(' ');
                    }
                }
                push_escaped_str(k, out);
                out.push(':');
                if indent.is_some() {
                    out.push(' ');
                }
                write_json(v, out, indent.map(|d| d + 2));
            }
            if let Some(d) = indent {
                out.push('\n');
                for _ in 0..d {
                    out.push(' ');
                }
            }
            out.push('}');
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_quoted_commas_newlines_and_bom() {
        let src = "\u{FEFF}id,quote,note\r\nR1,\"Hello, \"\"world\"\"\nline2\",ok\r\n";
        let rows = parse_csv(src).expect("valid csv");
        assert_eq!(rows.len(), 1);
        assert_eq!(rows[0]["id"], "R1");
        assert_eq!(rows[0]["quote"], "Hello, \"world\"\nline2");
        assert_eq!(rows[0]["note"], "ok");
    }

    #[test]
    fn rejects_unterminated_quote() {
        let err = parse_csv("a,b\n1,\"unclosed").unwrap_err();
        assert!(err.contains("Unterminated"));
    }

    #[test]
    fn escapes_json_strings_cleanly() {
        let j = Json::obj(vec![("q", Json::s("line1\n\"quote\"\\tab\t"))]);
        let compact = j.to_compact_string();
        assert_eq!(compact, r#"{"q":"line1\n\"quote\"\\tab\t"}"#);
    }
}
