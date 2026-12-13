"""Explicit, verified R2c input routing; no fallback to obsolete conformal CSVs."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
CORRECTED={
 'confirm/P2_conformal.csv','confirm/S1_calib_efficiency.csv','confirm/S2_variety_aware.csv',
 'sens/S91_calibration_sensitivity.csv','revision/version_operating_points.csv',
 'revision/english_contrasts.csv','revision/equal_budget.csv','revision/multiplicity.csv',
 'final_audit/own_coverage_diagnostic.csv','validity/L1_ifm_filter.csv',
 'validity/L2_fidelity.csv','validity/L4_aradice.csv','audit_recomputed/sensitivity_recomputed.csv'}
def result_path(rel,historical_base=None):
    if rel not in CORRECTED:
        return (historical_base or ROOT/'results')/rel
    folder=ROOT/'results/round2c';manifest=folder/'VERIFIED_OUTPUTS.json'
    if not manifest.exists():raise RuntimeError('Corrected results have not passed verification: '+rel)
    record=json.loads(manifest.read_text());p=folder/rel
    if not record.get('all_passed') or not p.is_file():raise RuntimeError('Incomplete correction: '+rel)
    expected=record['files'].get(rel)
    if not expected or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:
        raise RuntimeError('Corrected input differs from verified output: '+rel)
    return p
