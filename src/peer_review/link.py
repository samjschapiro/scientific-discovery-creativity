"""Linking peer-review submissions to the Lacuna corpus: title normalisation and author-surname overlap."""

import re
import unicodedata

import polars as pl


def norm_title(expr: pl.Expr) -> pl.Expr:
    """Lower-case, ASCII-folded, alphanumerics only, single spaces (for exact title matching)."""
    return (expr.str.to_lowercase().map_elements(lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode(),
                                                 return_dtype=pl.String)
            .str.replace_all(r"[^a-z0-9]+", " ").str.strip_chars())


def surname(name: str) -> str:
    """Last token of a name, ASCII-folded and lower-cased ("Samuel J. Gershman" -> "gershman")."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    toks = re.findall(r"[a-z]+", s)
    return toks[-1] if toks else ""


def surnames(expr: pl.Expr) -> pl.Expr:
    """List of author names -> list of distinct surnames."""
    return expr.list.eval(pl.element().map_elements(surname, return_dtype=pl.String)).list.unique()


def norm_arxiv(expr: pl.Expr) -> pl.Expr:
    """arXiv identifier without version suffix or URL prefix (e.g. 'http://arxiv.org/abs/1811.01234v2' -> '1811.01234')."""
    return expr.str.extract(r"(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})", 1)
