"""Bounded adaptive mock-interview workflow using LangGraph and LangChain."""

from typing import Any, Dict, List, Literal, Optional

from typing_extensions import TypedDict
from langchain_core.runnables import RunnableLambda
from langgraph.graph import END, START, StateGraph

from services.evaluation_service import EvaluationService, evaluation_service


class InterviewWorkflowState(TypedDict, total=False):
    session_id: str
    question_id: str
    user_answer: str
    question: Dict[str, Any]
    questions: List[Dict[str, Any]]
    current_index: int
    total_questions: int
    evaluation: Dict[str, Any]
    next_action: str
    next_question: Optional[Dict[str, Any]]
    next_index: int
    status: str
    follow_up_reason: str
    attempt_number: int
    attempts_remaining: int
    needs_review: bool


class AdaptiveInterviewWorkflow:
    """Evaluate one answer and choose a bounded next interview action."""

    def __init__(self, evaluator: Optional[EvaluationService] = None):
        self.evaluator = evaluator or evaluation_service
        # RunnableLambda gives the provider boundary a LangChain-compatible
        # interface while keeping evaluation deterministic and injectable.
        self._evaluation_runnable = RunnableLambda(self._evaluate_payload)
        self.graph = self._build_graph()

    def _evaluate_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self.evaluator.evaluate_answer(
            question_id=payload["question_id"],
            user_answer=payload["user_answer"],
            session_id=payload.get("session_id"),
        )

    def _evaluate_answer(self, state: InterviewWorkflowState) -> Dict[str, Any]:
        evaluation = self._evaluation_runnable.invoke({
            "question_id": state["question_id"],
            "user_answer": state["user_answer"],
            "session_id": state.get("session_id"),
        })
        return {"evaluation": evaluation}

    def _route_answer(self, state: InterviewWorkflowState) -> Dict[str, Any]:
        evaluation = state.get("evaluation", {})
        score = float(evaluation.get("overall_score", 0.0))
        missing = evaluation.get("missing_concepts", [])
        is_weak = score < 6.0 or bool(missing)
        current_index = state.get("current_index", 0)
        total_questions = state.get("total_questions", len(state.get("questions", [])))

        if current_index + 1 >= total_questions:
            if is_weak and state.get("attempt_number", 1) >= 3:
                return {
                    "next_action": "complete",
                    "needs_review": True,
                    "follow_up_reason": "Three attempts used. Review the model explanation after this interview.",
                }
            return {"next_action": "complete"}
        if is_weak and state.get("attempt_number", 1) >= 3:
            return {
                "next_action": "advance",
                "needs_review": True,
                "follow_up_reason": "Three attempts used. This topic has been marked for review.",
            }
        if is_weak:
            return {
                "next_action": "follow_up",
                "follow_up_reason": "Target the concepts that were missed or weakly explained.",
            }
        return {"next_action": "advance"}

    def _advance(self, state: InterviewWorkflowState) -> Dict[str, Any]:
        next_index = state.get("current_index", 0) + 1
        questions = state.get("questions", [])
        return {
            "next_index": next_index,
            "next_question": questions[next_index] if next_index < len(questions) else None,
            "status": "in_progress",
            "needs_review": state.get("needs_review", False),
        }

    def _follow_up(self, state: InterviewWorkflowState) -> Dict[str, Any]:
        questions = state.get("questions", [])
        current_index = state.get("current_index", 0)
        return {
            "next_index": current_index,
            "next_question": questions[current_index] if current_index < len(questions) else None,
            "status": "in_progress",
        }

    def _complete(self, state: InterviewWorkflowState) -> Dict[str, Any]:
        return {
            "next_index": state.get("current_index", 0),
            "next_question": None,
            "status": "completed",
            "needs_review": state.get("needs_review", False),
        }

    def _build_graph(self):
        workflow = StateGraph(InterviewWorkflowState)
        workflow.add_node("evaluate_answer", self._evaluate_answer)
        workflow.add_node("route_answer", self._route_answer)
        workflow.add_node("advance", self._advance)
        workflow.add_node("follow_up", self._follow_up)
        workflow.add_node("complete", self._complete)
        workflow.add_edge(START, "evaluate_answer")
        workflow.add_edge("evaluate_answer", "route_answer")
        workflow.add_conditional_edges(
            "route_answer",
            lambda state: state.get("next_action", "complete"),
            {
                "advance": "advance",
                "follow_up": "follow_up",
                "complete": "complete",
            },
        )
        workflow.add_edge("advance", END)
        workflow.add_edge("follow_up", END)
        workflow.add_edge("complete", END)
        return workflow.compile()

    def process_answer(self, state: InterviewWorkflowState) -> InterviewWorkflowState:
        """Run one bounded workflow turn and return the updated state."""
        return self.graph.invoke(state)


adaptive_interview_workflow = AdaptiveInterviewWorkflow()
