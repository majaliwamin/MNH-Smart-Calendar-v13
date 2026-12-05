"""Regression tests for CRARA's spoken mathematical notation."""
from app.class_rep.speech_style import plain_speech_text
from app.class_rep.symbol_verbalization import verbalize_math_for_speech


def test_plain_x_is_not_confused_with_x_bar():
    assert verbalize_math_for_speech("x") == "x"
    assert verbalize_math_for_speech("x and x̄") == "x and population mean"


def test_x_bar_supported_representations_have_the_same_spoken_meaning():
    for source in ("x̄", "x\u0304", "x&#772;", "x-bar", "x bar", "x_bar", "x̅", r"\bar{x}", r"\overline{x}", r"\(\bar{x}\)"):
        assert verbalize_math_for_speech(source) == "population mean", source


def test_sigma_symbol_means_population_standard_deviation():
    for source in ("σ", "&sigma;", "&#963;", "&#x3c3;", r"\sigma", r"\(\sigma\)", r"\\sigma"):
        assert verbalize_math_for_speech(source) == "population standard deviation", source
    assert verbalize_math_for_speech("The word sigma appears in this sentence.") == "The word sigma appears in this sentence."


def test_alpha_keeps_its_conventional_spoken_name():
    assert verbalize_math_for_speech("alpha value") == "alpha value"
    assert verbalize_math_for_speech("α value") == "alpha value"
    assert verbalize_math_for_speech(r"\alpha value") == "alpha value"
    assert verbalize_math_for_speech("x̄ σ", symbol_verbalizations={"x_bar": "population average", "sigma": "population SD"}) == "population average population SD"


def test_math_symbols_inside_html_entities_are_verbalized_but_code_is_not():
    assert verbalize_math_for_speech("Mean: &lt;math&gt;σ&lt;/math&gt;") == "Mean: population standard deviation"
    assert verbalize_math_for_speech("\x60x̄\x60 is code; x̄ is notation.") == "\x60x̄\x60 is code; population mean is notation."


def test_plain_speech_text_verbalizes_equations_without_changing_normal_prose():
    spoken = plain_speech_text(r"The variable x differs from \(\bar{x}\); σ is its spread and alpha value is 0.05.")
    assert spoken == "The variable x differs from population mean; population standard deviation is its spread and alpha value is 0.05."
    assert plain_speech_text("The result is clear. The next step is interpretation.") == "The result is clear. The next step is interpretation."
