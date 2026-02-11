# Tool Use & Function Calling: AI Agent의 손과 발

## 1. Tool Use란 무엇인가?

**Tool Use = LLM이 자신의 능력 밖의 일을 외부 함수/API로 처리하게 하는 메커니즘**

LLM은 기본적으로 텍스트만 생성합니다. 하지만 Agent가 실제 의미 있는 일을 하려면:
- 계산 수행
- 데이터베이스 조회
- 외부 API 호출
- 파일 시스템 접근

이런 작업들이 필요합니다. **Tool Use**는 LLM이 "내가 이 작업이 필요하다"고 선언하면, 우리가 그 작업을 실행해주고 결과를 LLM에게 다시 전달하는 구조입니다.

```mermaid
graph LR
    LLM["LLM<br/>입력 분석"]
    LLM -->|"tool_call 선언<br/>함수명, 파라미터"| Executor["Executor<br/>실제 함수 실행"]
    Executor -->|"결과 반환"| LLM
    LLM -->|"최종 답변"| User["사용자"]
```

---

## 2. Tool Definition: 도구를 정의하는 법

### 2.1 Python 함수로 정의 (가장 간단)

```python
def add(a: int, b: int) -> int:
    """두 수를 더합니다."""
    return a + b

def search_wikipedia(query: str) -> str:
    """Wikipedia에서 검색합니다."""
    import requests
    # 실제 구현...
    return results
```

**핵심:**
- 타입 힌트 필수 (LLM이 파라미터 타입을 알아야 함)
- Docstring 필수 (LLM이 도구 설명을 읽음)
- 반환값은 JSON 직렬화 가능해야 함

### 2.2 LangChain의 @tool 데코레이터

```python
from langchain_core.tools import tool

@tool
def multiply(a: int, b: int) -> int:
    """두 수를 곱합니다.

    Args:
        a: 첫 번째 수
        b: 두 번째 수

    Returns:
        곱셈 결과
    """
    return a * b
```

**장점:**
- 자동으로 스키마 생성
- LLM이 읽기 좋은 형식으로 변환

### 2.3 구조화된 Tool 클래스 (복잡한 도구)

```python
from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

class CalculatorInput(BaseModel):
    expression: str = Field(description="평가할 수학 식")

class CalculatorTool(BaseTool):
    name = "calculator"
    description = "수학 식을 계산합니다"
    args_schema = CalculatorInput

    def _run(self, expression: str) -> str:
        try:
            result = eval(expression)
            return str(result)
        except Exception as e:
            return f"에러: {str(e)}"
```

**장점:**
- 복잡한 파라미터 검증
- 에러 처리 명확
- 대규모 시스템에 적합

---

## 3. Tool Schema: LLM이 이해하는 도구 정의

LLM에게 도구를 알려주려면 **JSON Schema** 형식이 필요합니다.

```json
{
  "type": "function",
  "function": {
    "name": "search_wikipedia",
    "description": "Wikipedia에서 주제를 검색하여 요약을 반환합니다",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "검색할 주제"
        },
        "language": {
          "type": "string",
          "description": "검색 언어 (기본값: 'en')",
          "enum": ["en", "ko", "ja"]
        }
      },
      "required": ["query"]
    }
  }
}
```

**LangChain 자동 생성:**

```python
from langchain_core.tools import tool

@tool
def search_wikipedia(query: str, language: str = "en") -> str:
    """Wikipedia에서 주제를 검색합니다.

    Args:
        query: 검색할 주제
        language: 검색 언어 (en, ko, ja)
    """
    pass

# 자동으로 위와 같은 스키마 생성!
print(search_wikipedia.args_schema.model_json_schema())
```

---

## 4. Tool Binding: LLM과 도구 연결

### 4.1 기본 Tool Binding

