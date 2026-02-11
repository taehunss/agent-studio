"""
LangGraph 기초 #2: 조건부 엣지 (Conditional Edge)

에이전트의 핵심 = 조건에 따라 다른 경로로 분기하는 것
이 예제에서는 사용자 입력에 따라 다른 노드로 라우팅합니다.
"""

from typing import Literal, TypedDict
from langgraph.graph import StateGraph, START, END


class State(TypedDict):
    query: str
    category: str
    response: str


def classify(state: State) -> dict:
    """사용자 쿼리를 분류한다 (실제로는 LLM이 할 일)"""
    query = state["query"].lower()
    if "코드" in query or "프로그래밍" in query or "버그" in query:
        category = "coding"
    elif "추천" in query or "뭐가 좋" in query:
        category = "recommendation"
    else:
        category = "general"
    return {"category": category}


def route(state: State) -> Literal["handle_coding", "handle_recommendation", "handle_general"]:
    """분류 결과에 따라 라우팅"""
    mapping = {
        "coding": "handle_coding",
        "recommendation": "handle_recommendation",
        "general": "handle_general",
    }
    return mapping[state["category"]]


def handle_coding(state: State) -> dict:
    return {"response": f"[코딩 도우미] '{state['query']}'에 대해 코드 관련 도움을 드리겠습니다."}


def handle_recommendation(state: State) -> dict:
    return {"response": f"[추천 엔진] '{state['query']}'에 대해 추천해 드리겠습니다."}


def handle_general(state: State) -> dict:
    return {"response": f"[일반 응답] '{state['query']}'에 대해 답변 드리겠습니다."}


# 그래프 구성
graph_builder = StateGraph(State)

graph_builder.add_node("classify", classify)
graph_builder.add_node("handle_coding", handle_coding)
graph_builder.add_node("handle_recommendation", handle_recommendation)
graph_builder.add_node("handle_general", handle_general)

graph_builder.add_edge(START, "classify")
graph_builder.add_conditional_edges("classify", route)
graph_builder.add_edge("handle_coding", END)
graph_builder.add_edge("handle_recommendation", END)
graph_builder.add_edge("handle_general", END)

graph = graph_builder.compile()

if __name__ == "__main__":
    test_queries = [
        "파이썬 코드에서 버그를 찾아줘",
        "좋은 AI 책 뭐가 좋을까?",
        "오늘 날씨 어때?",
    ]

    print("=== 조건부 라우팅 예제 ===\n")
    for query in test_queries:
        result = graph.invoke({"query": query, "category": "", "response": ""})
        print(f"  입력: {query}")
        print(f"  분류: {result['category']}")
        print(f"  응답: {result['response']}")
        print()
