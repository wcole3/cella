//! `assim` mode's own step: after each window is scored, fold the
//! observation back into the ensemble. See the top-level module doc
//! comment in `main.rs` for what `assim` mode means; the loop that calls
//! this for every scored window lives in [`super::open::run`], since
//! `open`, `assim` and the forecast half of `evolve` all step through that
//! same loop and differ only in whether this ever fires.

use crate::knobs::Weight;
use cella_lib::{CellType, Ensemble};

/// After a window is scored, resample/mutate/admit immigrants into the
/// next generation from the just-seen observation via
/// [`Ensemble::assimilate`] — a no-op unless `assim` is `true` (i.e.
/// `mode == "assim"`), so `open` and the post-fit half of `evolve` step
/// through [`super::open::run`]'s loop without ever calling it. Returns
/// whether the observation was assimilated.
///
/// The `obs_idx + 1 < observed_len` guard skips the very last scored
/// window: there is nothing left to forecast from an assimilation at that
/// point, so it is skipped (the run is about to end). `assim_every`
/// (`SMC_ASSIM_EVERY`) thins how often assimilation happens among the
/// remaining windows, and `assim_until` (`SMC_ASSIM_UNTIL`) stops it after
/// that observation: the ensemble then runs on as it is.
///
/// `since` (`SMC_WEIGHT=growth|amount`, E91, E92): when given, the previous
/// observation's mask and the score to use against what burned since it
/// ([`member_score`]), in place of the IoU of the whole burned map.
#[allow(clippy::too_many_arguments)]
pub(crate) fn maybe_assimilate(
    ens: &mut Ensemble,
    assim: bool,
    obs: &[bool],
    since: Option<(&[bool], Weight)>,
    burnt: &[CellType; 2],
    obs_idx: usize,
    observed_len: usize,
    assim_every: usize,
    assim_until: usize,
) -> bool {
    let due = assim && assimilates(obs_idx, observed_len, assim_every, assim_until);
    if due {
        match since {
            Some((prev, weight)) => ens.assimilate_with(obs, burnt, |mask| member_score(weight, mask, obs, prev)),
            None => ens.assimilate(obs, burnt),
        }
        .expect("observation matches the grid");
    }
    due
}

/// How well a member matched what burned since the last observation: the
/// IoU of (its burned cells outside `prev`) with (the observed burned cells
/// outside `prev`). A member that adds nothing when nothing was observed to
/// burn scores 1; one that adds fire then scores 0. Unlike the IoU of the
/// whole map, which a large old fire dominates, this moves in step with how
/// much new fire the member made.
pub(crate) fn growth_score(mask: &[bool], obs: &[bool], prev: &[bool]) -> f64 {
    let (inter, union, _, _) = growth_counts(mask, obs, prev);
    if union == 0 { 1.0 } else { inter as f64 / union as f64 }
}

/// How close a member's *amount* of new fire is to the observed amount,
/// wherever it put it: minus |ln((its cells + 1) / (observed cells + 1))|,
/// over the cells outside `prev`. Zero when the counts agree; a factor of
/// two either way costs 0.69. E91 found that an overlap score on new fire
/// rewards burning everywhere (a member that covers the lot overlaps best);
/// this one cannot be raised by burning more than was observed. Where each
/// member puts its fire is left to the model's own randomness, so the
/// members become draws of the right size, and their spread a probability.
pub(crate) fn amount_score(mask: &[bool], obs: &[bool], prev: &[bool]) -> f64 {
    let (_, _, mine, observed) = growth_counts(mask, obs, prev);
    -((mine as f64 + 1.0) / (observed as f64 + 1.0)).ln().abs()
}

/// The score `weight` gives a member (`Overlap` is the library's own and is
/// not asked for here, but is answered the same way for the report).
pub(crate) fn member_score(weight: Weight, mask: &[bool], obs: &[bool], prev: &[bool]) -> f64 {
    match weight {
        Weight::Overlap => cella_lib::explore::metrics::iou(mask, obs),
        Weight::Growth => growth_score(mask, obs, prev),
        Weight::Amount => amount_score(mask, obs, prev),
    }
}

