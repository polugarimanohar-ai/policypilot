"""The LangGraph agent.

    retrieve -> grade -> generate -> END           (passages are sufficient)
                      -> rewrite -> retrieve   (insufficient, up to N rewrites)
                      -> abstain -> END        (rewrites exhausted)

The agent checks its own retrieval quality, reformulates the query when needed, and
refuses to answer (instead of hallucinating) when the documents don't contain the answer.
"""
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from .llm import LLM
from .retrieval import Hit, HybridRetriever

ABSTAIN_MESSAGE = "I couldn't find that in the provided documents."


class AgentState(TypedDict, total=False):
    question: str
    query: str
    docs: list[Hit]
    attempts: int
    relevant: bool
    answer: str
    grounded: bool
    trace: list[str]


def build_graph(retriever: HybridRetriever, llm: LLM, top_k: int = 4, max_rewrites: int = 2):
    def log(state: AgentState, message: str) -> list[str]:
        return state.get("trace", []) + [message]

    def retrieve(state: AgentState) -> AgentState:
        query = state.get("query") or state["question"]
        hits = retriever.search(query, k=top_k)
        return {"query": query, "docs": hits, "trace": log(state, f"retrieve: '{query}' -> {len(hits)} chunks")}

    def grade(state: AgentState) -> AgentState:
        ok = bool(state["docs"]) and llm.grade(state["question"], state["docs"])
        return {"relevant": ok, "trace": log(state, f"grade: passages {'sufficient' if ok else 'insufficient'}")}

    def rewrite(state: AgentState) -> AgentState:
        new_query = llm.rewrite(state["question"], state["query"])
        attempts = state.get("attempts", 0) + 1
        return {"query": new_query, "attempts": attempts, "trace": log(state, f"rewrite #{attempts}: '{new_query}'")}

    def generate(state: AgentState) -> AgentState:
        return {
            "answer": llm.answer(state["question"], state["docs"]),
            "grounded": True,
            "trace": log(state, "generate: answered from retrieved passages"),
        }

    def abstain(state: AgentState) -> AgentState:
        return {"answer": ABSTAIN_MESSAGE, "grounded": False, "trace": log(state, "abstain: no supporting evidence")}

    def route(state: AgentState) -> str:
        if state["relevant"]:
            return "generate"
        return "rewrite" if state.get("attempts", 0) < max_rewrites else "abstain"

    graph = StateGraph(AgentState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("grade", grade)
    graph.add_node("rewrite", rewrite)
    graph.add_node("generate", generate)
    graph.add_node("abstain", abstain)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_conditional_edges("grade", route, {"generate": "generate", "rewrite": "rewrite", "abstain": "abstain"})
    graph.add_edge("rewrite", "retrieve")
    graph.add_edge("generate", END)
    graph.add_edge("abstain", END)
    return graph.compile()
