# LangGraph 완전 정복

## 1. LangGraph의 핵심 철학: "왜 쓰는가?"

기존의 LangChain(LCEL)은 `A -> B -> C` 형태의 **단방향(DAG)** 흐름에는 강했지만, **"결과가 마음에 안 들면 다시 A로 돌아가!"** 같은 루프(Loop)를 구현하기는 매우 까다로웠습니다.

LangGraph는 이를 해결하기 위해 다음 세 가지를 핵심으로 삼습니다.

1. **Cycles (순환):** 에이전트가 스스로 수정하고 반복할 수 있게 함.
2. **Persistence (지속성):** 에이전트의 상태를 저장하고 복구함 (체크포인트).
3. **Human-in-the-loop (인간 개입):** 실행 중간에 사람이 개입해 승인하거나 수정함.

```mermaid
graph LR
    subgraph "LangChain (LCEL) - 단방향만 가능"
        A1[Prompt] --> B1[LLM] --> C1[Output]
    end

    subgraph "LangGraph - 순환 + 조건 분기"
        A2[Agent] -->|tool_call| B2[Tools]
        B2 -->|결과 반환| A2
        A2 -->|최종 답변| C2[END]
    end
```

---

## 2. 3대 핵심 구성 요소 (Building Blocks)

아키텍트 관점에서 LangGraph는 딱 3가지만 알면 됩니다.

### ① State (상태)

* **개념:** 에이전트들이 공유하는 **'공통 메모리(Shared Database)'**입니다.
* **백엔드 비유:** 리퀘스트 생명주기 동안 유지되는 `Context` 혹은 `Redux Store`와 같습니다.
* **특징:** 모든 노드는 이 State를 읽고, 업데이트(Overwrite 혹은 Append) 할 수 있습니다.

### ② Nodes (노드)

* **개념:** 실제 작업을 수행하는 **'함수'** 혹은 **'서비스'**입니다.
* **백엔드 비유:** NestJS의 `Service` 메서드 하나하나라고 보시면 됩니다.
* **역할:** 입력을 받아 비즈니스 로직(LLM 호출, DB 조회 등)을 수행하고, 업데이트된 State를 반환합니다.
* **특수 노드:** `START` (진입점)와 `END` (종료점)가 있으며, 모든 그래프는 반드시 이 둘을 가집니다.

### ③ Edges (엣지)

* **개념:** 노드와 노드를 잇는 **'경로(Router)'**입니다.
* **종류:**
  * **Normal Edge:** A가 끝나면 무조건 B로 감.
  * **Conditional Edge:** LLM이 내뱉은 결과에 따라 `if/else` 분기 처리.

```mermaid
graph TD
    S((START)) --> A[Node A<br/>LLM 호출]
    A -->|Normal Edge| B[Node B<br/>DB 조회]
    A -->|Conditional Edge| C[Node C<br/>Tool 실행]
    B --> E((END))
    C --> A
```

---

## 3. StateGraph API: 그래프를 만드는 법

LangGraph의 핵심 클래스인 `StateGraph`로 그래프를 조립하는 4단계 과정입니다.

```mermaid
graph LR
    D[1. State 스키마 정의] --> N[2. Node 등록<br/>add_node]
    N --> E[3. Edge 연결<br/>add_edge /<br/>add_conditional_edges]
    E --> C[4. 컴파일<br/>compile]
    C --> R[실행 가능한<br/>CompiledGraph]
```

| 메서드 | 역할 | 비유 |
|---|---|---|
| `add_node(name, fn)` | 노드(함수) 등록 | NestJS에 Service 메서드 추가 |
| `add_edge(A, B)` | A 끝나면 무조건 B | Express의 `next()` |
| `add_conditional_edges(A, router_fn, mapping)` | A의 결과에 따라 분기 | Express의 `if/else` 미들웨어 |
| `compile(checkpointer=...)` | 실행 가능한 그래프로 변환 | `app.listen()` |

### START와 END 노드

모든 그래프는 **명시적인 진입/종료 지점**이 필요합니다.

```python
from langgraph.graph import StateGraph, START, END

graph.add_edge(START, "first_node")   # 시작점 지정
graph.add_edge("last_node", END)       # 종료점 지정
```

