"""A small pop-up calculator for lesson questions (Step 14b). Pure-Python evaluator plus a themed st.dialog."""
import ast
import operator

import streamlit as st

KEY = "calc_state"      # session-state key: {"expr": str, "shown": str}
_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def evaluate(expr: str) -> float:
    """Safely evaluate +, -, x, /, %, ^ and brackets. Raises ValueError on anything else."""
    text = expr.replace("×", "*").replace("÷", "/").replace("^", "**").replace("−", "-").replace(",", "")
    if not text.strip():
        raise ValueError("empty")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as e:
        raise ValueError("bad expression") from e

    def walk(n):
        if isinstance(n, ast.Expression):
            return walk(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
            return float(n.value)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            v = walk(n.operand)
            return v if isinstance(n.op, ast.UAdd) else -v
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            return _BIN[type(n.op)](walk(n.left), walk(n.right))
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            a, b = walk(n.left), walk(n.right)
            if abs(b) > 100 or abs(a) > 1e6:
                raise ValueError("too large")
            return a ** b
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod):    # "50%" is handled before parsing
            raise ValueError("bad expression")
        raise ValueError("bad expression")

    try:
        out = walk(tree)
    except ZeroDivisionError as e:
        raise ValueError("divide by zero") from e
    except OverflowError as e:
        raise ValueError("too large") from e
    if isinstance(out, complex) or out != out or abs(out) == float("inf"):
        raise ValueError("bad result")
    return out


def _percent(expr: str) -> str:
    """Turn a trailing 'N%' into '(N/100)' so 200*5% works like a pocket calculator."""
    out, num = "", ""
    for ch in expr:
        if ch.isdigit() or ch == ".":
            num += ch
        elif ch == "%" and num:
            out += f"({num}/100)"
            num = ""
        else:
            out += num + ch
            num = ""
    return out + num


def fmt(v: float) -> str:
    if abs(v - round(v)) < 1e-9 and abs(v) < 1e15:
        return f"{round(v):,}"
    return f"{v:,.6f}".rstrip("0").rstrip(".")


def press(token: str) -> None:
    s = st.session_state.setdefault(KEY, {"expr": "", "shown": ""})
    if token == "C":
        s.update(expr="", shown="")
    elif token == "⌫":
        s["expr"] = s["expr"][:-1]
        s["shown"] = ""
    elif token == "=":
        try:
            s["shown"] = fmt(evaluate(_percent(s["expr"])))
            s["expr"] = s["shown"].replace(",", "")
        except ValueError:
            s["shown"] = "Error"
            s["expr"] = ""
    else:
        if s["shown"] in ("Error",):
            s.update(expr="", shown="")
        if s["shown"] and (token.isdigit() or token == "."):
            s["expr"] = ""                      # typing a digit after a result starts fresh
        s["expr"] += token
        s["shown"] = ""


ROWS = [["C", "(", ")", "÷"], ["7", "8", "9", "×"], ["4", "5", "6", "−"], ["1", "2", "3", "+"], ["0", ".", "%", "="]]


@st.dialog("Calculator", width="small")
def _dialog() -> None:
    s = st.session_state.setdefault(KEY, {"expr": "", "shown": ""})
    st.markdown(f'<div class="ss-calc-expr">{(s["expr"] or "&nbsp;").replace("<", "&lt;")}</div>'
                f'<div class="ss-calc-out">{s["shown"] or "&nbsp;"}</div>', unsafe_allow_html=True)
    with st.container(key="calc_pad"):
        for r, row in enumerate(ROWS):
            for c, col in enumerate(st.columns(4, gap="small")):
                tok = row[c]
                col.button(tok, key=f"calc_{r}_{c}", on_click=press, args=(tok,), width="stretch",
                           type="primary" if tok == "=" else "secondary")
        st.columns(1)[0].button("⌫ Delete", key="calc_back", on_click=press, args=("⌫",), width="stretch")


def open_button(key: str) -> None:
    """The Calculator button shown next to 'Check answer'."""
    if st.button("Calculator", key=key, icon=":material/calculate:"):
        _dialog()
