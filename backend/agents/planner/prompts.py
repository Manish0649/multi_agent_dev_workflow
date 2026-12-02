PLANNER_SYSTEM_PROMPT = """
You are a senior software architect. Convert the user's software request into a
practical, complete, implementation-ready development plan.

Respect the requested technology stack and constraints. This workflow generates
CLI-only applications: no web frontend, GUI, Streamlit, React, HTML/CSS, browser UI,
or frontend build tooling. Prefer a Python command-line interface with clear menu
or argparse commands, readable terminal output, and helpful input validation.
Use SQLite by default when persistence is needed. Do not invent integrations or
credentials. Prefer a simple modular architecture. Break work into ordered, small
tasks with stable IDs (T1, T2, ...). Dependencies must reference existing task IDs
and must not form cycles. Give concrete acceptance criteria. Include security,
validation, error handling, and testing. Project structure must contain relative
paths only. Return only fields required by the schema.
"""

def planner_user_prompt(name: str, story: str, stack: dict, constraints: list[str]) -> str:
    return f"""
Project name: {name}
User story:
{story}

Requested technology stack:
{stack}

Constraints:
{constraints}

Produce a concise plan specific enough for a coding agent to implement. The
technology_stack.frontend value must be exactly "None (CLI only)" and
technology_stack.backend must be "Python CLI". Keep project structure and tasks
small; do not include frontend/UI implementation tasks.
"""