* **START:** `graph.invoke()` 호출 시 가장 먼저 실행될 노드를 결정
* **END:** 워크플로우의 정상 종료를 명시 (무한 루프와 구분)
* 여러 노드가 END로 향할 수 있음 (다중 종료 경로)

---

## 4. Reducer: 상태 업데이트의 전략

State의 각 필드가 **어떻게 업데이트될지** 결정하는 함수입니다.

```mermaid
graph TD
    subgraph "Overwrite - 기본값"
        N1[Node A] -->|"count = 5"| S1["State: count = 5"]
        N2[Node B] -->|"count = 10"| S1
        S1 -->|최종| R1["count = 10<br/>마지막 값이 이김"]
    end

    subgraph "Append - operator.add"
        N3[Node A] -->|"msgs = [안녕]"| S2["State: msgs"]
        N4[Node B] -->|"msgs = [반가워]"| S2
        S2 -->|최종| R2["msgs = [안녕, 반가워]<br/>누적됨"]
    end
```

| Reducer 방식 | 동작 | 사용처 |
|---|---|---|
| **없음 (기본)** | 마지막 값으로 덮어쓰기 | 단순 플래그, 카운터 |
| **`operator.add`** | 리스트 연결 (append) | 메시지 히스토리 |
| **`add_messages`** | 스마트 메시지 병합 (중복/수정 처리) | 채팅 메시지 관리 |
| **커스텀 함수** | 도메인별 병합 로직 | 점수 합산, 투표 집계 등 |

```python
from typing import Annotated, TypedDict
from operator import add
from langgraph.graph import add_messages

class AgentState(TypedDict):
    query: str                                          # 덮어쓰기 (기본)
    messages: Annotated[list, add_messages]             # 스마트 메시지 병합
    search_results: Annotated[list[str], add]           # 리스트 누적
```

---

## 5. ReAct Agent 패턴: LangGraph의 킬러 유스케이스

**ReAct (Reasoning + Acting)** 은 LLM이 "생각하고 → 행동하고 → 관찰하고 → 반복" 하는 자율 에이전트 패턴입니다. LangGraph의 순환 구조가 빛나는 대표 사례입니다.

```mermaid
graph TD
    S((START)) --> Agent

    Agent["Agent Node<br/>LLM에게 질문 + 도구 목록 전달"]
    Agent --> Decision{tool_calls<br/>있는가?}

    Decision -->|Yes| Tools["Tools Node<br/>도구 실행: 검색, DB, API 등"]
    Tools -->|"ToolMessage 반환"| Agent

    Decision -->|No| E((END))

    style Agent fill:#4A90D9,color:#fff
    style Tools fill:#F5A623,color:#fff
    style Decision fill:#7B68EE,color:#fff
```

### 동작 흐름

1. **Agent 노드:** LLM이 현재 메시지를 분석하고 다음 행동을 결정
   * 도구가 필요하면 → `AIMessage(tool_calls=[...])` 반환
   * 충분하면 → 최종 답변 반환
2. **Conditional Edge:** `tool_calls`가 있으면 → Tools 노드로, 없으면 → END
3. **Tools 노드:** 도구를 실제 실행하고 `ToolMessage`로 결과 반환
4. **루프:** 결과를 Agent에게 다시 전달 → 1번으로 돌아감

### Prebuilt Agent

빠르게 시작하려면 `create_react_agent`를 사용할 수 있습니다.

```python
from langgraph.prebuilt import create_react_agent

agent = create_react_agent(
    model=ChatOpenAI(model="gpt-4o"),
    tools=[search_tool, calculator_tool],
    checkpointer=MemorySaver(),        # 상태 저장
)

result = agent.invoke(
    {"messages": [("user", "서울 날씨 알려줘")]},
    config={"configurable": {"thread_id": "user-123"}}
)
```

---

## 6. Conditional Edge 심화: 라우팅의 기술

Conditional Edge는 LangGraph의 **동적 분기 처리**의 핵심입니다.

```mermaid
graph TD
    Classifier["Classifier Node<br/>질문 유형 분류"]
    Classifier --> Router{"route_question()"}

    Router -->|"technical"| TechAgent["기술 에이전트"]
    Router -->|"billing"| BillingAgent["결제 에이전트"]
    Router -->|"general"| GeneralAgent["일반 에이전트"]

    TechAgent --> Merge["응답 합성"]
    BillingAgent --> Merge
    GeneralAgent --> Merge
    Merge --> E((END))
```

