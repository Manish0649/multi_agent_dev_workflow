from typing import TypedDict, Any

class WorkflowState(TypedDict, total=False):
    project_id: str
    user_story: str
    project_name: str
    tech_stack: dict[str, str]
    constraints: list[str]
    development_plan: dict[str, Any]
    plan_approved: bool
    project_path: str
    implementation_summary: str
    generated_files: list[str]
    test_results: dict[str, Any]
    review_status: str
    human_feedback: str
    iteration_count: int
    final_status: str
    error: str
