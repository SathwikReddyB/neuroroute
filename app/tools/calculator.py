"""Restricted AST math evaluator (never uses raw eval)."""

from __future__ import annotations

import ast
import math
import operator
from typing import Callable

from pydantic import BaseModel


_MAX_EXPONENT = 1000.0
_MAX_MAGNITUDE = 1e100

_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_ALLOWED_NAMES: dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
}

_ALLOWED_FUNCS: dict[str, Callable[..., float]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "floor": math.floor,
    "ceil": math.ceil,
    "log": math.log,
    "log10": math.log10,
    "sin": math.sin,
    "cos": math.cos,
}


class CalcResult(BaseModel):
    """Structured result from the restricted AST calculator."""

    success: bool
    expression: str
    value: float | int | None = None
    formatted: str = ""
    error: str | None = None


def _check_magnitude(val: float | int) -> float | int:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Unsupported result type: {type(val).__name__}")
    if math.isnan(val) or math.isinf(val) or abs(val) > _MAX_MAGNITUDE:
        raise ValueError("Numeric result exceeds safe magnitude bounds")
    return val


def _eval_node(node: ast.AST) -> float | int:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError(f"Disallowed constant type: {type(node.value).__name__}")
        return _check_magnitude(node.value)

    if isinstance(node, ast.Name):
        if node.id not in _ALLOWED_NAMES:
            raise ValueError(f"Disallowed identifier: {node.id}")
        return _ALLOWED_NAMES[node.id]

    if isinstance(node, ast.UnaryOp):
        op_fn = _UNARY_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Disallowed unary operator: {type(node.op).__name__}")
        return _check_magnitude(op_fn(_eval_node(node.operand)))

    if isinstance(node, ast.BinOp):
        op_fn = _BIN_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Disallowed binary operator: {type(node.op).__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Pow):
            if abs(right) > _MAX_EXPONENT:
                raise ValueError(
                    f"Exponent {right} exceeds safe limit ({_MAX_EXPONENT})"
                )
            if abs(left) > 1.0 and right > 0:
                if math.log10(abs(left)) * right > 100.0:
                    raise ValueError("Power expression exceeds safe magnitude bounds")
        if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
            raise ZeroDivisionError("Division by zero")
        return _check_magnitude(op_fn(left, right))

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCS:
            raise ValueError("Disallowed function call or attribute access")
        if node.keywords:
            raise ValueError("Keyword arguments are not allowed in calculator calls")
        args = [_eval_node(arg) for arg in node.args]
        if not args:
            raise ValueError(f"Function '{node.func.id}' requires at least one argument")
        return _check_magnitude(_ALLOWED_FUNCS[node.func.id](*args))

    raise ValueError(f"Disallowed syntax element: {type(node).__name__}")


def _format_number(val: float | int) -> str:
    if isinstance(val, int):
        return str(val)
    if val.is_integer():
        return str(int(val))
    return f"{val:.10g}"


def evaluate_expression(expression: str) -> CalcResult:
    """Safely evaluate a numeric math expression using a restricted AST."""
    cleaned = expression.strip().replace("^", "**")
    if not cleaned:
        return CalcResult(success=False, expression=expression, error="Empty expression")

    try:
        tree = ast.parse(cleaned, mode="eval")
        value = _eval_node(tree)
    except Exception as exc:
        return CalcResult(
            success=False,
            expression=expression,
            error=f"{type(exc).__name__}: {exc}",
        )

    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        value = int(value)

    return CalcResult(
        success=True,
        expression=expression,
        value=value,
        formatted=_format_number(value),
    )
