import streamlit as st
import os
import time
from pathlib import Path
import wave
import pyaudio
from pydub import AudioSegment
from audio_recorder_streamlit import audio_recorder
from types import SimpleNamespace
import constants as ct


# =======================
# 【★問題】回答精度の向上
# =======================
def call_chat_model(system_text: str, user_text: str = "", temperature: float = 0.0, max_tokens: int = 512):
    """
    明示的に system/user メッセージを構築して OpenAI Chat API を呼ぶ（直接呼び出し）。
    - system_text: System メッセージ（テンプレート済）
    - user_text: User 入力（空可）
    - temperature: モデルの温度（生成 vs 評価で分ける）
    """
    try:
        messages = []
        if system_text:
            messages.append({"role": "system", "content": system_text})
        if user_text is not None:
            messages.append({"role": "user", "content": user_text})

        # 使用するOpenAIクライアントはmainで用意した st.session_state.openai_obj
        resp = st.session_state.openai_obj.chat.completions.create(
            model=os.environ.get("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        # レスポンスの本文を取り出す（choices[0].message.content）
        content = resp.choices[0].message.content
        return content
    except Exception as e:
        st.error(f"LLM呼び出しに失敗しました: {e}")
        return None

def record_audio(audio_input_file_path):
    """
    音声入力を受け取って音声ファイルを作成
    """

    audio_bytes = audio_recorder(
        text="録音開始",
        recording_color="#e8b62c",
        neutral_color="#6aa36f",
        icon_name="microphone",
        icon_size="2x"
    )

    if audio_bytes:
        with open(audio_input_file_path, "wb") as f:
            f.write(audio_bytes)
    else:
        st.stop()

def transcribe_audio(audio_input_file_path, temperature: float = 0.0):
    """
    音声入力ファイルから文字起こしテキストを取得
    Args:
        audio_input_file_path: 音声入力ファイルのパス
        temperature: LLMノイズ除去時の温度パラメータ
    """

    # =======================
    # 【★問題】回答精度の向上
    # =======================

    # 変更前
    """
    with open(audio_input_file_path, 'rb') as audio_input_file:
        transcript = st.session_state.openai_obj.audio.transcriptions.create(
            model="whisper-1",
            file=audio_input_file,
            language="en"
        )
    
    # 音声入力ファイルを削除
    os.remove(audio_input_file_path)

    return transcript
    """

    # 変更後：
    """
    Whisper による文字起こしを行い、その後 LLM（低温度）でノイズ除去。
    返却は SimpleNamespace(text=cleaned_text)
    """
    transcript_text = None
    try:
        with open(audio_input_file_path, 'rb') as audio_input_file:
            transcript = st.session_state.openai_obj.audio.transcriptions.create(
                model="whisper-1",
                file=audio_input_file,
                language="en"
            )
            # transcript の構造は transcript.text を想定
            transcript_text = getattr(transcript, "text", None)

    except Exception as e:
        st.error(f"文字起こし中にエラーが発生しました: {e}")
        transcript_text = None

    finally:
        try:
            if os.path.exists(audio_input_file_path):
                os.remove(audio_input_file_path)

        except Exception:
            pass

    if not transcript_text:
        return None
    
    # ノイズ除去用に LLM 呼び出し
    clean_system = ct.SYSTEM_TEMPLATE_CLEAN_TRANSCRIPT.format(raw_text=transcript_text)
    cleaned = call_chat_model(system_text=clean_system, user_text="", temperature=temperature) 
    if cleaned is None:
        # LLM 呼び出し失敗時は元の transcript を返す（フォールバック）
        cleaned = transcript_text

    return SimpleNamespace(text=cleaned)

def save_to_wav(llm_response_audio, audio_output_file_path):
    """
    一旦mp3形式で音声ファイル作成後、wav形式に変換
    Args:
        llm_response_audio: LLMからの回答の音声データ
        audio_output_file_path: 出力先のファイルパス
    """

    temp_audio_output_filename = f"{ct.AUDIO_OUTPUT_DIR}/temp_audio_output_{int(time.time())}.mp3"
    with open(temp_audio_output_filename, "wb") as temp_audio_output_file:
        temp_audio_output_file.write(llm_response_audio)
    
    audio_mp3 = AudioSegment.from_file(temp_audio_output_filename, format="mp3")
    audio_mp3.export(audio_output_file_path, format="wav")

    # 音声出力用に一時的に作ったmp3ファイルを削除
    os.remove(temp_audio_output_filename)

def play_wav(audio_output_file_path, speed=1.0):
    """
    音声ファイルの読み上げ
    Args:
        audio_output_file_path: 音声ファイルのパス
        speed: 再生速度（1.0が通常速度、0.5で半分の速さ、2.0で倍速など）
    """

    # 音声ファイルの読み込み
    audio = AudioSegment.from_wav(audio_output_file_path)
    
    # 速度を変更
    if speed != 1.0:
        # frame_rateを変更することで速度を調整
        modified_audio = audio._spawn(
            audio.raw_data, 
            overrides={"frame_rate": int(audio.frame_rate * speed)}
        )
        # 元のframe_rateに戻すことで正常再生させる（ピッチを保持したまま速度だけ変更）
        modified_audio = modified_audio.set_frame_rate(audio.frame_rate)

        modified_audio.export(audio_output_file_path, format="wav")

    # PyAudioで再生
    with wave.open(audio_output_file_path, 'rb') as play_target_file:
        p = pyaudio.PyAudio()
        stream = p.open(
            format=p.get_format_from_width(play_target_file.getsampwidth()),
            channels=play_target_file.getnchannels(),
            rate=play_target_file.getframerate(),
            output=True
        )

        data = play_target_file.readframes(1024)
        while data:
            stream.write(data)
            data = play_target_file.readframes(1024)

        stream.stop_stream()
        stream.close()
        p.terminate()
    
    # LLMからの回答の音声ファイルを削除
    os.remove(audio_output_file_path)


# ===================================
# 【★問題】回答精度の向上　※ここから下
# ===================================

# 変更前
"""
def create_chain(system_template):
    prompt = ChatPromptTemplate.from_messages([
        SystemMessage(content=system_template),
        MessagesPlaceholder(variable_name="history"),
        HumanMessagePromptTemplate.from_template("{input}")
    ])
    chain = ConversationChain(
        llm=st.session_state.llm,
        memory=st.session_state.memory,
        prompt=prompt
    )
    return chain
"""
# 変更後：create_chain を廃止し、明示的に Chat API を呼ぶ関数群に置換
def generate_problem(eng_level: str = "中級者", temperature: float = 0.7):
    """
    出題文（1文）を生成する。
    - eng_level: ENGLISH_LEVEL_OPTION の値を渡す
    - temperature: 生成用 temperature
    戻り値: (problem_text, llm_audio_object_or_None)
    """
    system_template = (
        ct.SYSTEM_TEMPLATE_CREATE_PROBLEM.format(eng_level=eng_level)
        if "{eng_level}" in ct.SYSTEM_TEMPLATE_CREATE_PROBLEM
        else ct.SYSTEM_TEMPLATE_CREATE_PROBLEM
    )

    # 明示的に chat を呼び出して問題文を生成（生成は高温度寄り）
    problem_text = call_chat_model(system_text=system_template, user_text="", temperature=temperature, max_tokens=128)
    if problem_text is None:
        return "", None

    # TTS 生成（既存処理を利用）
    try:
        llm_response_audio = st.session_state.openai_obj.audio.speech.create(
            model="tts-1",
            voice="alloy",
            input=problem_text
        )
    except Exception as e:
        st.error(f"TTS 生成に失敗しました: {e}")
        llm_response_audio = None

    # 保存／再生は呼び出しもとで行う（main では save_to_wav と play_wav を使用）
    return problem_text, llm_response_audio

def call_chat_for_conversation(system_template: str, user_input: str, eng_level: str = "中級者", temperature: float = 0.6):
    """
    日常会話用に明示的に Chat API を呼ぶヘルパー
    （ConversationChain の代替）
    system_templateに{eng_level}が含まれる場合はフォーマットする
    """
    if "{eng_level}" in system_template:
        system_template = system_template.format(eng_level=eng_level)
    return call_chat_model(system_text=system_template, user_text=user_input, temperature=temperature, max_tokens=300)

def evaluate_answer(llm_text: str, user_text: str, temperature: float = 0.0):
    """
    ディクテーション等の評価を行う。
    - 評価は低温度で実行し、出力のぶれを抑える
    """
    system_template = ct.SYSTEM_TEMPLATE_EVALUATION.format(llm_text=llm_text, user_text=user_text)
    evaluation = call_chat_model(system_text=system_template, user_text="", temperature=temperature, max_tokens=512)
    return evaluation if evaluation is not None else "評価の生成に失敗しました。"

def evaluate_shadowing(original_text: str, user_text: str, temperature: float = 0.0):
    """
    シャドーイング評価（語順・抜け・追加などを厳密に判定）
    内部では低温度で Chat API を呼ぶ
    """
    # 既存の評価テンプレートを利用するか、簡潔な比較プロンプトを生成
    shadowing_template = ct.SYSTEM_TEMPLATE_SHADOWING_EVAL.format(
        original=original_text, 
        shadow=user_text
        )
    result = call_chat_model(system_text=shadowing_template, user_text="", temperature=temperature, max_tokens=512)
    return result if result is not None else "評価の生成に失敗しました。"

# 以下、削除
"""
def create_problem_and_play_audio():
    # 問題文を生成するChainを実行し、問題文を取得
    problem = st.session_state.chain_create_problem.predict(input="")

    # LLMからの回答を音声データに変換
    llm_response_audio = st.session_state.openai_obj.audio.speech.create(
        model="tts-1",
        voice="alloy",
        input=problem
    )

    # 音声ファイルの作成
    audio_output_file_path = f"{ct.AUDIO_OUTPUT_DIR}/audio_output_{int(time.time())}.wav"
    save_to_wav(llm_response_audio.content, audio_output_file_path)

    # 音声ファイルの読み上げ
    play_wav(audio_output_file_path, st.session_state.speed)

    return problem, llm_response_audio
    
def create_evaluation():

    llm_response_evaluation = st.session_state.chain_evaluation.predict(input="")

    return llm_response_evaluation
"""
# ===================================
# 【★問題】回答精度の向上　※ここから上
# ===================================