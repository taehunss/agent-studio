"""
LangGraph 기초 #4: 멀티 모델 비교

같은 프롬프트를 여러 Gemini 모델에 동시에 보내고 응답 비교.
모델별 성능/속도/비용 차이를 체감할 수 있다.

실행:
  source .venv/bin/activate
  python langgraph/01_basics/multi_model_compare.py
"""

import os
import sys
import time

from dotenv import load_dotenv

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from models import MODELS, get_llm

load_dotenv()


def compare(prompt: str, tiers: list[str] | None = None):
    """여러 모델에 같은 프롬프트를 보내고 결과 비교"""
    tiers = tiers or ["pro", "fast", "lite"]

    print(f'프롬프트: "{prompt}"\n')
    print("=" * 70)

    for tier in tiers:
        model_name = MODELS[tier]
        llm = get_llm(tier)

        start = time.time()
        response = llm.invoke(prompt)
        elapsed = time.time() - start

        content = response.content
        # 길면 잘라서 보여주기
        preview = content[:300] + "..." if len(content) > 300 else content

        print(f"\n[{tier.upper()}] {model_name}  ({elapsed:.1f}s)")
        print(f"  {preview}")
        print("-" * 70)


if __name__ == "__main__":
    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY가 설정되지 않았습니다.")
        raise SystemExit(1)

    compare(
        "LangGraph에서 에이전트를 만들 때 가장 중요한 3가지 개념을 간단히 설명해줘.",
        tiers=["pro", "fast", "lite"],
    )
