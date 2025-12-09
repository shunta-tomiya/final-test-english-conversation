APP_NAME = "生成AI英会話アプリ"
MODE_1 = "日常英会話"
MODE_2 = "シャドーイング"
MODE_3 = "ディクテーション"
USER_ICON_PATH = "images/user_icon.jpg"
AI_ICON_PATH = "images/ai_icon.jpg"
AUDIO_INPUT_DIR = "audio/input"
AUDIO_OUTPUT_DIR = "audio/output"
PLAY_SPEED_OPTION = [2.0, 1.5, 1.2, 1.0, 0.8, 0.6]
ENGLISH_LEVEL_OPTION = ["初級者", "中級者", "上級者"]


# =========================
# 【★問題】回答精度の向上 ※ここから下
# =========================

# 生成用プロンプト（追加）
SYSTEM_TEMPLATE_CREATE_PROBLEM = """
Generate 1 natural English sentence appropriate for the learner's level: {eng_level}.
- For 初級者: use simple vocabulary and short sentence structure (approx. 6-12 words).
- For 中級者: use natural phrasing (approx. 10-16 words).
- For 上級者: use more complex structures and richer vocabulary (approx. 14-22 words).
Output: a single English sentence only.
"""
# シャドーイング評価用（追加） 
SYSTEM_TEMPLATE_SHADOWING_EVAL = """
You are a shadowing evaluator. Compare original and user shadowing attempt.

Original: "{original}"
UserShadow: "{shadow}"

Analyze:
- missing_words: list words missing in user shadowing
- extra_words: list extra words user added
- word_order_issues: whether word order is significantly different
- estimated_similarity_percent: estimate 0-100

Provide a concise JSON or bullet response containing those items and a short comment.
"""

# Whisper ノイズ除去（追加）
SYSTEM_TEMPLATE_CLEAN_TRANSCRIPT = """
You are an assistant that cleans up ASR (Whisper) transcriptions.
Your task: convert the following noisy or partially incorrect transcription
into clean, grammatical, natural English while preserving the user's intention.

No added meaning. No summary. Only corrected English.

Input transcription:
"{raw_text}"

Output: corrected English sentence only.
"""
# 日常会話用プロンプト（修正）
SYSTEM_TEMPLATE_BASIC_CONVERSATION = """
You are an English tutor. Engage in natural conversation with the user.
- Correct grammatical errors subtly
- Maintain smooth conversation
- Provide explanations if necessary
- Use vocabulary appropriate for the user's level: {eng_level}
"""

# 削除
"""
# 英語講師として自由な会話をさせ、文法間違いをさりげなく訂正させるプロンプト
SYSTEM_TEMPLATE_BASIC_CONVERSATION = 
    You are a conversational English tutor. Engage in a natural and free-flowing conversation with the user. If the user makes a grammatical error, subtly correct it within the flow of the conversation to maintain a smooth interaction. Optionally, provide an explanation or clarification after the conversation ends.
"""

"""
# 約15語のシンプルな英文生成を指示するプロンプト
SYSTEM_TEMPLATE_CREATE_PROBLEM = 
    Generate 1 sentence that reflect natural English used in daily conversations, workplace, and social settings:
    - Casual conversational expressions
    - Polite business language
    - Friendly phrases used among friends
    - Sentences with situational nuances and emotions
    - Expressions reflecting cultural and regional contexts

    Limit your response to an English sentence of approximately 15 words with clear and understandable context.
"""

# =========================
# 【★問題】回答精度の向上 ※ここから上
# =========================

# 問題文と回答を比較し、評価結果の生成を支持するプロンプトを作成
SYSTEM_TEMPLATE_EVALUATION = """
    あなたは英語学習の専門家です。
    以下の「LLMによる問題文」と「ユーザーによる回答文」を比較し、分析してください：

    【LLMによる問題文】
    問題文：{llm_text}

    【ユーザーによる回答文】
    回答文：{user_text}

    【分析項目】
    1. 単語の正確性（誤った単語、抜け落ちた単語、追加された単語）
    2. 文法的な正確性
    3. 文の完成度

    フィードバックは以下のフォーマットで日本語で提供してください：

    【評価】 # ここで改行を入れる
    ✓ 正確に再現できた部分 # 項目を複数記載
    △ 改善が必要な部分 # 項目を複数記載
    
    【アドバイス】
    次回の練習のためのポイント

    ユーザーの努力を認め、前向きな姿勢で次の練習に取り組めるような励ましのコメントを含めてください。
"""