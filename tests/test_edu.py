"""Tests del contenido educativo y las plantillas de ecuaciones (content/edu.py, F3)."""

from content import edu


def test_step_content_has_all_steps():
    for value in ("s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "s8"):
        assert value in edu.STEP_CONTENT
        title, md = edu.STEP_CONTENT[value]
        assert title and isinstance(title, str)
        assert md and isinstance(md, str)


def test_elevation_eq_substitutes_values_and_is_valid_latex():
    latex = edu.elevation_eq_latex(18.9, 23.4, 0.0, 88.5)
    assert latex.startswith(r"\begin{aligned}")
    assert latex.endswith(r"\end{aligned}")
    assert r"\sin\alpha" in latex
    # Los valores actuales aparecen sustituidos (1 decimal, símbolo de grado).
    for token in ("18.9^\\circ", "23.4^\\circ", "88.5^\\circ"):
        assert token in latex


def test_overhang_vsa_eq_substitutes_values():
    latex = edu.overhang_vsa_eq_latex(window_h=1.5, offset=0.0, depth=0.6, vsa=68.2)
    assert r"\arctan" in latex
    assert "1.50" in latex  # H + offset
    assert "0.60" in latex  # profundidad
    assert "68.2^\\circ" in latex
