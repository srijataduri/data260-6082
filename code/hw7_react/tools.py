"""MRKL tools for the Homework 7 public bike-data exercise."""

from __future__ import annotations

import ast
import json
import math
import operator
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import requests
from bs4 import BeautifulSoup

CALCULATOR_PATTERN = re.compile(r"^[0-9+\-*/().\s]+$")

BLOCKED_SQL_PATTERN = re.compile(
    r"\b("
    r"attach|alter|call|copy|create|delete|detach|drop|"
    r"export|import|insert|install|load|merge|pragma|"
    r"replace|reset|secret|set|truncate|update|vacuum"
    r")\b",
    re.IGNORECASE,
)

BLOCKED_SQL_FUNCTIONS = re.compile(
    r"\b("
    r"read_csv|read_csv_auto|read_json|read_parquet|"
    r"glob|httpfs|sqlite_scan|postgres_scan|mysql_scan"
    r")\s*\(",
    re.IGNORECASE,
)

_UPLOADED_CSV: Path | None = None


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "csv_sql",
            "description": (
                "Run one read-only SELECT query over the uploaded "
                "trip CSV. The table name is trips."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": (
                            "One read-only SELECT query using the table named trips."
                        ),
                    }
                },
                "required": ["sql"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "policy_retriever",
            "description": (
                "Fetch an official pricing page and retrieve short "
                "pricing-policy passages."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "Official pricing-page URL.",
                    },
                    "query": {
                        "type": "string",
                        "description": ("Pricing or policy information to find."),
                    },
                    "k": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 10,
                        "default": 5,
                    },
                },
                "required": ["url", "query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculator",
            "description": (
                "Safely evaluate arithmetic containing only numbers, "
                "parentheses, and +, -, *, or /."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "pattern": r"^[0-9+\-*/().\s]+$",
                    },
                    "units": {
                        "type": "string",
                    },
                },
                "required": ["expression"],
                "additionalProperties": False,
            },
        },
    },
]


def timestamp() -> str:
    """Return the current UTC timestamp."""

    return datetime.now(UTC).isoformat()


def success_result(
    data: Any,
    source: str,
) -> dict[str, Any]:
    """Return the common successful tool-output shape."""

    return {
        "success": True,
        "data": data,
        "source": source,
        "ts": timestamp(),
    }


def error_result(
    message: str,
    source: str,
) -> dict[str, Any]:
    """Return the common failed tool-output shape."""

    return {
        "success": False,
        "error": message,
        "source": source,
        "ts": timestamp(),
    }


def configure_uploaded_csv(csv_path: str | Path) -> Path:
    """Select the CSV used by subsequent csv_sql calls."""

    global _UPLOADED_CSV

    resolved = Path(csv_path).expanduser().resolve()

    if not resolved.is_file():
        raise FileNotFoundError(f"Uploaded CSV was not found: {resolved}")

    if resolved.suffix.lower() != ".csv":
        raise ValueError("The uploaded file must be a CSV")

    _UPLOADED_CSV = resolved
    return resolved


def validate_read_only_sql(sql: str) -> str:
    """Validate one read-only SELECT query."""

    cleaned = sql.strip()

    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()

    if not cleaned:
        raise ValueError("SQL cannot be empty")

    if ";" in cleaned:
        raise ValueError("Only one SQL statement is permitted")

    if "--" in cleaned or "/*" in cleaned or "*/" in cleaned:
        raise ValueError("SQL comments are not permitted")

    if not re.match(r"^select\b", cleaned, re.IGNORECASE):
        raise ValueError("Only SELECT statements are permitted")

    if BLOCKED_SQL_PATTERN.search(cleaned):
        raise ValueError("The query contains a blocked SQL operation")

    if BLOCKED_SQL_FUNCTIONS.search(cleaned):
        raise ValueError("External file and network functions are blocked")

    if not re.search(r"\bfrom\s+trips\b", cleaned, re.IGNORECASE):
        raise ValueError("The query must read from the trips table")

    return cleaned


