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
#[allow(clippy::too_many_arguments)]
pub(crate) fn maybe_assimilate(
    ens: &mut Ensemble,
    assim: bool,
    obs: &[bool],
    burnt: &[CellType; 2],
    obs_idx: usize,
    observed_len: usize,
    assim_every: usize,
    assim_until: usize,
) -> bool {
    let due = assim && assimilates(obs_idx, observed_len, assim_every, assim_until);
    if due {
        ens.assimilate(obs, burnt)
            .expect("observation matches the grid");
    }
    due
}

/// Whether the observation at `obs_idx` (1 = the first scored one) is
/// assimilated in `assim` mode.
pub(crate) fn assimilates(obs_idx: usize, observed_len: usize, assim_every: usize, assim_until: usize) -> bool {
    obs_idx + 1 < observed_len && obs_idx.is_multiple_of(assim_every) && obs_idx <= assim_until
}

#[cfg(test)]
mod tests {
    use super::assimilates;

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
