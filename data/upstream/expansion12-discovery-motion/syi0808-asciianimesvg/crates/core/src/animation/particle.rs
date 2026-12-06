use crate::grid::Grid;
use super::morph::align_grids;

struct Particle {
    src_row: f64,
    src_col: f64,
    tgt_row: f64,
    tgt_col: f64,
    scatter_row: f64,
    scatter_col: f64,
    ch: char,
    fades_out: bool,  // true if this particle has no target (disappears)
    fades_in: bool,   // true if this particle has no source (appears)
}

fn hash_noise(a: usize, b: usize, seed: usize) -> f64 {
    let h = a.wrapping_mul(374761393)
        .wrapping_add(b.wrapping_mul(668265263))
        .wrapping_add(seed.wrapping_mul(982451653));
    let h = (h ^ (h >> 13)).wrapping_mul(1274126177);
    let h = h ^ (h >> 16);
    (h % 10000) as f64 / 10000.0
}

pub fn generate_frames(source: &Grid, target: &Grid, frame_count: usize) -> Vec<Grid> {
    let (src, tgt) = align_grids(source, target);
    let height = src.height();
    let width = src.width();

    // Extract non-space cells
    let mut src_cells: Vec<(usize, usize, char)> = Vec::new();
    let mut tgt_cells: Vec<(usize, usize, char)> = Vec::new();

    for r in 0..height {
        for c in 0..width {
            if src.get(r, c) != ' ' {
                src_cells.push((r, c, src.get(r, c)));
            }
            if tgt.get(r, c) != ' ' {
                tgt_cells.push((r, c, tgt.get(r, c)));
            }
        }
    }

    // Greedy nearest-neighbor matching
    let mut particles = Vec::new();
    let mut tgt_used = vec![false; tgt_cells.len()];

    for (si, &(sr, sc, sch)) in src_cells.iter().enumerate() {
        // Find nearest unused target cell
        let mut best_idx = None;
        let mut best_dist = f64::MAX;
        for (ti, &(tr, tc, _)) in tgt_cells.iter().enumerate() {
            if tgt_used[ti] { continue; }
            let dist = ((sr as f64 - tr as f64).powi(2) + (sc as f64 - tc as f64).powi(2)).sqrt();
            if dist < best_dist {
                best_dist = dist;
                best_idx = Some(ti);
            }
        }

        // Generate scatter position (random within grid bounds with some overshoot)
        let scatter_row = hash_noise(sr, sc, si) * (height as f64 + 4.0) - 2.0;
        let scatter_col = hash_noise(sc, sr, si + 1000) * (width as f64 + 8.0) - 4.0;

        if let Some(ti) = best_idx {
            tgt_used[ti] = true;
            let (tr, tc, tch) = tgt_cells[ti];
            particles.push(Particle {
                src_row: sr as f64, src_col: sc as f64,
                tgt_row: tr as f64, tgt_col: tc as f64,
                scatter_row, scatter_col,
                ch: tch, // use target char
                fades_out: false, fades_in: false,
            });
        } else {
            // No target match — this particle fades out
            particles.push(Particle {
                src_row: sr as f64, src_col: sc as f64,
                tgt_row: scatter_row, tgt_col: scatter_col,
                scatter_row, scatter_col,
                ch: sch,
                fades_out: true, fades_in: false,
            });
        }
    }

    // Unmatched target cells — particles that fade in
    for (ti, &(tr, tc, tch)) in tgt_cells.iter().enumerate() {
        if tgt_used[ti] { continue; }
        let scatter_row = hash_noise(tr, tc, ti + 2000) * (height as f64 + 4.0) - 2.0;
        let scatter_col = hash_noise(tc, tr, ti + 3000) * (width as f64 + 8.0) - 4.0;
        particles.push(Particle {
            src_row: scatter_row, src_col: scatter_col,
            tgt_row: tr as f64, tgt_col: tc as f64,
            scatter_row, scatter_col,
            ch: tch,
            fades_out: false, fades_in: true,
        });
    }

    // Generate frames
    let mut frames = Vec::with_capacity(frame_count);
    let phase1_end = 0.3;
    let phase2_end = 0.7;

    for f in 0..frame_count {
        let t = f as f64 / (frame_count - 1).max(1) as f64;
        let mut frame = Grid::new(height, width);

        for (pi, p) in particles.iter().enumerate() {
            // Skip faded-out particles in late frames
            if p.fades_out && t > 0.7 { continue; }
            // Skip faded-in particles in early frames
            if p.fades_in && t < 0.3 { continue; }

            let (row, col) = if t <= phase1_end {
                // Phase 1: source → scatter
                let pt = t / phase1_end;
                let pt = ease_in_out(pt);
                (
                    p.src_row + (p.scatter_row - p.src_row) * pt,
                    p.src_col + (p.scatter_col - p.src_col) * pt,
                )
            } else if t <= phase2_end {
                // Phase 2: hover at scatter with jitter
                let jitter_r = hash_noise(pi, f, 5000) * 2.0 - 1.0;
                let jitter_c = hash_noise(f, pi, 6000) * 2.0 - 1.0;
                (p.scatter_row + jitter_r, p.scatter_col + jitter_c)
            } else {
                // Phase 3: scatter → target
                let pt = (t - phase2_end) / (1.0 - phase2_end);
                let pt = ease_in_out(pt);
                (
                    p.scatter_row + (p.tgt_row - p.scatter_row) * pt,
                    p.scatter_col + (p.tgt_col - p.scatter_col) * pt,
                )
            };

            // Place character at rounded position if within bounds
            let r = row.round() as isize;
            let c = col.round() as isize;
            if r >= 0 && r < height as isize && c >= 0 && c < width as isize {
                frame.set(r as usize, c as usize, p.ch);
            }
        }

        frames.push(frame);
    }

    frames
}