def csv_sql(sql: str) -> dict[str, Any]:
    """Run a read-only SELECT query over the uploaded trip CSV."""

    source = "uploaded.csv"

    try:
        if _UPLOADED_CSV is None:
            raise ValueError("No trip CSV has been uploaded")

        cleaned = validate_read_only_sql(sql)
        frame = pd.read_csv(_UPLOADED_CSV)

        connection = duckdb.connect(database=":memory:")

        try:
            connection.register("trips", frame)
            result = connection.execute(cleaned).fetchdf()
        finally:
            connection.close()

        if len(result) > 200:
            raise ValueError("Query returned more than the 200-row safety limit")

        rows = json.loads(
            result.to_json(
                orient="records",
                date_format="iso",
            )
        )

        return success_result(
            {
                "rows": rows,
                "row_count": len(rows),
                "source": source,
            },
            source,
        )
    except Exception as error:
        return error_result(str(error), source)


def tokenize(value: str) -> set[str]:
    """Create simple lowercase retrieval terms."""

    return {
        token for token in re.findall(r"[a-z0-9.]+", value.lower()) if len(token) > 1
    }


def pricing_passages(html: str) -> list[str]:
    """Convert pricing HTML into short sliding-window passages."""

    soup = BeautifulSoup(html, "html.parser")

    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in soup.get_text("\n").splitlines()
        if line.strip()
    ]

    passages: list[str] = []

    for index in range(len(lines)):
        window = " | ".join(lines[index : index + 4])

        if 20 <= len(window) <= 500:
            passages.append(window)

    return list(dict.fromkeys(passages))


def policy_retriever(
    url: str,
    query: str,
    k: int = 5,
) -> dict[str, Any]:
    """Retrieve short passages from an official pricing page."""

    try:
        if not 1 <= k <= 10:
            raise ValueError("k must be between 1 and 10")

        response = requests.get(
            url,
            timeout=20,
            headers={"User-Agent": ("DATA260-HW7-Public-Policy-Retriever/1.0")},
        )
        response.raise_for_status()

        candidates = pricing_passages(response.text)
        query_terms = tokenize(query)

        scored: list[tuple[float, str]] = []

        for passage in candidates:
            passage_terms = tokenize(passage)
            overlap = len(query_terms & passage_terms)

            if overlap == 0:
                continue

            score = overlap / max(len(query_terms), 1)
            scored.append((score, passage))

        scored.sort(
            key=lambda item: (
                item[0],
                -len(item[1]),
            ),
            reverse=True,
        )

        passages = [
            {
                "text": passage,
                "source": url,
                "score": round(score, 6),
            }
            for score, passage in scored[:k]
        ]

        if not passages:
            raise ValueError("No relevant pricing passages were found")

        return success_result(
            {"passages": passages},
            url,
        )
    except Exception as error:
        return error_result(str(error), url)


BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def evaluate_arithmetic(node: ast.AST) -> float:
    """Evaluate an arithmetic AST without using eval."""

    if isinstance(node, ast.Expression):
        return evaluate_arithmetic(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(
            node.value,
            (int, float),
        ):
            raise ValueError("Only numeric constants are allowed")

        return float(node.value)

    if isinstance(node, ast.BinOp):
        operation = BINARY_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported arithmetic operator")

        left = evaluate_arithmetic(node.left)
        right = evaluate_arithmetic(node.right)
        value = operation(left, right)

        if not math.isfinite(value):
            raise ValueError("Calculation produced a non-finite value")

        return value

    if isinstance(node, ast.UnaryOp):
        operation = UNARY_OPERATORS.get(type(node.op))

        if operation is None:
            raise ValueError("Unsupported unary operator")

        return operation(evaluate_arithmetic(node.operand))

    raise ValueError("Expression contains unsupported syntax")


def calculator(
    expression: str,
    units: str | None = None,
) -> dict[str, Any]:
    """Safely calculate a numeric expression."""

    source = "safe_arithmetic"

    try:
        if not CALCULATOR_PATTERN.fullmatch(expression):
            raise ValueError("Expression contains characters outside the whitelist")

        tree = ast.parse(expression, mode="eval")
        value = evaluate_arithmetic(tree)

        data: dict[str, Any] = {
            "value": round(value, 6),
        }

        if units:
            data["units"] = units

        return success_result(data, source)
    except Exception as error:
        return error_result(str(error), source)
