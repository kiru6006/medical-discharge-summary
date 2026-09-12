import time
import logging
from langgraph.graph import StateGraph, START, END
from agents.workflows.state import DischargeWorkflowState
from agents.nodes.node_01_pii_strip import node_01_pii_strip
from agents.nodes.node_02_classify import node_02_classify
from agents.nodes.node_03_extract import node_03_extract
from agents.nodes.node_04_reconcile import node_04_reconcile
from agents.nodes.node_05_timeline import node_05_timeline
from agents.nodes.node_06_risk_scores import node_06_risk_scores
from agents.nodes.node_07_summarize import node_07_summarize
from agents.nodes.node_08_evidence import node_08_evidence
from agents.nodes.node_09_quality_check import node_09_quality_check
from agents.nodes.node_10_pii_reinsert import node_10_pii_reinsert

logger = logging.getLogger(__name__)


class PipelineBreakError(Exception):
    """Raised when an assertion fails or the clinical extraction pipeline breaks."""
    def __init__(self, message: str, node: str = "unknown"):
        self.message = message
        self.node = node
        super().__init__(f"Pipeline broken at {node}: {message}")


def verify_pipeline_state(state: DischargeWorkflowState, current_node: str):
    """Called at entry of each node. Raises PipelineBreakError if pipeline state is invalid."""
    if current_node == "node_02_classify":
        sanitized = state.get("sanitized_texts", [])
        if not sanitized or all(len(t.strip()) < 20 for t in sanitized):
            raise PipelineBreakError("No meaningful text available for classification.", current_node)

    elif current_node == "node_03_extract":
        if not state.get("sanitized_texts"):
            raise PipelineBreakError("No text input to extract from.", current_node)

    elif current_node == "node_07_summarize":
        extracted = state.get("extracted_data", [])
        raw_texts = state.get("raw_texts", [])
        # If no documents uploaded and no data
        if not extracted and not raw_texts:
            raise PipelineBreakError("No clinical data available for summary generation.", current_node)

    elif current_node == "node_08_evidence":
        if not state.get("summary_sections"):
            raise PipelineBreakError("No summary sections generated to link evidence to.", current_node)


def wrapped_node(node_name, node_fn):
    """Wrapper that verifies state assertion before running the node."""
    def _runner(state: DischargeWorkflowState):
        logger.info(f"--> Entering LangGraph Node: {node_name}")
        verify_pipeline_state(state, node_name)
        result = node_fn(state)
        logger.info(f"<-- Exited LangGraph Node: {node_name}")
        return result
    return _runner


def create_discharge_workflow():
    """Build and compile the Cardiology Discharge Summary LangGraph pipeline with state verifications."""
    workflow = StateGraph(DischargeWorkflowState)

    # Register Nodes with state verification wrappers
    workflow.add_node("node_01_pii_strip", wrapped_node("node_01_pii_strip", node_01_pii_strip))
    workflow.add_node("node_02_classify", wrapped_node("node_02_classify", node_02_classify))
    workflow.add_node("node_03_extract", wrapped_node("node_03_extract", node_03_extract))
    workflow.add_node("node_04_reconcile", wrapped_node("node_04_reconcile", node_04_reconcile))
    workflow.add_node("node_05_timeline", wrapped_node("node_05_timeline", node_05_timeline))
    workflow.add_node("node_06_risk_scores", wrapped_node("node_06_risk_scores", node_06_risk_scores))
    workflow.add_node("node_07_summarize", wrapped_node("node_07_summarize", node_07_summarize))
    workflow.add_node("node_08_evidence", wrapped_node("node_08_evidence", node_08_evidence))
    workflow.add_node("node_09_quality_check", wrapped_node("node_09_quality_check", node_09_quality_check))
    workflow.add_node("node_10_pii_reinsert", wrapped_node("node_10_pii_reinsert", node_10_pii_reinsert))

    # Define execution edges
    workflow.add_edge(START, "node_01_pii_strip")
    workflow.add_edge("node_01_pii_strip", "node_02_classify")
    workflow.add_edge("node_02_classify", "node_03_extract")
    workflow.add_edge("node_03_extract", "node_04_reconcile")
    workflow.add_edge("node_04_reconcile", "node_05_timeline")
    workflow.add_edge("node_05_timeline", "node_06_risk_scores")
    workflow.add_edge("node_06_risk_scores", "node_07_summarize")
    workflow.add_edge("node_07_summarize", "node_08_evidence")
    workflow.add_edge("node_08_evidence", "node_09_quality_check")
    workflow.add_edge("node_09_quality_check", "node_10_pii_reinsert")
    workflow.add_edge("node_10_pii_reinsert", END)

    return workflow.compile()


# Singleton compiled graph
discharge_graph = create_discharge_workflow()


def run_discharge_pipeline(initial_state: DischargeWorkflowState) -> DischargeWorkflowState:
    """Execute the compiled LangGraph workflow with timing metrics."""
    start_time = time.time()
    result = discharge_graph.invoke(initial_state)
    elapsed = round(time.time() - start_time, 2)
    result["processing_time_seconds"] = elapsed
    return result

