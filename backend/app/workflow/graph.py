
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from app.workflow.state import SimulationState
from app.workflow.router import route_after_classification

from app.workflow.nodes.classifier import classifier_node
from app.workflow.nodes.emotion import emotion_node
from app.workflow.nodes.margaret import margaret_node
from app.workflow.nodes.distress import distress_node
from app.workflow.nodes.failure import failure_node


# Create graph builder
builder = StateGraph(SimulationState)


# Register nodes
builder.add_node("classifier", classifier_node)
builder.add_node("emotion", emotion_node)
builder.add_node("margaret", margaret_node)
builder.add_node("distress", distress_node)
builder.add_node("failure", failure_node)


# Starting point
builder.add_edge(START, "classifier")


# Conditional routing
builder.add_conditional_edges(
    "classifier",
    route_after_classification,
    {
        "failure": "failure",
        "distress": "distress",
        "emotion": "emotion"
    }
)


# Normal conversation flow
builder.add_edge("emotion", "margaret")
builder.add_edge("margaret", END)


# Safety and failure paths
builder.add_edge("distress", END)
builder.add_edge("failure", END)


# Conversation memory
memory = InMemorySaver()


# Compile workflow
graph = builder.compile(
    checkpointer=memory
)
