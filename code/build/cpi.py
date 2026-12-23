'''
CPI-U annual averages (BLS series CUUR0000SA0, 1982-84 = 100), fixed here so nothing is fetched (choice 35).
'''
import polars as pl

CPI_U = {
    1999: 166.6, 2000: 172.2, 2001: 177.1, 2002: 179.9, 2003: 184.0, 2004: 188.9, 2005: 195.3, 2006: 201.6,
    2007: 207.342, 2008: 215.303, 2009: 214.537, 2010: 218.056, 2011: 224.939, 2012: 229.594, 2013: 232.957,
    2014: 236.736, 2015: 237.017, 2016: 240.007, 2017: 245.12, 2018: 251.107, 2019: 255.657, 2020: 258.811,
    2021: 270.97, 2022: 292.655, 2023: 304.702, 2024: 313.689, 2025: 321.943,
}


def factor(from_year: int, to_year: int) -> float:
    """What a dollar of from_year is worth in to_year's dollars."""
    return CPI_U[to_year] / CPI_U[from_year]


def adjust(column: str, from_year: str, to_year: int) -> pl.Expr:
    """column, in the dollars of the year in column from_year, taken into to_year's dollars."""
    return pl.col(column) * CPI_U[to_year] / pl.col(from_year).replace_strict(CPI_U, return_dtype=pl.Float64)