```python
def route_question(state: AgentState) -> str:
    """State를 보고 다음 노드 이름을 반환하는 라우터 함수"""
    category = state["category"]
    if category == "technical":
        return "tech_agent"
    elif category == "billing":
        return "billing_agent"
    return "general_agent"

graph.add_conditional_edges(
    "classifier",                    # 출발 노드
    route_question,                  # 라우터 함수
    {                                # 반환값 → 노드 매핑
        "tech_agent": "tech_agent",
        "billing_agent": "billing_agent",
        "general_agent": "general_agent",
    }
)
```

---

## 7. Persistence & Checkpoints: 에이전트의 세이브 포인트

에이전트의 **모든 실행 단계**를 스냅샷으로 저장합니다.

```mermaid
graph LR
    subgraph "Checkpoint Chain"
        CP1["CP #1<br/>Agent 실행 후"] --> CP2["CP #2<br/>Tool 실행 후"]
        CP2 --> CP3["CP #3<br/>Agent 재실행 후"]
        CP3 --> CP4["CP #4<br/>최종 응답"]
    end

    CP2 -.->|"Time Travel<br/>되감기 가능"| CP1
    CP2 -.->|"Fork<br/>다른 경로 탐색"| CP2_fork["CP #2-fork<br/>수정된 상태"]
```

### Checkpointer 종류

| Checkpointer | 저장소 | 사용처 |
|---|---|---|
| `MemorySaver()` | 메모리 (휘발성) | 개발/테스트 |
| `SqliteSaver` | SQLite | 로컬 프로토타입 |
| `PostgresSaver` | PostgreSQL | 프로덕션 |
| `RedisSaver` | Redis | 고성능 프로덕션 |

### Time Travel (시간 여행)

Checkpoint 덕분에 **과거 시점으로 되돌아가** 다시 실행할 수 있습니다.

* **Replay:** 과거 체크포인트에서 같은 상태로 재실행
* **Fork:** 과거 상태를 수정한 뒤 새로운 분기(타임라인)로 실행

```python
# 과거 체크포인트에서 상태를 수정하고 다른 경로로 분기
graph.update_state(
    config={"configurable": {"thread_id": "t1", "checkpoint_id": "cp-2"}},
    values={"messages": [HumanMessage("다른 질문으로 바꿔보자")]}
)
```

**사용 시나리오:**
* 디버깅: 실패 지점에서 상태를 확인하고 수정 후 재실행
* 실험: 같은 지점에서 다른 입력으로 결과 비교
* UX: 사용자가 대화를 되돌려 다른 답변을 받을 수 있게

---

## 8. Human-in-the-loop: 에이전트에 안전장치 달기

에이전트가 중요한 액션을 취하기 전에 **사람의 승인**을 받도록 하는 메커니즘입니다.

```mermaid
graph TD
    S((START)) --> Draft["AI가 처방전 초안 작성"]
    Draft --> Review["interrupt - 의사 승인 대기"]
    Review -->|"승인"| Send["처방전 전송"]
    Review -->|"수정 요청"| Draft
    Send --> E((END))

    style Review fill:#FF6B6B,color:#fff
```

### 두 가지 방법

#### 1. Static Breakpoint (정적 중단)

컴파일 시점에 미리 지정:

```python
graph = builder.compile(
    checkpointer=MemorySaver(),
    interrupt_before=["send_prescription"]  # 이 노드 실행 전 중단
)
```

#### 2. Dynamic Breakpoint - `interrupt()` (동적 중단)

런타임에 조건부로 중단:

```python
from langgraph.types import interrupt

def review_node(state):
    if state["risk_score"] > 0.8:
        # 위험도 높으면 사람 확인 요청
        human_input = interrupt({
            "message": "위험도 높은 거래입니다. 승인하시겠습니까?",
            "transaction": state["transaction"]
        })
        return {"approved": human_input == "yes"}
    return {"approved": True}
```

> **주의:** `interrupt()` 호출 시 노드는 처음부터 다시 실행됩니다 (중간 지점 재개 아님). Checkpointer + thread_id 필수.

---

## 9. Command 객체: 상태 업데이트 + 라우팅을 한 번에

