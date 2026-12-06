"""Compare a proposed synthetic policy with the current baseline."""
from src.sourcing.cohort import run_cohort

def compare_policy(proposed_foir: float, count: int = 1000, seed: int = 20261206):
    if not .25 <= proposed_foir <= .8:
        raise ValueError('FOIR threshold must be between 0.25 and 0.80')
    base=run_cohort(count,seed,.55); candidate=run_cohort(count,seed,proposed_foir)
    before=base['funnel']['auto_prequalified']; after=candidate['funnel']['auto_prequalified']
    return {'baseline_foir':.55,'proposed_foir':proposed_foir,'population':count,'baseline_prequalified':before,
            'candidate_prequalified':after,'difference':after-before,
            'change_percentage_points':round((after-before)/count*100,2),
            'baseline_integrity_flags':base['integrity_flagged'],'candidate_integrity_flags':candidate['integrity_flagged'],
            'status':'simulation_only','caution':'Same synthetic profiles in both scenarios; prequalification changes are not conversion lift or repayment outcomes. No production policy was changed.'}
