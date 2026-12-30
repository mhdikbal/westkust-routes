//! Tata letak 3D berstrata non-linier & spiral anti-tabrakan deterministik.
use std::collections::HashMap;

pub fn year_to_y(year: i32) -> f64 {
    let y = year.clamp(1600, 1799) as f64;
    if y <= 1664.0 {
        ((y - 1600.0) / 64.0) * 18.0
    } else if y <= 1704.0 {
        18.0 + ((y - 1664.0) / 40.0) * 44.0
    } else if y <= 1764.0 {
        62.0 + ((y - 1704.0) / 60.0) * 56.0
    } else {
        118.0 + ((y - 1764.0) / 35.0) * 30.0
    }
}

pub fn spiral_offset(index_in_cell: usize) -> (f64, f64) {
    if index_in_cell == 0 {
        return (0.0, 0.0);
    }
    let golden = 2.399963229728653_f64;
    let r = (0.85 * (index_in_cell as f64).sqrt()).min(3.6);
    let ang = (index_in_cell as f64) * golden;
    ((r * ang.cos() * 100.0).round() / 100.0, (r * ang.sin() * 100.0).round() / 100.0)
}

pub struct CellCounter {
    counts: HashMap<(String, i32), usize>,
}

impl CellCounter {
    pub fn new() -> Self {
        Self { counts: HashMap::new() }
    }
    pub fn next_offset(&mut self, polity_id: &str, year: i32) -> (f64, f64) {
        let key = (polity_id.to_string(), year);
        let idx = *self.counts.get(&key).unwrap_or(&0);
        self.counts.insert(key, idx + 1);
        spiral_offset(idx)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn year_to_y_is_strictly_increasing() {
        let mut prev = -1.0;
        for yr in 1600..=1799 {
            let cur = year_to_y(yr);
            assert!(cur > prev, "non-increasing at {yr}: {cur} <= {prev}");
            prev = cur;
        }
        assert!((year_to_y(1799) - 148.0).abs() < 0.01);
    }
}
