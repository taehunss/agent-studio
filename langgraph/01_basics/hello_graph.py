"""
LangGraph 기초 #1: 가장 단순한 그래프 만들기

LangGraph의 핵심 개념:
- State: 그래프를 통해 흐르는 데이터
- Node: 상태를 변환하는 함수
- Edge: 노드 간 연결 (조건부 가능)
"""

from typing import TypedDict
from langgraph.graph import StateGraph, START, END


# 1. State 정의 - 그래프를 통해 흐르는 데이터 구조
class State(TypedDict):
    messages: list[str]
    step_count: int


# 2. Node 정의 - 각 노드는 State를 받아 업데이트할 부분을 반환
def greet(state: State) -> dict:
    return {
        "messages": state["messages"] + ["안녕하세요! LangGraph 학습을 시작합니다."],
        "step_count": state["step_count"] + 1,
    }


def explain(state: State) -> dict:
    return {
        "messages": state["messages"] + ["LangGraph는 LLM 에이전트를 그래프로 구성하는 프레임워크입니다."],
        "step_count": state["step_count"] + 1,
    }


def summarize(state: State) -> dict:
    return {
        "messages": state["messages"] + [f"총 {state['step_count'] + 1}단계를 거쳤습니다. 학습 완료!"],
        "step_count": state["step_count"] + 1,
    }


# 3. 그래프 구성
graph_builder = StateGraph(State)

# 노드 추가
graph_builder.add_node("greet", greet)
graph_builder.add_node("explain", explain)
graph_builder.add_node("summarize", summarize)

# 엣지 연결: START -> greet -> explain -> summarize -> END
graph_builder.add_edge(START, "greet")
graph_builder.add_edge("greet", "explain")
graph_builder.add_edge("explain", "summarize")
graph_builder.add_edge("summarize", END)

# 4. 그래프 컴파일
graph = graph_builder.compile()

# 5. 실행
if __name__ == "__main__":
    result = graph.invoke({"messages": [], "step_count": 0})

    print("=== LangGraph 기본 실행 결과 ===\n")
    for i, msg in enumerate(result["messages"], 1):
        print(f"  [{i}] {msg}")
    print(f"\n  총 단계: {result['step_count']}")
