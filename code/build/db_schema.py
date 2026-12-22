# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/db_schema.py
# changed for this project: only the columns the build reads or writes are kept, YEARS runs through 2025, and the
# casting script is removed (choices 29, 49)
'''
The databank's tax years and the types of the columns the build uses. utilities.scan reads with this schema and
ignores any other column a file has.
'''
from polars import Int64, Schema, String, UInt8, UInt16, UInt32, UInt64

YEARS = [*range(1969, 1995, 5), 1995, *range(1998, 2026)]     # not every year before 1998 (choice 29)

schema = Schema([
    ('pik', String),
    ('yr', UInt16),
    ('dobcc', UInt8),
    ('dobyy', UInt8),
    ('gender', String),
    ('race1_2000', String),
    ('hisp_2000', String),
    ('race1_2010', String),
    ('hisp_2010', String),
    ('race1_acs', String),
    ('hisp_acs', String),
    ('race_acs_yr', UInt16),
    ('claimer_pik_p', String),
    ('claimer_pik_s', String),
    ('adjgross', Int64),
    ('wages', UInt64),
    ('wages_spouse', UInt32),
])
