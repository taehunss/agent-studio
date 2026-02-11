"""
Gemini 멀티 모델 설정

모델별 가격 (per 1M tokens, ≤200k context):
┌─────────────────────────┬─────────┬──────────┬────────────┐
│ 모델                    │  Input  │  Output  │ 용도       │
├─────────────────────────┼─────────┼──────────┼────────────┤
│ gemini-3-pro-preview    │  $2.00  │  $12.00  │ 최고 성능  │
│ gemini-2.5-pro          │  $1.25  │  $10.00  │ 복잡 추론  │
│ gemini-3-flash-preview  │  $0.50  │  $3.00   │ 균형잡힌   │
│ gemini-2.5-flash        │  $0.30  │  $2.50   │ 범용 가성비│
│ gemini-2.5-flash-lite   │  $0.10  │  $0.40   │ 최저가     │
└─────────────────────────┴─────────┴──────────┴────────────┘
"""

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

# --- 모델 티어 정의 ---

MODELS = {
    "pro_max": "gemini-3-pro-preview",       # 최고 성능, 가장 비쌈
    "pro": "gemini-2.5-pro",                 # 복잡한 추론/분석
    "balanced": "gemini-3-flash-preview",    # 성능-비용 균형
    "fast": "gemini-2.5-flash",              # 범용, 가성비 최고
    "lite": "gemini-2.5-flash-lite",         # 최저가, 단순 작업
}


def get_llm(tier: str = "fast", temperature: float = 0, **kwargs) -> ChatGoogleGenerativeAI:
    """티어별 Gemini LLM 인스턴스 반환

    Args:
        tier: "pro_max" | "pro" | "balanced" | "fast" | "lite"
        temperature: 0~2, 높을수록 창의적
        **kwargs: ChatGoogleGenerativeAI에 전달할 추가 인자

    Returns:
        ChatGoogleGenerativeAI 인스턴스
    """
    model_name = MODELS[tier]
    return ChatGoogleGenerativeAI(model=model_name, temperature=temperature, **kwargs)


# 편의 함수
def pro_max(**kwargs): return get_llm("pro_max", **kwargs)
def pro(**kwargs):     return get_llm("pro", **kwargs)
def balanced(**kwargs): return get_llm("balanced", **kwargs)
def fast(**kwargs):    return get_llm("fast", **kwargs)
def lite(**kwargs):    return get_llm("lite", **kwargs)