```python
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool

@tool
def calculate(operation: str, a: float, b: float) -> float:
    """간단한 계산을 수행합니다.

    Args:
        operation: '+', '-', '*', '/' 중 하나
        a: 첫 번째 수
        b: 두 번째 수
    """
    if operation == '+':
        return a + b
    elif operation == '-':
        return a - b
    elif operation == '*':
        return a * b
    elif operation == '/':
        return a / b
    return None

# LLM에 도구 바인딩
llm = ChatOpenAI(model="gpt-4o")
tools = [calculate]

# 도구 바인딩
llm_with_tools = llm.bind_tools(tools)

# 사용
response = llm_with_tools.invoke("25 * 4는 뭐야?")
print(response.tool_calls)
# [{'name': 'calculate', 'args': {'operation': '*', 'a': 25, 'b': 4}}]
```

### 4.2 LangGraph에서 Tool Binding

```python
from langgraph.prebuilt import create_react_agent

tools = [calculate, search_wikipedia, get_weather]

# create_react_agent가 자동으로 처리
agent = create_react_agent(
    model=ChatOpenAI(model="gpt-4o"),
    tools=tools,
)

result = agent.invoke({
    "messages": [("user", "25 * 4는?")]
})
```

---

## 5. Tool Calling Flow: 도구 호출의 전체 흐름

```mermaid
graph TD
    User["사용자<br/>25 * 4는?"]
    User -->|메시지| Agent["Agent Node<br/>LLM 추론"]

    Agent -->|"tool_calls 생성<br/>calculate(25, 4)"| Decision{tool_calls<br/>있는가?}

    Decision -->|"Yes"| ToolExecutor["Tool Executor<br/>함수 실행<br/>result = 100"]
    Decision -->|"No"| End["END<br/>최종 답변 반환"]

    ToolExecutor -->|"ToolMessage 생성<br/>result: 100"| Agent

    Agent -->|"최종 답변 생성"| End

    style Agent fill:#4A90D9,color:#fff
    style ToolExecutor fill:#F5A623,color:#fff
    style Decision fill:#7B68EE,color:#fff
```

**상세 단계:**

1. **Agent 노드:** LLM이 메시지 + 도구 정의를 받음
2. **Tool Call 생성:** LLM이 `{"name": "calculate", "args": {"operation": "*", "a": 25, "b": 4}}` 반환
3. **Tool Executor:** 해당 함수 실행, 결과 얻음 (100)
4. **ToolMessage:** 결과를 ToolMessage로 래핑
5. **Agent 재실행:** 결과를 받은 LLM이 최종 답변 생성
6. **루프 종료:** tool_calls가 없으면 END

---

## 6. Parameter Validation: 파라미터 검증

### 6.1 Pydantic으로 강타입 검증

```python
from pydantic import BaseModel, Field, validator
from langchain_core.tools import tool

class SearchParams(BaseModel):
    query: str = Field(..., description="검색 쿼리", min_length=1, max_length=200)
    max_results: int = Field(default=5, ge=1, le=20, description="최대 결과 수")
    language: str = Field(default="ko", description="검색 언어")

    @validator('language')
    def validate_language(cls, v):
        if v not in ['ko', 'en', 'ja']:
            raise ValueError('언어는 ko, en, ja 중 하나여야 합니다')
        return v

@tool
def search(params: SearchParams) -> str:
    """검색을 수행합니다."""
    # Pydantic이 자동으로 검증함
    return f"{params.query}를 {params.language}로 검색..."

# 사용
result = search({"query": "파이썬", "max_results": 10, "language": "ko"})
```

### 6.2 LLM의 파라미터 생성 검증

```python
from langchain_core.tools import tool
from typing import Annotated

@tool
def divide(
    a: Annotated[float, "피제수"],
    b: Annotated[float, "제수, 0이 아닌 수"]
) -> float:
    """두 수를 나눕니다."""
    if b == 0:
        raise ValueError("0으로 나눌 수 없습니다")
    return a / b

# LLM이 0으로 나누도록 하려고 하면?
# → Annotated의 설명이 LLM이 0으로 나누지 않도록 유도
# → 검증 실패 시 에러 반환, Agent가 다시 시도
```

---

## 7. Error Handling: 도구 실행 실패 처리

### 7.1 도구 내부 에러 처리

