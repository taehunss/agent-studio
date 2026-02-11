"""
LangGraph 기초 #3: Gemini LLM을 연결한 간단한 챗봇

실행:
  source .venv/bin/activate
  python langgraph/01_basics/chatbot_with_llm.py
"""

import os
import sys
from typing import Annotated

from dotenv import load_dotenv
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from models import get_llm

load_dotenv()


class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = get_llm("fast")  # gemini-2.5-flash — 가성비 최고


def chatbot(state: State) -> dict:
    response = llm.invoke(state["messages"])
    return {"messages": [response]}


graph_builder = StateGraph(State)
graph_builder.add_node("chatbot", chatbot)
graph_builder.add_edge(START, "chatbot")
graph_builder.add_edge("chatbot", END)
graph = graph_builder.compile()

if __name__ == "__main__":
    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY가 설정되지 않았습니다. .env 파일을 확인하세요.")
        raise SystemExit(1)

    print("=== LangGraph 챗봇 - Gemini 2.5 Flash (종료: quit) ===\n")

    messages = []
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit", "q"):
            print("챗봇을 종료합니다.")
            break
        if not user_input:
            continue

        result = graph.invoke({"messages": messages + [("user", user_input)]})
        messages = result["messages"]
        print(f"AI: {messages[-1].content}\n")
