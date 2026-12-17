use crate::csv_json::Json;
use std::env;
use std::fs;
use std::io::{BufRead, BufReader, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::thread;

#[derive(Clone, Debug, PartialEq)]
pub struct HttpResponse {
    pub status: u16,
    pub content_type: &'static str,
    pub body: Vec<u8>,
}

impl HttpResponse {
    pub fn ok(content_type: &'static str, body: Vec<u8>) -> Self {
        Self { status: 200, content_type, body }
    }

    pub fn text(status: u16, msg: &str) -> Self {
        Self {
            status,
            content_type: "text/plain; charset=utf-8",
            body: msg.as_bytes().to_vec(),
        }
    }
}

pub fn content_type_for(path: &Path) -> &'static str {
    match path.extension().and_then(|e| e.to_str()).unwrap_or("") {
        "html" => "text/html; charset=utf-8",
        "css" => "text/css; charset=utf-8",
        "js" | "mjs" => "application/javascript; charset=utf-8",
        "json" => "application/json; charset=utf-8",
        "geojson" => "application/geo+json; charset=utf-8",
        "svg" => "image/svg+xml",
        _ => "application/octet-stream",
    }
}

pub fn sanitize_rel_path(req_path: &str) -> Result<String, &'static str> {
    let clean = req_path.split('?').next().unwrap_or("");
    if clean.contains('\0') || clean.contains('\\') {
        return Err("Invalid character in path");
    }
    let trimmed = clean.trim_start_matches('/');
    if trimmed.is_empty() {
        return Ok("index.html".to_string());
    }
    for seg in trimmed.split('/') {
        if seg.is_empty() || seg == "." || seg == ".." {
            return Err("Path traversal or empty segment rejected");
        }
    }
    Ok(trimmed.to_string())
}

pub fn route_request(
    method: &str,
    raw_path: &str,
    web_dir: &Path,
    json_payload: &str,
    glossary_payload: &str,
) -> HttpResponse {
    if method != "GET" && method != "HEAD" {
        return HttpResponse::text(405, "Method Not Allowed");
    }
    let clean = raw_path.split('?').next().unwrap_or("/");
    if clean == "/api/health" {
        return HttpResponse::ok(
            "application/json; charset=utf-8",
            br#"{"status":"ok","service":"enclosure_salido"}"#.to_vec(),
        );
    }
    if clean == "/api/config" {
        let key = env::var("CARTO_BASEMAP_KEY")
            .or_else(|_| env::var("PUBLIC_CARTO_BASEMAP_KEY"))
            .unwrap_or_default();
        let cfg = Json::obj(vec![("carto_basemap_key", Json::s(&key))]).to_compact_string();
        return HttpResponse::ok("application/json; charset=utf-8", cfg.into_bytes());
    }
    if clean == "/api/enclosure" || clean == "/data/enclosure_data.json" {
        return HttpResponse::ok(
            "application/json; charset=utf-8",
            json_payload.as_bytes().to_vec(),
        );
    }
    if clean == "/api/glossary" || clean == "/data/wnt_salido_glossary.json" {
        return HttpResponse::ok(
            "application/json; charset=utf-8",
            glossary_payload.as_bytes().to_vec(),
        );
    }
    let rel = match sanitize_rel_path(clean) {
        Ok(r) => r,
        Err(msg) => return HttpResponse::text(400, msg),
    };
    let target = web_dir.join(&rel);
    match (target.canonicalize(), web_dir.canonicalize()) {
        (Ok(ct), Ok(cw)) if ct.starts_with(&cw) && ct.is_file() => match fs::read(&ct) {
            Ok(bytes) => HttpResponse::ok(content_type_for(&ct), bytes),
            Err(_) => HttpResponse::text(500, "Failed to read static asset"),
        },
        _ => HttpResponse::text(404, "Not Found"),
    }
}

fn handle_client(
    mut stream: TcpStream,
    web_dir: Arc<PathBuf>,
    json_payload: Arc<String>,
    glossary_payload: Arc<String>,
) {
    let Ok(cloned) = stream.try_clone() else {
        return;
    };
    let mut reader = BufReader::new(cloned);
    let mut request_line = String::new();
    if reader.read_line(&mut request_line).is_err() || request_line.is_empty() {
        return;
    }
    // Drain headers up to blank line
    let mut line = String::new();
    for _ in 0..64 {
        line.clear();
        if reader.read_line(&mut line).is_err() || line == "\r\n" || line == "\n" || line.is_empty() {
            break;
        }
    }

    let mut parts = request_line.split_whitespace();
    let method = parts.next().unwrap_or("");
    let path = parts.next().unwrap_or("/");
    let resp = route_request(method, path, &web_dir, &json_payload, &glossary_payload);

    let reason = match resp.status {
        200 => "OK",
        400 => "Bad Request",
        404 => "Not Found",
        405 => "Method Not Allowed",
        _ => "Internal Server Error",
    };
    let header = format!(
        "HTTP/1.1 {} {}\r\nContent-Type: {}\r\nContent-Length: {}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n",
        resp.status,
        reason,
        resp.content_type,
        resp.body.len()
    );
    let _ = stream.write_all(header.as_bytes());
    if method != "HEAD" {
        let _ = stream.write_all(&resp.body);
    }
    let _ = stream.flush();
}

pub fn serve(
    bind_addr: &str,
    web_dir: PathBuf,
    json_payload: String,
    glossary_payload: String,
) -> Result<(), String> {
    let listener = TcpListener::bind(bind_addr)
        .map_err(|e| format!("Failed to bind {}: {}", bind_addr, e))?;
    println!("enclosure_salido listening on http://{}/", bind_addr);
    let web_arc = Arc::new(web_dir);
    let json_arc = Arc::new(json_payload);
    let glossary_arc = Arc::new(glossary_payload);

    for stream in listener.incoming() {
        match stream {
            Ok(s) => {
                let w = Arc::clone(&web_arc);
                let j = Arc::clone(&json_arc);
                let g = Arc::clone(&glossary_arc);
                thread::spawn(move || handle_client(s, w, j, g));
            }
            Err(e) => eprintln!("accept error: {}", e),
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blocks_path_traversal_and_serves_api_routes() {
        let web = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("web");
        let payload = r#"{"schema_version":"enclosure_salido/1"}"#;
        let glossary = r#"{"dutch_wnt_entries":[],"non_wnt_german_and_technical_terms":[]}"#;

        let health = route_request("GET", "/api/health", &web, payload, glossary);
        assert_eq!(health.status, 200);
        assert!(String::from_utf8_lossy(&health.body).contains("enclosure_salido"));

        let api = route_request("GET", "/api/enclosure", &web, payload, glossary);
        assert_eq!(api.status, 200);
        assert_eq!(api.content_type, "application/json; charset=utf-8");

        let gl = route_request("GET", "/api/glossary", &web, payload, glossary);
        assert_eq!(gl.status, 200);
        assert_eq!(gl.content_type, "application/json; charset=utf-8");

        let trav = route_request("GET", "/../Cargo.toml", &web, payload, glossary);
        assert_eq!(trav.status, 400);

        let missing = route_request("GET", "/nonexistent.js", &web, payload, glossary);
        assert_eq!(missing.status, 404);

        assert_eq!(content_type_for(Path::new("atlas-route-geometry.mjs")), "application/javascript; charset=utf-8");
        assert_eq!(content_type_for(Path::new("banda_sapuluah_v1.geojson")), "application/geo+json; charset=utf-8");
    }
}
