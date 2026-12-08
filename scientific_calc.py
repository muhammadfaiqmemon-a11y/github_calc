"""A small, safe scientific calculator with a Tkinter interface."""

from __future__ import annotations

import ast
import math
import operator
import tkinter as tk
from tkinter import ttk


_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
}


class ExpressionEvaluator:
    """Evaluate arithmetic and approved math functions without Python eval."""

    def __init__(self, degrees: bool = True) -> None:
        self.degrees = degrees

    def evaluate(self, expression: str) -> float:
        expression = self._replace_factorials(expression.strip())
        expression = expression.replace("^", "**").replace("×", "*").replace("÷", "/")
        if not expression or len(expression) > 256:
            raise ValueError("Enter an expression (up to 256 characters).")

        tree = ast.parse(expression, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > 64:
            raise ValueError("That expression is too complex.")

        result = self._evaluate_node(tree.body)
        if not math.isfinite(result):
            raise ValueError("Result is outside the calculator's range.")
        return result

    @staticmethod
    def _replace_factorials(expression: str) -> str:
        while "!" in expression:
            end = expression.index("!")
            cursor = end - 1
            while cursor >= 0 and expression[cursor].isspace():
                cursor -= 1
            if cursor < 0:
                raise ValueError("Factorial needs a value.")

            if expression[cursor] == ")":
                depth = 1
                cursor -= 1
                while cursor >= 0 and depth:
                    if expression[cursor] == ")":
                        depth += 1
                    elif expression[cursor] == "(":
                        depth -= 1
                    cursor -= 1
                if depth:
                    raise ValueError("Unmatched parenthesis.")
                start = cursor + 1
                name_end = start
                name_start = name_end
                while name_start > 0 and (
                    expression[name_start - 1].isalnum() or expression[name_start - 1] == "_"
                ):
                    name_start -= 1
                if name_start < name_end:
                    start = name_start
            elif expression[cursor].isalnum() or expression[cursor] == "_":
                start = cursor
                while start > 0 and (
                    expression[start - 1].isalnum() or expression[start - 1] == "_"
                ):
                    start -= 1
            else:
                raise ValueError("Factorial needs a number, constant, or parenthesized value.")

            operand = expression[start:end].strip()
            expression = f"{expression[:start]}factorial({operand}){expression[end + 1:]}"
        return expression

    @staticmethod
    def _factorial(value: float) -> float:
        if not value.is_integer() or value < 0 or value > 170:
            raise ValueError("Factorial requires a whole number from 0 to 170.")
        return float(math.factorial(int(value)))

    def _functions(self) -> dict[str, object]:
        angle_in = math.radians if self.degrees else float
        angle_out = math.degrees if self.degrees else float
        return {
            "sin": lambda value: math.sin(angle_in(value)),
            "cos": lambda value: math.cos(angle_in(value)),
            "tan": lambda value: math.tan(angle_in(value)),
            "asin": lambda value: angle_out(math.asin(value)),
            "acos": lambda value: angle_out(math.acos(value)),
            "atan": lambda value: angle_out(math.atan(value)),
            "sqrt": math.sqrt,
            "ln": math.log,
            "log": math.log10,
            "exp": math.exp,
            "abs": abs,
            "floor": math.floor,
            "ceil": math.ceil,
            "factorial": self._factorial,
        }

    def _evaluate_node(self, node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return float(node.value)

        if isinstance(node, ast.Name):
            constants = {"pi": math.pi, "e": math.e}
            if node.id in constants:
                return constants[node.id]
            raise ValueError(f"Unknown name: {node.id}")

        if isinstance(node, ast.BinOp):
            left = self._evaluate_node(node.left)
            right = self._evaluate_node(node.right)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 1000:
                    raise ValueError("Exponent is too large.")
                return math.pow(left, right)
            operation = _BINARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("That operator is not supported.")
            return float(operation(left, right))

        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = self._evaluate_node(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.keywords or len(node.args) != 1:
                raise ValueError("Math functions take one argument.")
            function = self._functions().get(node.func.id)
            if function is None:
                raise ValueError(f"Unknown function: {node.func.id}")
            return float(function(self._evaluate_node(node.args[0])))

        raise ValueError("That expression is not supported.")


class ScientificCalculator(tk.Tk):
    BACKGROUND = "#111827"
    PANEL = "#1b2536"
    BUTTON = "#263449"
    BUTTON_HOVER = "#34445d"
    TEXT = "#edf2f7"
    MUTED = "#93a4ba"
    ACCENT = "#6ee7c1"
    OPERATOR = "#33445d"
    DANGER = "#513440"

    def __init__(self) -> None:
        super().__init__()
        self.title("Scientific Calculator")
        self.geometry("510x690")
        self.minsize(420, 600)
        self.configure(bg=self.BACKGROUND)
        self.evaluator = ExpressionEvaluator()
        self.expression = tk.StringVar()
        self.result = tk.StringVar(value="Ready")
        self._configure_style()
        self._build_ui()
        self.bind("<Return>", self._calculate)
        self.bind("<KP_Enter>", self._calculate)
        self.bind("<Escape>", self._clear)

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Calculator.TEntry",
            fieldbackground=self.PANEL,
            foreground=self.TEXT,
            insertcolor=self.ACCENT,
            borderwidth=0,
            padding=(12, 14),
            font=("Segoe UI", 24),
        )

    def _build_ui(self) -> None:
        shell = tk.Frame(self, bg=self.BACKGROUND, padx=22, pady=20)
        shell.pack(fill="both", expand=True)
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(2, weight=1)

        header = tk.Frame(shell, bg=self.BACKGROUND)
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        tk.Label(
            header,
            text="SCIENTIFIC",
            bg=self.BACKGROUND,
            fg=self.TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack(side="left")
        tk.Label(
            header,
            text="CALCULATOR",
            bg=self.BACKGROUND,
            fg=self.MUTED,
            font=("Segoe UI", 12),
        ).pack(side="left", padx=(6, 0))
        self.mode_button = tk.Button(
            header,
            text="DEG",
            command=self._toggle_angle_mode,
            bg=self.PANEL,
            fg=self.ACCENT,
            activebackground=self.BUTTON_HOVER,
            activeforeground=self.ACCENT,
            relief="flat",
            bd=0,
            padx=14,
            pady=7,
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        )
        self.mode_button.pack(side="right")

        display = tk.Frame(shell, bg=self.PANEL, padx=12, pady=12)
        display.grid(row=1, column=0, sticky="ew", pady=(0, 16))
        display.grid_columnconfigure(0, weight=1)
        self.entry = ttk.Entry(
            display,
            textvariable=self.expression,
            style="Calculator.TEntry",
            justify="right",
        )
        self.entry.grid(row=0, column=0, sticky="ew")
        self.entry.focus_set()
        tk.Label(
            display,
            textvariable=self.result,
            bg=self.PANEL,
            fg=self.ACCENT,
            anchor="e",
            font=("Segoe UI", 12),
        ).grid(row=1, column=0, sticky="ew", padx=12, pady=(7, 0))

        keypad = tk.Frame(shell, bg=self.BACKGROUND)
        keypad.grid(row=2, column=0, sticky="nsew")
        for column in range(6):
            keypad.grid_columnconfigure(column, weight=1, uniform="key")
        for row in range(6):
            keypad.grid_rowconfigure(row, weight=1, uniform="key")

        keys = [
            [("sin", "sin("), ("cos", "cos("), ("tan", "tan("), ("ln", "ln("), ("log", "log("), ("√", "sqrt(")],
            [("asin", "asin("), ("acos", "acos("), ("atan", "atan("), ("x²", "^2"), ("xʸ", "^"), ("n!", "!")],
            [("AC", "clear"), ("(", "("), (")", ")"), ("7", "7"), ("8", "8"), ("9", "9")],
            [("1/x", "1/("), ("|x|", "abs("), ("4", "4"), ("5", "5"), ("6", "6"), ("×", "×")],
            [("π", "pi"), ("e", "e"), ("1", "1"), ("2", "2"), ("3", "3"), ("−", "-")],
            [("⌫", "backspace"), ("mod", "%"), ("0", "0"), (".", "."), ("+", "+"), ("=", "equals")],
        ]
        for row, row_keys in enumerate(keys):
            for column, (label, value) in enumerate(row_keys):
                self._make_button(keypad, label, value, row, column)

        tk.Label(
            shell,
            text="Enter to calculate  ·  Esc to clear",
            bg=self.BACKGROUND,
            fg=self.MUTED,
            font=("Segoe UI", 9),
        ).grid(row=3, column=0, sticky="ew", pady=(12, 0))

    def _make_button(
        self,
        parent: tk.Frame,
        label: str,
        value: str,
        row: int,
        column: int,
    ) -> None:
        special = value in {"clear", "backspace", "equals"}
        background = (
            self.ACCENT if value == "equals"
            else self.DANGER if value == "clear"
            else self.OPERATOR if special or value in {"×", "-", "+", "%", "^"}
            else self.BUTTON
        )
        foreground = "#10221e" if value == "equals" else self.TEXT
        button = tk.Button(
            parent,
            text=label,
            command=lambda item=value: self._press(item),
            bg=background,
            fg=foreground,
            activebackground=self.BUTTON_HOVER,
            activeforeground=self.TEXT,
            relief="flat",
            bd=0,
            font=("Segoe UI", 11 if len(label) > 3 else 14, "bold" if special else "normal"),
            cursor="hand2",
            takefocus=False,
        )
        button.grid(row=row, column=column, sticky="nsew", padx=4, pady=4)

    def _press(self, value: str) -> None:
        if value == "clear":
            self.expression.set("")
            self.result.set("Ready")
        elif value == "backspace":
            position = self.entry.index(tk.INSERT)
            if position:
                self.entry.delete(position - 1, position)
        elif value == "equals":
            self._calculate()
        else:
            self.entry.insert(tk.INSERT, value)
            self.result.set("")
        self.entry.focus_set()

    def _calculate(self, _event: tk.Event | None = None) -> str:
        try:
            value = self.evaluator.evaluate(self.expression.get())
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as error:
            self.result.set(f"Error: {error}")
        else:
            formatted = f"{value:.12g}"
            self.result.set(f"= {formatted}")
            self.expression.set(formatted)
            self.entry.icursor(tk.END)
        self.entry.focus_set()
        return "break"

    def _clear(self, _event: tk.Event | None = None) -> str:
        self.expression.set("")
        self.result.set("Ready")
        self.entry.focus_set()
        return "break"

    def _toggle_angle_mode(self) -> None:
        self.evaluator.degrees = not self.evaluator.degrees
        mode = "DEG" if self.evaluator.degrees else "RAD"
        self.mode_button.configure(text=mode)
        self.result.set(f"Angle mode: {mode}")


if __name__ == "__main__":
    ScientificCalculator().mainloop()