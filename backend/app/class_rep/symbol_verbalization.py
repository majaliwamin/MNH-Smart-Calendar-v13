"""Context-aware mathematical symbol verbalization for CRARA speech output.

The mapping changes speech text only. It never changes visible notation.
"""
from __future__ import annotations

import html
import re
from collections.abc import Mapping

DEFAULT_STATISTICAL_SYMBOL_VERBALIZATIONS = {
    "x_bar": "population mean",
    "sigma": "population standard deviation",
    "alpha": "alpha",
}
_LATEX_GREEK_NAMES = {
    "alpha": "alpha", "beta": "beta", "gamma": "gamma", "delta": "delta",
    "epsilon": "epsilon", "varepsilon": "epsilon", "zeta": "zeta", "eta": "eta",
    "theta": "theta", "vartheta": "theta", "iota": "iota", "kappa": "kappa",
    "lambda": "lambda", "mu": "mu", "nu": "nu", "xi": "xi", "pi": "pi",
    "varpi": "pi", "rho": "rho", "varrho": "rho", "tau": "tau",
    "upsilon": "upsilon", "phi": "phi", "varphi": "phi", "chi": "chi",
    "psi": "psi", "omega": "omega",
}
_UNICODE_GREEK_NAMES = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon",
    "ϵ": "epsilon", "ζ": "zeta", "η": "eta", "θ": "theta", "ϑ": "theta",
    "ι": "iota", "κ": "kappa", "λ": "lambda", "μ": "mu", "ν": "nu",
    "ξ": "xi", "π": "pi", "ϖ": "pi", "ρ": "rho", "ϱ": "rho",
    "τ": "tau", "υ": "upsilon", "φ": "phi", "ϕ": "phi", "χ": "chi",
    "ψ": "psi", "ω": "omega",
}
_MATH_REGION = re.compile(
    r"\\\((.*?)\\\)|\\\[(.*?)\\\]|\$\$([\s\S]*?)\$\$|(?<!\\)\$(?!\$)([^$\n]+?)(?<!\\)\$",
    re.DOTALL,
)
_CODE_REGION = re.compile(
    r"<(?P<tag>code|pre)\b[^>]*>[\s\S]*?</(?P=tag)>|\x60[^\x60\n]*\x60",
    re.IGNORECASE,
)


def _x_bar_text(value: str, wording: str) -> str:
    value = re.sub(r"\\(?:bar|overline)\s*(?:\{\s*x\s*\}|x\b)", lambda _m: wording, value)
    value = re.sub(r"(?<![A-Za-z0-9_])x(?:\u0304|\u0305|\u00af)", wording, value)
    value = re.sub(
        r"(?<![A-Za-z0-9_])x\s*(?:[-‐‑‒–—]\s*|\s+)bar(?![A-Za-z0-9_])",
        wording, value, flags=re.IGNORECASE,
    )
    value = re.sub(r"(?<![A-Za-z0-9_])x\s*_\s*bar(?![A-Za-z0-9_])", wording, value, flags=re.IGNORECASE)
    return value


def _verbalize_expression(value: str, wording: Mapping[str, str]) -> str:
    value = _x_bar_text(value, wording["x_bar"])
    value = re.sub(r"\\sigma\b", wording["sigma"], value)
    value = re.sub(r"(?<![A-Za-z])σ(?![A-Za-z])", wording["sigma"], value)
    for command, spoken in _LATEX_GREEK_NAMES.items():
        value = re.sub(r"\\" + re.escape(command) + r"\b", spoken, value)
    for symbol, spoken in _UNICODE_GREEK_NAMES.items():
        value = re.sub(r"(?<![A-Za-z])" + re.escape(symbol) + r"(?![A-Za-z])", spoken, value)
    value = re.sub(r"\\(?:d?frac)\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"\1 divided by \2", value)
    value = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"square root of \1", value)
    value = re.sub(r"\\(?:text|mathrm|operatorname)\s*\{([^{}]*)\}", r"\1", value)
    operators = {
        r"\\(?:times|cdot)\b": " multiplied by ",
        r"\\div\b": " divided by ",
        r"\\pm\b": " plus or minus ",
        r"\\(?:le|leq)\b": " less than or equal to ",
        r"\\(?:ge|geq)\b": " greater than or equal to ",
        r"\\(?:ne|neq)\b": " not equal to ",
        r"\\approx\b": " approximately equal to ",
        r"\\infty\b": " infinity ",
        r"\\sum\b": " sum ",
        r"\\prod\b": " product ",
        r"\\int\b": " integral ",
        r"\\left\b|\\right\b": " ",
        r"\\(?:quad|qquad)\b": " ",
    }
    for pattern, spoken in operators.items():
        value = re.sub(pattern, spoken, value)
    value = re.sub(r"\\[,;! ]", " ", value)
    value = re.sub(r"\\([A-Za-z]+)", r"\1", value)
    value = value.replace("{", " ").replace("}", " ")
    value = re.sub(r"\s*\^\s*2\b", " squared", value)
    value = re.sub(r"\s*\^\s*3\b", " cubed", value)
    value = re.sub(r"\s*\^\s*", " to the power of ", value)
    value = re.sub(r"\s*[_]\s*", " subscript ", value)
    return value


def verbalize_math_for_speech(value: str, *, symbol_verbalizations: Mapping[str, str] | None = None) -> str:
    """Return spoken text while preserving ordinary prose and plain x."""
    wording = dict(DEFAULT_STATISTICAL_SYMBOL_VERBALIZATIONS)
    if symbol_verbalizations:
        wording.update({k: str(v) for k, v in symbol_verbalizations.items() if k in wording and str(v)})
    text = html.unescape(str(value or ""))
    protected: list[str] = []

    def keep_code(match: re.Match[str]) -> str:
        token = f"\uFFF0CRARACODE{len(protected)}\uFFF1"
        protected.append(match.group(0))
        return token

    text = _CODE_REGION.sub(keep_code, text)
    text = re.sub(r"\\{2,}", lambda _m: "\\", text)
    text = re.sub(r"<[^>]+>", " ", text)

    def speak_math(match: re.Match[str]) -> str:
        expression = next((part for part in match.groups() if part is not None), "")
        return " " + _verbalize_expression(expression, wording) + " "

    text = _MATH_REGION.sub(speak_math, text)
    text = _verbalize_expression(text, wording)
    for index, original in enumerate(protected):
        text = text.replace(f"\uFFF0CRARACODE{index}\uFFF1", original)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()
