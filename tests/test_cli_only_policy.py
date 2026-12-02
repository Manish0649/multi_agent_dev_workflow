from backend.agents.coder.prompts import CODER_SYSTEM_PROMPT
from backend.agents.planner.prompts import PLANNER_SYSTEM_PROMPT, planner_user_prompt
from backend.schemas import ProjectCreate


def test_project_creation_defaults_to_cli_only_stack():
    payload = ProjectCreate(
        name="CLI Demo",
        user_story="Build a small command line task manager for local use.",
    )
    assert payload.tech_stack["frontend"] == "None (CLI only)"
    assert payload.tech_stack["backend"] == "Python CLI"
    assert payload.tech_stack["database"] == "SQLite"


def test_planner_is_instructed_to_create_cli_only_projects():
    prompt = planner_user_prompt(
        "CLI Demo",
        "Build a small command line task manager for local use.",
        {"frontend": "None (CLI only)", "backend": "Python CLI", "database": "SQLite"},
        [],
    )
    assert "None (CLI only)" in prompt
    assert "do not include frontend/UI implementation tasks" in prompt
    assert "no web frontend" in PLANNER_SYSTEM_PROMPT.lower()


def test_coder_is_forbidden_from_generating_frontends():
    assert "CLI-ONLY PRODUCT POLICY (MANDATORY)" in CODER_SYSTEM_PROMPT
    assert "Do not generate Streamlit" in CODER_SYSTEM_PROMPT
    assert "terminal interface" in CODER_SYSTEM_PROMPT
