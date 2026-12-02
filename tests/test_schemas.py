from backend.schemas import DevelopmentPlan, DevelopmentTask

def test_development_plan_schema_accepts_valid_plan():
    plan = DevelopmentPlan(project_name="Demo", problem_summary="Small demo",
        architecture="Single service", technology_stack={"frontend": "Streamlit", "backend": "FastAPI", "database": "SQLite"},
        functional_requirements=["Create item"], project_structure=["backend/main.py"],
        tasks=[DevelopmentTask(id="T1", name="Create API", description="Build API")],
        testing_strategy=["pytest"], acceptance_criteria=["API responds"])
    assert plan.tasks[0].id == "T1"