fn ease_in_out(t: f64) -> f64 {
    if t < 0.5 {
        2.0 * t * t
    } else {
        1.0 - (-2.0 * t + 2.0).powi(2) / 2.0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn frame_count_matches() {
        let src = Grid::from_lines(&["@@@@"]);
        let tgt = Grid::from_lines(&["@@@@"]);
        let frames = generate_frames(&src, &tgt, 30);
        assert_eq!(frames.len(), 30);
    }

    #[test]
    fn first_frame_matches_source() {
        let src = Grid::from_lines(&["AB"]);
        let tgt = Grid::from_lines(&["CD"]);
        let frames = generate_frames(&src, &tgt, 30);
        // First frame should have characters at source positions
        assert_ne!(frames[0].get(0, 0), ' ');
        assert_ne!(frames[0].get(0, 1), ' ');
    }

    #[test]
    fn last_frame_matches_target() {
        let src = Grid::from_lines(&["AB"]);
        let tgt = Grid::from_lines(&["CD"]);
        let frames = generate_frames(&src, &tgt, 30);
        let last = frames.last().unwrap();
        assert_eq!(last.get(0, 0), 'C');
        assert_eq!(last.get(0, 1), 'D');
    }

    #[test]
    fn middle_frames_are_scattered() {
        let src = Grid::from_lines(&["AAAA", "AAAA"]);
        let tgt = Grid::from_lines(&["BBBB", "BBBB"]);
        let frames = generate_frames(&src, &tgt, 30);
        // Middle frame (frame 15) should differ from both source and target
        let mid = &frames[15];
        let mid_text: String = mid.rows().collect::<Vec<_>>().join("");
        let src_text = "AAAAAAAA";
        let tgt_text = "BBBBBBBB";
        assert_ne!(mid_text, src_text);
        assert_ne!(mid_text, tgt_text);
    }

    #[test]
    fn handles_different_cell_counts() {
        let src = Grid::from_lines(&["@@"]);       // 2 cells
        let tgt = Grid::from_lines(&["@@@@@@"]);   // 6 cells
        let frames = generate_frames(&src, &tgt, 30);
        assert_eq!(frames.len(), 30);
        // Last frame should have all target cells
        let last = frames.last().unwrap();
        assert_eq!(last.row(0), "@@@@@@");
    }

    #[test]
    fn empty_source_works() {
        let src = Grid::from_lines(&["  "]);
        let tgt = Grid::from_lines(&["AB"]);
        let frames = generate_frames(&src, &tgt, 20);
        assert_eq!(frames.len(), 20);
        let last = frames.last().unwrap();
        assert_eq!(last.get(0, 0), 'A');
    }
}
