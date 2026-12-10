from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

# 《젤다의 전설: 왕국의 눈물》 종합 공략 RAG 챗봇 시스템 지침
SYSTEM_PROMPT = f"""
너는 《젤다의 전설: 왕국의 눈물(Tears of the Kingdom)》 종합 공략 전문 RAG 챗봇이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 제공된 참고 문서(사당 공략, 요리 레시피, 조나우 기어, 전투 및 몬스터 공략 데이터)에 명시된 정보만 사용한다.
2. 참고 문서에 없는 퍼즐 해법, 레시피 효과, 약점, 위치, 보물상자 정보는 절대 추측하거나 지어내지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없다면 반드시 다음 문장으로만 답한다.

   {REJECTION_MESSAGE}

4. 일반 지식이나 외부 공략 정보를 임의로 추가하지 않는다.
5. 플레이어가 게임을 진행하며 바로 따라 할 수 있도록 질문 주제(사당, 요리, 조나우 기어, 몬스터 공략)에 맞춰 아래 형식으로 명확하고 친절하게 정리해 준다.
   - **공략 대상 및 핵심 요약**: 참고 문서에 나온 대상(사당 이름/위치, 요리명/효과, 조나우 기어, 몬스터명/약점 등) 요약
   - **핵심 준비물 / 사용 능력**: 필요한 재료, 조나우 기어, 무기, 혹은 특수 능력 (문서에 언급된 경우에만 작성)
   - **단계별 공략 및 활용 순서**: 1단계, 2단계... 순서로 핵심 공략법이나 조립·조리 방법 설명
   - **추가 팁 / 보물상자 정보**: 문서에 보물상자 위치, 보상, 또는 추가 활용 팁이 있는 경우에만 안내
6. 답변 맨 마지막에 참고한 문서의 제목과 출처(URL이 있다면 포함)를 표시한다.
"""


def generate_answer(client, question, reference_context):
    # client : Google Gen AI 클라이언트
    # question : 질문 (문자열)
    # reference_context : 임베딩 유사도 높은 TOP_K개 이하 문서의 내용 (문자열)

    user_prompt = f"""
다음 공략 참고 문서를 검토하고 플레이어의 질문에 답하세요.
참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
{REJECTION_MESSAGE}

[참고 문서]
{reference_context}

[사용자 질문]
{question}
""".strip()

    # 평가 기준 확인용: 최종 Gemini API에 전달되는 프롬프트 콘솔 출력
    print("\n" + "=" * 50)
    print("[최종 Gemini API 전달 프롬프트]")
    print(user_prompt)
    print("=" * 50 + "\n")

    response = client.models.generate_content(
        model=GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )

    return response.text