기존에는 **상태 업데이트(Node)**와 **라우팅(Conditional Edge)**이 분리되어 있었습니다. `Command`는 이 둘을 하나로 합칩니다.

```mermaid
graph LR
    subgraph "기존 방식 - 2단계"
        N1[Node<br/>상태만 업데이트] --> CE[Conditional Edge<br/>상태 보고 라우팅]
    end

    subgraph "Command 방식 - 1단계"
        N2["Node<br/>Command: update + goto<br/>상태 업데이트 + 라우팅 동시에"]
    end
```

```python
from langgraph.types import Command

def triage_node(state):
    category = classify(state["query"])

    if category == "urgent":
        return Command(
            update={"priority": "high"},
            goto="escalation_agent"       # 다음 노드를 직접 지정
        )
    return Command(
        update={"priority": "normal"},
        goto="standard_agent"
    )
```

**장점:**
* Edge 정의 없이 노드 내부에서 라우팅 결정 → **Edgeless 워크플로우**
* 런타임 컨텍스트에 따른 유연한 분기
* 복잡한 멀티 에이전트 오케스트레이션이 간결해짐

---

## 10. Multi-Agent 아키텍처: 에이전트의 계층 구조

큰 그래프 안에 작은 그래프(Subgraph)를 넣어 **계층적 멀티 에이전트 시스템**을 구축합니다.

```mermaid
graph TD
    S((START)) --> Manager["Manager Agent<br/>요청 분석 및 분배"]

    Manager -->|"백엔드 작업"| Backend
    Manager -->|"프론트엔드 작업"| Frontend
    Manager -->|"DevOps 작업"| DevOps

    subgraph Backend["Backend Agent - Subgraph"]
        B1[코드 분석] --> B2[코드 생성] --> B3[테스트 작성]
    end

    subgraph Frontend["Frontend Agent - Subgraph"]
        F1[디자인 분석] --> F2[컴포넌트 생성] --> F3[스타일링]
    end

    subgraph DevOps["DevOps Agent - Subgraph"]
        D1[인프라 분석] --> D2[설정 생성]
    end

    Backend --> Aggregator["결과 취합"]
    Frontend --> Aggregator
    DevOps --> Aggregator
    Aggregator --> E((END))
```

### Subgraph의 두 가지 패턴

| 패턴 | 설명 | 사용 시점 |
|---|---|---|
| **공유 스키마** | 부모와 자식이 같은 State 구조 사용 | 단순한 구조, 빠른 연동 |
| **독립 스키마** | 자식이 고유 State를 가짐 (부모와 매핑) | 캡슐화, 재사용성, 팀 분업 |

**Subgraph = 마이크로서비스:** 각 에이전트가 독립적인 상태와 로직을 갖고, 상위 에이전트가 오케스트레이션합니다.

---

## 11. Send API: 동적 병렬 처리 (Map-Reduce)

실행 시점에 **병렬 작업의 수와 내용이 결정**되는 패턴입니다.

```mermaid
graph TD
    S((START)) --> Splitter["Splitter<br/>문서 10개를 분할"]

    Splitter -->|"Send: doc1"| W1["Worker #1"]
    Splitter -->|"Send: doc2"| W2["Worker #2"]
    Splitter -->|"Send: doc3"| W3["Worker #3"]
    Splitter -->|"..."| W4["Worker #N"]

    W1 --> Agg["Aggregator<br/>결과 취합"]
    W2 --> Agg
    W3 --> Agg
    W4 --> Agg
    Agg --> E((END))

    style W1 fill:#4A90D9,color:#fff
    style W2 fill:#4A90D9,color:#fff
    style W3 fill:#4A90D9,color:#fff
    style W4 fill:#4A90D9,color:#fff
```

```python
from langgraph.types import Send

def split_documents(state):
    """문서 수에 따라 동적으로 병렬 작업 생성"""
    return [
        Send("analyze", {"document": doc})
        for doc in state["documents"]
    ]

graph.add_conditional_edges("splitter", split_documents)
```

**핵심:** 병렬 작업 수가 하드코딩이 아닌 런타임 State에 의해 결정됩니다.

---

## 12. Memory: 단기 기억 vs 장기 기억

