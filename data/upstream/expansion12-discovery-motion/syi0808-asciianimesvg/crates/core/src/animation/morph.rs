use crate::grid::Grid;

// Density ramp for fade-in/fade-out transitions (space ↔ content)
pub const DENSITY_RAMP: &[char] = &[' ', '.', ':', ';', '+', '=', 'x', 'X', '$', '@'];

pub fn char_density(ch: char) -> usize {
    DENSITY_RAMP.iter().position(|&c| c == ch).unwrap_or(
        if ch == ' ' { 0 } else { 9 }
    )
}

pub fn align_grids(source: &Grid, target: &Grid) -> (Grid, Grid) {
    let max_w = source.width().max(target.width());
    let max_h = source.height().max(target.height());

    let pad_grid = |grid: &Grid| -> Grid {
        let mut padded = Grid::new(max_h, max_w);
        let row_offset = (max_h - grid.height()) / 2;
        let col_offset = (max_w - grid.width()) / 2;
        for r in 0..grid.height() {
            for c in 0..grid.width() {
                padded.set(r + row_offset, c + col_offset, grid.get(r, c));
            }
        }
        padded
    };

    (pad_grid(source), pad_grid(target))
}

/// Generate morph frames using a smarter approach:
/// - Both have content: crossfade (show source char early, target char late)
/// - Only source has content: fade out via density ramp
/// - Only target has content: fade in via density ramp
/// - Both empty: stay empty
pub fn generate_frames(source: &Grid, target: &Grid, frame_count: usize) -> Vec<Grid> {
    let (src, tgt) = align_grids(source, target);
    let height = src.height();
    let width = src.width();
    let mut frames = Vec::with_capacity(frame_count);

    for f in 0..frame_count {
        let t = f as f64 / (frame_count - 1).max(1) as f64;
        let mut frame = Grid::new(height, width);

        for r in 0..height {
            for c in 0..width {
                let s = src.get(r, c);
                let d = tgt.get(r, c);
                let ch = morph_cell(s, d, t);
                frame.set(r, c, ch);
            }
        }

        frames.push(frame);
    }

    frames
}

/// Morph a single cell from source to target at time t (0.0 to 1.0).
fn morph_cell(src: char, tgt: char, t: f64) -> char {
    let src_is_space = src == ' ';
    let tgt_is_space = tgt == ' ';

    match (src_is_space, tgt_is_space) {
        // Both empty — stay empty
        (true, true) => ' ',

        // Source has content, target is empty — fade out using density ramp
        (false, true) => {
            let density = char_density(src) as f64 * (1.0 - t);
            let idx = density.round() as usize;
            DENSITY_RAMP[idx.min(DENSITY_RAMP.len() - 1)]
        }

        // Source is empty, target has content — fade in using density ramp
        (true, false) => {
            let target_density = char_density(tgt) as f64;
            let density = target_density * t;
            let idx = density.round() as usize;
            let ramp_char = DENSITY_RAMP[idx.min(DENSITY_RAMP.len() - 1)];
            // At the very end, snap to the actual target character
            if t >= 0.95 { tgt } else { ramp_char }
        }

        // Both have content — crossfade: show source first half, target second half
        (false, false) => {
            if src == tgt {
                src // Same character, no change needed
            } else if t < 0.4 {
                src // Show source character
            } else if t > 0.6 {
                tgt // Show target character
            } else {
                // Transition zone: use a mid-density character briefly
                let mid = (char_density(src) as f64 + char_density(tgt) as f64) / 2.0;
                let idx = mid.round() as usize;
                DENSITY_RAMP[idx.min(DENSITY_RAMP.len() - 1)]
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn density_ramp_space_is_zero() {
        assert_eq!(char_density(' '), 0);
    }

    #[test]
    fn density_ramp_at_sign_is_nine() {
        assert_eq!(char_density('@'), 9);
    }

    #[test]
    fn density_unknown_char_is_max() {
        assert_eq!(char_density('#'), 9);
    }

    #[test]
    fn align_grids_pads_to_same_size() {
        let a = Grid::from_lines(&["ab", "cd"]);
        let b = Grid::from_lines(&["x"]);
        let (aligned_a, aligned_b) = align_grids(&a, &b);
        assert_eq!(aligned_a.width(), aligned_b.width());
        assert_eq!(aligned_a.height(), aligned_b.height());
    }

    #[test]
    fn morph_frame_count_matches() {
        let source = Grid::from_lines(&["@@"]);
        let target = Grid::from_lines(&["  "]);
        let frames = generate_frames(&source, &target, 10);
        assert_eq!(frames.len(), 10);
    }

    #[test]
    fn morph_first_frame_matches_source() {
        let source = Grid::from_lines(&["@@"]);
        let target = Grid::from_lines(&["  "]);
        let frames = generate_frames(&source, &target, 10);
        assert_eq!(frames[0].row(0), "@@");
    }

    #[test]
    fn morph_last_frame_matches_target() {
        let source = Grid::from_lines(&["@@"]);
        let target = Grid::from_lines(&["  "]);
        let frames = generate_frames(&source, &target, 10);
        assert_eq!(frames[9].row(0), "  ");
    }

    #[test]
    fn morph_preserves_original_chars_early() {
        // FIGlet-style chars should be preserved in early frames
        let source = Grid::from_lines(&["|/"]);
        let target = Grid::from_lines(&["\\_"]);
        let frames = generate_frames(&source, &target, 10);
        // Frame 0 should show source chars
        assert_eq!(frames[0].get(0, 0), '|');
        assert_eq!(frames[0].get(0, 1), '/');
        // Last frame should show target chars
        assert_eq!(frames[9].get(0, 0), '\\');
        assert_eq!(frames[9].get(0, 1), '_');
    }

    #[test]
    fn morph_intermediate_uses_density_ramp_for_fadeout() {
        let source = Grid::from_lines(&["@"]);
        let target = Grid::from_lines(&[" "]);
        let frames = generate_frames(&source, &target, 10);
        let mid_char = frames[5].get(0, 0);
        assert_ne!(mid_char, '@');
        assert_ne!(mid_char, ' ');
        assert!(DENSITY_RAMP.contains(&mid_char));
    }
}
