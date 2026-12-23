'''
The planted effects: each (program, site)'s RCT estimate from the paper's estimates table (Workforce Spinoffs.pdf),
read by make_databank.py, which adds them to treated wages, and by code/analysis/tables.py, which shows them beside
what comes back (choices 40, 53).
'''
EFFECT_DOLLARS = 2021      # the table states none; the paper's text quotes the same estimates x 1.19, 2025/2021 CPI-U

# ERA R3 is Riverside PASS; LP is Reach for Success and LE Enhanced Job Club (choice 41). STED LA pools PWE and OJT.
# PTC uses the pooled "access to PTC" estimate at every site.
EFFECTS = {
    ("STED", "CSGA"): 897, ("STED", "YAIP"): 308, ("STED", "MN"): 836, ("STED", "LA"): 1262,
    ("STED", "CSCS"): 1223, ("STED", "SF2"): 1744,
    ("ERA", "HO"): -724, ("ERA", "CC"): 878, ("ERA", "FW"): 1952, ("ERA", "IL"): 1055, ("ERA", "R2"): 407,
    ("ERA", "R3"): 1493, ("ERA", "ME"): -387, ("ERA", "SC"): -563, ("ERA", "LP"): -61, ("ERA", "LE"): -679,
    ("ERA", "CL"): -1000, ("ERA", "SA"): 518, ("ERA", "EU"): -869,
    ("PTC", "BAL"): 3448, ("PTC", "BELLV"): 3448, ("PTC", "BMCC"): 3448,
    ("SEIS", "JVS"): 1006, ("SEIS", "PS"): 7362, ("SEIS", "QP"): 3322, ("SEIS", "WRTP"): 1707,
    ("WorkAdvance", "PS"): 6424, ("WorkAdvance", "TE"): 4747, ("WorkAdvance", "SN"): 3724, ("WorkAdvance", "MS"): 735,
    ("PACE", "NY"): 7721, ("PACE", "NCR"): 8891, ("PACE", "SF"): 20170, ("PACE", "RI"): 5201, ("PACE", "GA"): 7049,
    ("PACE", "MA"): 5732, ("PACE", "WA"): 6396, ("PACE", "IL"): 4292, ("PACE", "SV"): 22980,
}