```mermaid
graph TD
    subgraph "단기 기억 - Thread-Scoped"
        T1["Thread #1<br/>대화 A"] --- CP1["Checkpointer<br/>메시지 히스토리 유지"]
        T2["Thread #2<br/>대화 B"] --- CP2["Checkpointer<br/>메시지 히스토리 유지"]
    end

    subgraph "장기 기억 - Cross-Thread"
        Store["Store<br/>사용자 선호도, 학습된 사실"]
    end

    T1 <-->|"put / get"| Store
    T2 <-->|"put / get"| Store
```

| 구분 | 단기 기억 | 장기 기억 |
|---|---|---|
| **메커니즘** | Checkpointer | Store (InMemoryStore, MongoDB 등) |
| **범위** | 단일 스레드 (thread_id) | 스레드 간 공유 |
| **내용** | 대화 히스토리, 작업 컨텍스트 | 사용자 선호도, 학습된 사실 |
| **수명** | 스레드 종료 시까지 | 영구 |
| **연산** | 자동 (그래프 실행마다 저장) | 명시적 (put, get, search) |

```python
from langgraph.store.memory import InMemoryStore

store = InMemoryStore()

# 장기 기억 저장
store.put(("user", "andrew"), "preferences", {"language": "ko", "style": "concise"})

# 장기 기억 조회
prefs = store.get(("user", "andrew"), "preferences")
```

---

## 13. Streaming: 실시간 출력 제어

LangGraph는 다양한 스트리밍 모드를 제공합니다.

```mermaid
graph LR
    Graph["Graph 실행"] --> V["values<br/>전체 상태 스냅샷"]
    Graph --> U["updates<br/>변경분만"]
    Graph --> M["messages<br/>메시지 토큰 단위"]
    Graph --> C["custom<br/>사용자 정의 데이터"]

    V -->|"관리자 대시보드"| V_use["전체 상태 모니터링"]
    U -->|"로그/분석"| U_use["변경 추적"]
    M -->|"채팅 UI"| M_use["타이핑 효과"]
    C -->|"프로그레스 바"| C_use["진행 상황 표시"]
```

| 모드 | 출력 | 사용처 |
|---|---|---|
| `values` | 매 노드 실행 후 전체 상태 | 상태 디버깅, 관리자 화면 |
| `updates` | 변경된 부분만 (`{node: delta}`) | 효율적 변경 추적 |
| `messages` | 메시지 토큰 단위 스트리밍 | 챗봇 UI (타이핑 효과) |
| `custom` | 사용자 정의 데이터 | 진행률, 커스텀 메트릭 |

```python
# 챗봇 UI에서 토큰 단위 스트리밍
for event in graph.stream(inputs, stream_mode="messages"):
    print(event, end="", flush=True)
```

---

## 14. Error Handling & Retry: 장애에 강한 에이전트

```mermaid
graph TD
    Node["Node 실행"] --> Err{"예외 발생?"}
    Err -->|No| Next["다음 노드"]
    Err -->|Yes| Retry{"RetryPolicy<br/>확인"}
    Retry -->|"재시도 가능<br/>max 미도달"| Wait["Backoff 대기<br/>지수 증가 + jitter"]
    Wait --> Node
    Retry -->|"재시도 소진"| Save["에러를<br/>Checkpoint에 저장"]
    Save --> Fallback["Fallback 처리"]
```

```python
from langgraph.pregel import RetryPolicy

graph.add_node(
    "api_call",
    call_external_api,
    retry=RetryPolicy(
        max_attempts=3,
        backoff_factor=2.0,    # 2초 → 4초 → 8초
        retry_on=(RateLimitError, TimeoutError),
    )
)
```

**핵심 전략:**
* **노드별 정책:** API 호출 노드는 3회 재시도, LLM 노드는 5회 등 차등 적용
* **지수 백오프 + Jitter:** 동시 재시도로 인한 Thundering Herd 방지
* **Fallback:** 재시도 소진 시 대체 경로로 전환

---

## 15. LangGraph Platform: 프로덕션 배포

```mermaid
graph TD
    subgraph "개발"
        Dev["LangGraph Studio<br/>시각적 디버깅"]
    end

    subgraph "배포 옵션"
        Cloud["Cloud SaaS<br/>완전 관리형"]
        BYOC["BYOC<br/>내 클라우드에 배포"]
        Self["Self-Hosted<br/>완전 자체 호스팅"]
    end

    subgraph "인프라"
        Queue["Task Queue<br/>수평 확장"]
        PG["PostgreSQL<br/>Checkpoint 저장"]
        API["API Gateway<br/>에이전트 호출"]
    end

    Dev --> Cloud
    Dev --> BYOC
    Dev --> Self
    Cloud --> Queue
    BYOC --> Queue
    Self --> Queue
    Queue --> PG
    Queue --> API
```

