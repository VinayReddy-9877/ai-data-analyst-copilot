from __future__ import annotations

import re
import pandas as pd

TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")


def tokenize(text: object) -> set[str]:
    return {token.lower() for token in TOKEN_RE.findall(str(text)) if len(token) > 1}


def retrieve_schema_context(question: str, catalog: pd.DataFrame, top_k: int = 14) -> pd.DataFrame:
    """Retrieve relevant schema rows with lexical overlap scoring."""
    if catalog.empty:
        return catalog.copy()

    question_tokens = tokenize(question)
    scored = catalog.copy()

    def score(row) -> float:
        table_tokens = tokenize(row["table"])
        column_tokens = tokenize(row["column"])
        sample_tokens = tokenize(row.get("sample_values", ""))
        exact = 5.0 if str(row["column"]).lower() in question.lower() else 0.0
        return (
            exact
            + 3.0 * len(question_tokens & column_tokens)
            + 2.0 * len(question_tokens & table_tokens)
            + 0.2 * len(question_tokens & sample_tokens)
        )

    scored["retrieval_score"] = scored.apply(score, axis=1)
    positive = scored[scored["retrieval_score"] > 0]
    if positive.empty:
        return scored.head(top_k).copy()
    return positive.sort_values(
        ["retrieval_score", "table", "column"], ascending=[False, True, True]
    ).head(top_k).copy()


def context_to_text(context: pd.DataFrame) -> str:
    lines = []
    for row in context.to_dict("records"):
        lines.append(
            f"- {row['table']}.{row['column']} "
            f"(dtype={row['dtype']}; missing={row['missing_pct']}%; "
            f"cardinality={row['cardinality']}; samples={row['sample_values']})"
        )
    return "\n".join(lines)