/// Outside `prev`: cells both have, cells either has, the member's, the observation's.
fn growth_counts(mask: &[bool], obs: &[bool], prev: &[bool]) -> (u64, u64, u64, u64) {
    let (mut inter, mut union, mut mine, mut observed) = (0u64, 0u64, 0u64, 0u64);
    for ((&m, &o), _) in mask.iter().zip(obs).zip(prev).filter(|&(_, &p)| !p) {
        inter += u64::from(m && o);
        union += u64::from(m || o);
        mine += u64::from(m);
        observed += u64::from(o);
    }
    (inter, union, mine, observed)
}

/// Whether the observation at `obs_idx` (1 = the first scored one) is
/// assimilated in `assim` mode.
pub(crate) fn assimilates(obs_idx: usize, observed_len: usize, assim_every: usize, assim_until: usize) -> bool {
    obs_idx + 1 < observed_len && obs_idx.is_multiple_of(assim_every) && obs_idx <= assim_until
}

#[cfg(test)]
mod tests {
    use super::{amount_score, assimilates, growth_score, member_score};
    use crate::knobs::Weight;

    #[test]
    fn the_amount_score_counts_new_fire_and_ignores_where() {
        let prev = [true, true, false, false, false, false];
        let obs = [true, true, true, true, false, false];
        // Two new cells observed. Two anywhere: 0. Four: ln(5/3). None: ln(3).
        assert_eq!(amount_score(&[true, true, false, false, true, true], &obs, &prev), 0.0);
        assert_eq!(amount_score(&obs, &obs, &prev), 0.0);
        let over = amount_score(&[true; 6], &obs, &prev);
        assert!((over + (5.0f64 / 3.0).ln()).abs() < 1e-12);
        let under = amount_score(&prev, &obs, &prev);
        assert!((under + 3.0f64.ln()).abs() < 1e-12);
        // Unlike the overlap of new fire, it cannot be raised by burning the lot.
        assert!(over < 0.0 && growth_score(&[true; 6], &obs, &prev) > growth_score(&prev, &obs, &prev));
        // A quiet day: adding nothing is right.
        assert_eq!(amount_score(&prev, &prev, &prev), 0.0);
        assert!(amount_score(&[true, true, true, false, false, false], &prev, &prev) < 0.0);
        assert_eq!(member_score(Weight::Amount, &obs, &obs, &prev), 0.0);
        assert_eq!(member_score(Weight::Growth, &obs, &obs, &prev), 1.0);
        assert_eq!(member_score(Weight::Overlap, &obs, &obs, &prev), 1.0);
    }

    #[test]
    fn the_growth_score_sees_only_new_fire() {
        let prev = [true, true, false, false, false, false];
        let obs = [true, true, true, true, false, false];
        // Exactly the new cells: 1. Twice the growth: a half. None: 0.
        assert_eq!(growth_score(&[true, true, true, true, false, false], &obs, &prev), 1.0);
        assert_eq!(growth_score(&[true, true, true, true, true, true], &obs, &prev), 0.5);
        assert_eq!(growth_score(&[true, true, false, false, false, false], &obs, &prev), 0.0);
        // What a member has or lacks inside the old perimeter does not count.
        assert_eq!(growth_score(&[false, false, true, true, false, false], &obs, &prev), 1.0);
        // A quiet day: adding nothing is right, adding anything is wrong.
        assert_eq!(growth_score(&prev, &prev, &prev), 1.0);
        assert_eq!(growth_score(&[true, true, true, false, false, false], &prev, &prev), 0.0);
    }

    #[test]
    fn every_observation_but_the_last_is_assimilated_by_default() {
        let fired: Vec<usize> = (1..6).filter(|&k| assimilates(k, 6, 1, usize::MAX)).collect();
        assert_eq!(fired, [1, 2, 3, 4]);
    }

    #[test]
    fn assimilation_can_be_thinned_and_stopped() {
        let every_2: Vec<usize> = (1..9).filter(|&k| assimilates(k, 9, 2, usize::MAX)).collect();
        assert_eq!(every_2, [2, 4, 6]);
        let until_3: Vec<usize> = (1..9).filter(|&k| assimilates(k, 9, 1, 3)).collect();
        assert_eq!(until_3, [1, 2, 3]);
    }
}
