from langgraph.graph import StateGraph, START, END
from backend.orchestration.states import WorkflowState

def mark_plan_ready(state: WorkflowState) -> dict:
    return {"final_status": "PLAN_READY"}

def build_workflow():
    graph = StateGraph(WorkflowState)
    graph.add_node("plan_ready", mark_plan_ready)
    graph.add_edge(START, "plan_ready")
    graph.add_edge("plan_ready", END)
    return graph.compile()

workflow_graph = build_workflow()
