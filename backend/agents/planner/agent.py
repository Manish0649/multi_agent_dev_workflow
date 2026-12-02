
from backend.llm import invoke_structured
from backend.config import get_settings
from backend.schemas import DevelopmentPlan

from backend.agents.planner.prompts import (
    PLANNER_SYSTEM_PROMPT,
    planner_user_prompt,
)


def create_plan(
    name: str,
    story: str,
    stack: dict,
    constraints: list[str],
) -> DevelopmentPlan:

    result = invoke_structured(
        DevelopmentPlan,
        PLANNER_SYSTEM_PROMPT,
        planner_user_prompt(
            name,
            story,
            stack,
            constraints,
        ),
        max_completion_tokens=get_settings().planner_max_output_tokens,
    )

    validate_task_dependencies(result)

    return result


def validate_task_dependencies(
    plan: DevelopmentPlan,
) -> None:

    ids = {task.id for task in plan.tasks}

    if len(ids) != len(plan.tasks):
        raise ValueError(
            "Planner returned duplicate task IDs."
        )

    for task in plan.tasks:

        missing = set(task.dependencies) - ids

        if missing:
            raise ValueError(
                f"Task {task.id} references unknown "
                f"dependencies: {sorted(missing)}"
            )

        if task.id in task.dependencies:
            raise ValueError(
                f"Task {task.id} cannot depend on itself."
            )
