from __future__ import annotations

import ast
import operator as op
import re
from typing import Optional

from app.services.tools.types import ToolResult


_CALC_RE = re.compile(r"(?i)\b(?:calc|calculate|compute)\b\s*(?P<expr>.+)$")


_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
}


def _safe_eval(expr: str) -> float:
    """
    Safe evaluator for basic arithmetic expressions.
    Allowed: numbers, + - * / ** %, parentheses.
    """
    node = ast.parse(expr, mode="eval")

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](_eval(n.operand))  # type: ignore[misc]
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](_eval(n.left), _eval(n.right))  # type: ignore[misc]
        raise ValueError("Unsupported expression")

    return float(_eval(node))


def calculator_tool(user_text: str) -> Optional[ToolResult]:
    """
    Detect calculator requests like:
      - "calc (12 * 3) / 2"
      - "calculate 10 + 5*2"
    """
    m = _CALC_RE.search(user_text or "")
    if not m:
        return None

    expr = (m.group("expr") or "").strip()
    if not expr:
        return None

    # Basic normalization: allow "x" as multiplication.
    expr_norm = expr.replace("×", "*").replace("x", "*")

    result = _safe_eval(expr_norm)
    # Keep it readable.
    result_str = f"{result:.10g}"
    return ToolResult(
        tool="calculator",
        used=True,
        summary=f"calculator: {expr} = {result_str}",
        data={"expression": expr, "result": result},
    )

