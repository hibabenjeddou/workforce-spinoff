# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/db_schema.py
'''
for each dtype category (string, integer, etc), cast variables to the appropriate size

schema is also the databank's schema for the build: utilities imports it. Run as a script, this casts
the databank to it; imported, it only defines it.
'''
import os
if __name__ == "__main__":  # only when casting: an import must not cap the build's threads
    os.environ['POLARS_MAX_THREADS'] = os.environ.get("OMP_NUM_THREADS", "1")
import polars as pl
from polars import Boolean, Float64, Int64, Schema, String, UInt8, UInt16, UInt32, UInt64
from pathlib import Path

DATABANK_OLD_ROOT = Path("")
DATABANK_ROOT = Path("")


YEARS = [*range(1969, 1995, 5), 1995, *range(1998, 2025)]


schema = Schema([('pik', String),
        ('yr', UInt16),
        ('dobcc', UInt8),
        ('dobyy', UInt8),
        ('dobmm', UInt8),
        ('dobdd', UInt8),
        ('dodcc', UInt8),
        ('dodyy', UInt8),
        ('dodmm', UInt8),
        ('doddd', UInt8),
        ('gender', String),
        ('citizen', String),
        ('alien', UInt8),
        ('pobfin', Boolean),
        ('pobst', String),
        ('pobcity', String),
        ('race1_2000', String),
        ('race2_2000', String),
        ('hisp_2000', String),
        ('race_edit_2000', UInt8),
        ('hisp_edit_2000', UInt8),
        ('race1_2010', String),
        ('race2_2010', String),
        ('hisp_2010', String),
        ('race_edit_2010', UInt8),
        ('hisp_edit_2010', Boolean),
        ('race1_acs', String),
        ('race2_acs', String),
        ('hisp_acs', String),
        ('race_edit_acs', UInt8),
        ('hisp_edit_acs', UInt8),
        ('race_acs_yr', UInt16),
        ('dobcc_spouse', UInt8),
        ('dobyy_spouse', UInt8),
        ('dobmm_spouse', UInt8),
        ('dobdd_spouse', UInt8),
        ('dodcc_spouse', UInt8),
        ('dodyy_spouse', UInt8),
        ('dodmm_spouse', UInt8),
        ('doddd_spouse', UInt8),
        ('gender_spouse', String),
        ('citizen_spouse', String),
        ('alien_spouse', UInt8),
        ('pobfin_spouse', Boolean),
        ('pobst_spouse', String),
        ('pobcity_spouse', String),
        ('pik_p', String),
        ('pik_s', String),
        ('pik_spouse', String),
        ('claimer_pik_p', String),
        ('claimer_pik_s', String),
        ('dep_switch', Boolean),
        ('fil_stat', UInt8),
        ('irtf_mafid', String),
        ('irtf_zip5', String),
        ('irtf_zip_plus4', String),
        ('irtf_state', String),
        ('irtf_county', String),
        ('irtf_block', String),
        ('irtf_tract', String),
        ('children_home', UInt8),
        ('children_away', UInt8),
        ('children_9', UInt8),
        ('children_eic', UInt8),
        ('children_eitc', UInt8),
        ('adjgross', Int64),
        ('wage_sal', UInt32),
        ('soc_sec', UInt64),
        ('epftloss', Float64),
        ('txdivamt', Float64),
        ('txexint', UInt64),
        ('txintamt', Float64),
        ('schd_a', Boolean),
        ('schd_c', Boolean),
        ('schd_d', Boolean),
        ('schd_e', Boolean),
        ('schd_f', Boolean),
        ('schd_se', Boolean),
        ('irmf_mafid', String),
        ('irmf_zip5', String),
        ('irmf_zip_plus4', String),
        ('irmf_state', String),
        ('irmf_county', String),
        ('irmf_block', String),
        ('irmf_tract', String),
        ('irmf_multi_adrs', Boolean),
        ('irmf_mafid_spouse', String),
        ('irmf_zip5_spouse', String),
        ('irmf_zip_plus4_spouse', String),
        ('irmf_state_spouse', String),
        ('irmf_county_spouse', String),
        ('irmf_block_spouse', String),
        ('irmf_tract_spouse', String),
        ('wages', UInt64),
        ('w2_form_count', UInt16),
        ('wages_max', UInt64),
        ('wages_spouse', UInt32),
        ('w2_form_count_spouse', UInt16),
        ('wages_max_spouse', UInt32),
        ('payer_tin_w2_max', String),
        ('fica_wages', UInt32),
        ('dfrd_cmp', UInt32),
        ('flag_1099_misc', Boolean),
        ('flag_1099_r', Boolean),
        ('flag_1099_s', Boolean),
        ('flag_1099_g', Boolean),
        ('flag_w2', Boolean),
        ('flag_1099_ssa', Boolean),
        ('flag_1099_int', Boolean),
        ('flag_1099_div', Boolean),
        ('flag_1098', Boolean),
        ('adjgross_spouse', Int64),
        ('imp_re', UInt8),
        ('imp_re_edit', UInt8)])


if __name__ == "__main__":
    for year in YEARS:

        file = DATABANK_OLD_ROOT / f"data/stacked/db_{year}.parquet"

        file_new = DATABANK_ROOT / f"data/stacked/db_{year}.parquet"

        pl.scan_parquet(file).cast(schema).sink_parquet(file_new)

