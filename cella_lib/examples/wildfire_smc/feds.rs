//! Where the satellite saw active fire (validation E70, ticket DS-011).
//!
//! `feds.json` beside a scenario holds the FEDS fire-tracking product on
//! the scenario's grid (`validation/scripts/fetch_feds.py`,
//! `validation/FORMATS.md`): for each 12-hourly satellite pass, the cells
//! with a newly detected fire pixel and the cells the product's active
//! fire line passes through. Its times are the real UTC of the passes,
//! which the truth's are not (E67), so every lookup here is in real hours
//! since `t0` and the caller adds the truth's lag.

use std::path::Path;

use serde::Deserialize;

use crate::load;

#[derive(Deserialize)]
struct Step {
    index: usize,
    hours: f64,
}

#[derive(Deserialize)]
struct CellsAt {
    step: usize,
    cells: Vec<usize>,
}

/// Which of the product's two layers to read.
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) enum Layer {
    /// The cell under each newly detected fire pixel (375 m pixels).
    NewPixels,
    /// The cells the active fire line passes through. The line lies on the
    /// product's own perimeter (a 1 km alpha hull, buffered), not on the
    /// truth's edge.
    FireLine,
}

#[derive(Deserialize)]
pub(crate) struct Feds {
    /// The t0 its hours count from, as the file states it.
    #[serde(default)]
    t0_utc: Option<String>,
    steps: Vec<Step>,
    fireline_steps: Vec<CellsAt>,
    newfirepix: Vec<CellsAt>,
}

impl Feds {
    /// Read `dir/feds.json`; `None` if the scenario has none.
    pub(crate) fn load(dir: &Path) -> Option<Feds> {
        let path = dir.join("feds.json");
        path.exists().then(|| load(&path))
    }

    /// The t0 the file says its hours count from, if it says.
    pub(crate) fn t0_utc(&self) -> Option<&str> {
        self.t0_utc.as_deref()
    }

    /// The cells of an `n`-cell grid where `layer` has something at a pass
    /// whose real time is in `(from, to]` hours since `t0`.
    pub(crate) fn cells(&self, layer: Layer, from: f64, to: f64, n: usize) -> Vec<bool> {
        let mut out = vec![false; n];
        let rows = match layer {
            Layer::NewPixels => &self.newfirepix,
            Layer::FireLine => &self.fireline_steps,
        };
        for row in rows {
            let hours = self.steps.iter().find(|s| s.index == row.step).map(|s| s.hours);
            if hours.is_some_and(|h| h > from && h <= to) {
                for &i in row.cells.iter().filter(|&&i| i < n) {
                    out[i] = true;
                }
            }
        }
        out
    }
}

#[cfg(test)]
pub(crate) fn test_feds(steps: &[(usize, f64)], pixels: &[(usize, &[usize])], line: &[(usize, &[usize])]) -> Feds {
    let rows = |src: &[(usize, &[usize])]| {
        src.iter()
            .map(|&(step, cells)| CellsAt {
                step,
                cells: cells.to_vec(),
            })
            .collect()
    };
    Feds {
        t0_utc: None,
        steps: steps.iter().map(|&(index, hours)| Step { index, hours }).collect(),
        fireline_steps: rows(line),
        newfirepix: rows(pixels),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Passes at 10, 21 and 34 h. A window takes the passes after its
    /// start up to and including its end, from the layer asked for.
    #[test]
    fn cells_are_read_by_the_real_time_of_the_pass() {
        let feds = test_feds(
            &[(0, 10.0), (1, 21.0), (2, 34.0)],
            &[(0, &[1]), (1, &[2]), (2, &[3, 99])],
            &[(2, &[7])],
        );
        let on = |m: Vec<bool>| -> Vec<usize> { (0..m.len()).filter(|&i| m[i]).collect() };
        // After 10 h, up to and including 34 h; cell 99 is off the grid.
        assert_eq!(on(feds.cells(Layer::NewPixels, 10.0, 34.0, 10)), [2, 3]);
        assert_eq!(on(feds.cells(Layer::NewPixels, 28.0, 37.0, 10)), [3], "the last pass only");
        assert_eq!(on(feds.cells(Layer::FireLine, 0.0, 37.0, 10)), [7]);
        assert!(on(feds.cells(Layer::NewPixels, 34.0, 60.0, 10)).is_empty(), "nothing after the last pass");
    }
}
