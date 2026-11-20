//! `assim` mode's own step: after each window is scored, fold the
//! observation back into the ensemble. See the top-level module doc
//! comment in `main.rs` for what `assim` mode means; the loop that calls
//! this for every scored window lives in [`super::open::run`], since
//! `open`, `assim` and the forecast half of `evolve` all step through that
//! same loop and differ only in whether this ever fires.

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
/// `since` (`SMC_WEIGHT=growth`, E91): when given, the previous observation's
/// mask; members are then scored by [`growth_score`] against what burned
/// since it, not by the IoU of the whole burned map.
#[allow(clippy::too_many_arguments)]
pub(crate) fn maybe_assimilate(
    ens: &mut Ensemble,
    assim: bool,
    obs: &[bool],
    since: Option<&[bool]>,
    burnt: &[CellType; 2],
    obs_idx: usize,
    observed_len: usize,
    assim_every: usize,
    assim_until: usize,
) -> bool {
    let due = assim && assimilates(obs_idx, observed_len, assim_every, assim_until);
    if due {
        match since {
            Some(prev) => ens.assimilate_with(obs, burnt, |mask| growth_score(mask, obs, prev)),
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
    let (mut inter, mut union) = (0u64, 0u64);
    for ((&m, &o), _) in mask.iter().zip(obs).zip(prev).filter(|&(_, &p)| !p) {
        inter += u64::from(m && o);
        union += u64::from(m || o);
    }
    if union == 0 { 1.0 } else { inter as f64 / union as f64 }
}

/// Whether the observation at `obs_idx` (1 = the first scored one) is
/// assimilated in `assim` mode.
pub(crate) fn assimilates(obs_idx: usize, observed_len: usize, assim_every: usize, assim_until: usize) -> bool {
    obs_idx + 1 < observed_len && obs_idx.is_multiple_of(assim_every) && obs_idx <= assim_until
}

#[cfg(test)]
mod tests {
    use super::{assimilates, growth_score};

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
