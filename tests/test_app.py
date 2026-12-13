"""Vérifie que l'application Streamlit se lance et que chaque onglet s'affiche sans erreur."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"


def test_application_sans_exception():
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value == "Quantum Music — Team 2"
    assert len(at.tabs) == 4


def test_explorateur_avec_ansatz_table():
    at = AppTest.from_file(str(APP), default_timeout=60).run()
    at.radio[0].set_value("table").run()
    assert not at.exception