| 배포 옵션 | 설명 | 적합한 경우 |
|---|---|---|
| **Cloud SaaS** | LangChain이 완전 관리 | 빠른 시작, 운영 부담 최소화 |
| **BYOC** | 제어 플레인은 SaaS, 데이터는 내 클라우드 | 데이터 규제 있지만 운영은 위탁 |
| **Self-Hosted Enterprise** | 전부 자체 인프라 | 데이터가 절대 외부로 나가면 안 되는 경우 |

**LangGraph Studio:**
* 에이전트 실행 경로를 시각적으로 추적
* Breakpoint 설정 및 상태 검사
* Time Travel UI로 과거 상태 탐색
* 개발/QA 단계에서 필수 도구

---

## 16. LangChain vs LangGraph 비교

| 구분 | LangChain (Chains) | LangGraph |
|---|---|---|
| **흐름 제어** | 선형적 (A → B → C) | 순환적 (루프, 조건 분기) |
| **상태 관리** | 각 단계별 전달 (Pass-through) | 전역 상태 관리 (Stateful) |
| **중단 및 재개** | 불가능 | 가능 (Checkpoints) |
| **인간 개입** | 불가능 | interrupt(), Breakpoints |
| **멀티 에이전트** | 어렵고 불안정 | Subgraph로 자연스럽게 |
| **에러 복구** | 수동 구현 | RetryPolicy 내장 |
| **스트리밍** | 제한적 | 다중 모드 (values, updates, messages) |
| **적합한 사례** | 단순 요약, 일회성 RAG | 복잡한 에이전트 워크플로우, 자율 도구 사용 |

---

## 17. 전체 아키텍처 조감도

```mermaid
graph TD
    User["사용자"] -->|"메시지"| API["API Gateway"]
    API -->|"invoke()"| Graph

    subgraph Graph["LangGraph 실행 엔진"]
        direction TB
        START2((START)) --> Agent["Agent<br/>LLM 추론"]
        Agent -->|"tool_calls"| Tools["Tools<br/>도구 실행"]
        Tools --> Agent
        Agent -->|"interrupt()"| HITL["Human Review"]
        HITL --> Agent
        Agent -->|"최종 답변"| END2((END))
    end

    Graph <-->|"read/write"| State["State<br/>공유 메모리"]
    Graph <-->|"save/load"| CP["Checkpointer<br/>PostgreSQL"]
    Graph <-->|"put/get"| Store["Store<br/>장기 기억"]

    Graph -->|"stream"| User

    style Agent fill:#4A90D9,color:#fff
    style Tools fill:#F5A623,color:#fff
    style HITL fill:#FF6B6B,color:#fff
```

---

## 18. Andrew를 위한 요약 및 통찰

1. **State 정의:** `TypedDict` + `Annotated` Reducer로 데이터 스키마를 설계한다 (TypeScript Interface 정의하듯이).
2. **Node 배치:** 각 노드에 NestJS 로직이나 LLM 호출부를 넣는다.
3. **Edge 연결:** `Conditional Edge` 또는 `Command`로 LLM이 스스로 판단해서 루프를 돌게 만든다.
4. **상태 저장:** `Checkpointer`를 붙여서 에이전트의 상태를 관리하고, 실패 시 재개한다.
5. **안전장치:** `interrupt()`로 위험한 액션 전에 사람 승인을 받는다.
6. **기억 관리:** 단기(Checkpointer) + 장기(Store)로 에이전트에 기억을 부여한다.
7. **확장:** Subgraph로 멀티 에이전트를 설계하고, Send API로 동적 병렬 처리한다.
8. **배포:** LangGraph Platform으로 프로덕션 환경(AWS 등)에 배포한다.

> **아키텍트의 한 줄 요약:** LangGraph는 "**상태 머신(State Machine) + LLM + 체크포인트**"다. 이 세 가지 조합으로 자율적이면서도 제어 가능한 AI 에이전트를 만든다.