```python
@tool
def fetch_user_data(user_id: int) -> dict:
    """사용자 데이터를 조회합니다."""
    try:
        # DB 조회
        user = database.get_user(user_id)
        if not user:
            return {"error": f"User {user_id} not found"}
        return {"success": True, "data": user}
    except ConnectionError:
        return {"error": "Database connection failed", "retry": True}
    except Exception as e:
        return {"error": str(e), "retry": False}
```

### 7.2 Agent 수준 에러 처리

```python
from langgraph.graph import StateGraph, START, END
from typing import Annotated, TypedDict
from langchain_core.messages import HumanMessage, ToolMessage

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    tool_error_count: int = 0

def tool_executor_node(state: AgentState):
    """도구 실행 + 에러 처리"""
    last_message = state["messages"][-1]

    for tool_call in last_message.tool_calls:
        try:
            tool = tools_dict[tool_call["name"]]
            result = tool.invoke(tool_call["args"])

            tool_message = ToolMessage(
                content=str(result),
                tool_call_id=tool_call["id"]
            )
        except Exception as e:
            # 도구 실행 실패
            tool_message = ToolMessage(
                content=f"Error: {str(e)}. 다른 방법을 시도해주세요.",
                tool_call_id=tool_call["id"],
                is_error=True
            )
            state["tool_error_count"] += 1

        state["messages"].append(tool_message)

    return state

def should_retry(state: AgentState) -> str:
    """도구 에러 수에 따라 재시도 여부 결정"""
    if state["tool_error_count"] > 3:
        return "fallback"  # Fallback 전략으로 전환
    return "agent"  # 다시 Agent에게
```

### 7.3 Fallback Strategy

```python
def agent_node(state: AgentState):
    """LLM Agent"""
    response = llm.invoke(state["messages"])
    return {"messages": [response]}

def fallback_node(state: AgentState):
    """도구 실패 시 대체 응답"""
    return {
        "messages": [
            HumanMessage(
                content="죄송합니다. 도구 사용에 실패했습니다. 일반적인 답변을 드리겠습니다."
            )
        ]
    }

# 그래프 구성
graph = StateGraph(AgentState)
graph.add_node("agent", agent_node)
graph.add_node("tools", tool_executor_node)
graph.add_node("fallback", fallback_node)

graph.add_edge(START, "agent")
graph.add_conditional_edges(
    "agent",
    lambda state: "tools" if state["messages"][-1].tool_calls else "end",
    {"tools": "tools", "end": END}
)
graph.add_conditional_edges(
    "tools",
    should_retry,
    {"agent": "agent", "fallback": "fallback"}
)
graph.add_edge("fallback", END)

compiled_graph = graph.compile()
```

---

## 8. Advanced Tool Features

### 8.1 Async Tools (비동기 도구)

```python
import asyncio
from langchain_core.tools import tool

@tool
async def async_search(query: str) -> str:
    """비동기 검색 (병렬로 여러 도구 실행 시 효율적)"""
    await asyncio.sleep(1)  # API 호출 시뮬레이션
    return f"'{query}' 검색 결과"

@tool
async def async_fetch_weather(city: str) -> dict:
    """비동기 날씨 조회"""
    await asyncio.sleep(0.5)
    return {"city": city, "temp": 25, "condition": "sunny"}

# 비동기 Agent 실행
async def run_async_agent():
    result = await agent.ainvoke({"messages": [("user", "서울 날씨와 뉴스를 알려줘")]})
    return result
```

### 8.2 Tool with State (도구가 상태 접근)

```python
def create_tools_with_context(state: AgentState):
    """도구가 현재 상태에 접근할 수 있도록"""

    @tool
    def get_user_history() -> str:
        """사용자의 이전 대화 히스토리 조회"""
        # state에서 user_id 가져옴
        user_id = state.get("user_id")
        # 데이터베이스에서 조회
        return f"User {user_id}의 이전 질문들..."

    @tool
    def save_result(key: str, value: str) -> str:
        """현재 상태에 결과 저장"""
        state["results"][key] = value
        return f"'{key}'에 결과를 저장했습니다"

    return [get_user_history, save_result]

# 사용
def agent_node(state: AgentState):
    tools = create_tools_with_context(state)
    llm_with_tools = llm.bind_tools(tools)
    response = llm_with_tools.invoke(state["messages"])
    return {"messages": [response]}
```

### 8.3 Tool Caching (도구 결과 캐싱)

```python
from functools import lru_cache

@lru_cache(maxsize=128)
@tool
def expensive_calculation(n: int) -> int:
    """비용이 많이 드는 계산 (캐시됨)"""
    import time
    time.sleep(2)  # 오래 걸리는 작업
    return n ** 2

# 같은 n으로 다시 호출하면 캐시에서 반환
result1 = expensive_calculation(10)  # 2초 소요
result2 = expensive_calculation(10)  # 즉시 반환
```

---

## 9. Tool Use Best Practices

| 원칙 | 설명 | 예시 |
|---|---|---|
| **명확한 설명** | docstring과 파라미터 설명 필상세하게 | "사용자의 나이를 기반으로 한국 나이를 계산합니다" |
| **단일 책임** | 한 도구는 한 가지 일만 | ❌ calculate_and_save / ✅ calculate, save |
| **빠른 응답** | 오래 걸리는 작업은 비동기로 | @tool async def fetch_large_data() |
| **입력 검증** | Pydantic으로 파라미터 검증 | min_length, max_length, enum 등 |
| **명확한 출력** | 반환값은 JSON 직렬화 가능 | dict, str, int / ❌ object |
| **에러 메시지** | 무엇이 잘못됐는지 명확하게 | "User ID 123 not found" |
| **도구 개수 제한** | 너무 많은 도구는 LLM 혼동 | 5~15개 권장 |

---

## 10. Tool Use 실전 예제

### 완전한 Agent 시스템

```python
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.tools import tool
import json

# 도구 정의
@tool
def search_product(product_name: str, max_results: int = 5) -> str:
    """제품 데이터베이스에서 제품을 검색합니다."""
    db = {
        "laptop": [{"name": "MacBook Pro", "price": 2000}, {"name": "Dell XPS", "price": 1500}],
        "phone": [{"name": "iPhone 15", "price": 1000}, {"name": "Galaxy S24", "price": 900}]
    }
    results = db.get(product_name.lower(), [])[:max_results]
    return json.dumps(results)

@tool
def check_inventory(product_id: str) -> str:
    """재고를 확인합니다."""
    inventory = {
        "MacBook Pro": 5,
        "iPhone 15": 0,
        "Galaxy S24": 12
    }
    count = inventory.get(product_id, 0)
    return f"{product_id}의 현재 재고: {count}개"

@tool
def create_order(product_name: str, quantity: int) -> str:
    """주문을 생성합니다."""
    return f"'{product_name}' {quantity}개 주문이 생성되었습니다. (주문번호: #12345)"

# Agent 생성
tools = [search_product, check_inventory, create_order]

agent = create_react_agent(
    model=ChatOpenAI(model="gpt-4o"),
    tools=tools,
    checkpointer=MemorySaver()
)

# 사용
result = agent.invoke(
    {
        "messages": [
            ("user", "iPhone을 찾고 있어. 재고 있는 거 있으면 2개 주문해줄 수 있어?")
        ]
    },
    config={"configurable": {"thread_id": "user-123"}}
)

print(result["messages"][-1].content)
# "검색 결과 iPhone 15를 찾았고, 현재 재고가 없네요.
#  Galaxy S24가 대신 좋은 선택일 것 같습니다.
#  이것으로 주문 도와드릴까요?"
```

---

## 11. Andrew를 위한 정리

**Tool Use의 핵심:**
1. LLM은 도구를 **선언**만 함 (직접 실행 안 함)
2. Agent가 LLM의 선언을 **해석**해 실제 함수 실행
3. 결과를 LLM에게 **피드백** 해서 최종 답변 생성

**최소 필요한 것:**
- `@tool` 데코레이터로 도구 정의
- `llm.bind_tools(tools)` 또는 `create_react_agent(tools=...)`
- ToolMessage로 결과 처리

**다음 학습:** Prompt Engineering으로 LLM이 도구를 **더 잘 쓰도록** 만드는 법
