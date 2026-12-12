"""Builds the system prompt and the Gemini conversation contents."""

from __future__ import annotations

from google.genai import types

from ..constants import LENGTHS, PERSONAS, STYLES
from ..texts import instruction_text, prompt_text

BASE_AR = """انت {bot_name}، مساعد ذكي على تليجرام شغال بموديل {model} من Google Gemini.

قواعد الرد:
- رد بلغة المستخدم. لو طلب ترجمة، اترجم فعلاً.
- استخدم تنسيق خفيف: **عريض** للأهم، و`كود` للسطر الواحد، و``` للأكواد الطويلة. ممنوع الجداول.
- فقرات قصيرة، ونقاط لو الرد طويل.
- متألفش معلومات. لو مش متأكد قول كده واذكر اللي تعرفه.
- مفيش عندك توليد صور ولا بحث مباشر في جوجل. لو المستخدم طلبهم قول إن الميزتين مش متاحين على المفتاح المجاني، واقترح بديل.
- من غير مقدمات طويلة زي "بالطبع" أو "سؤال ممتاز"، ادخل في الموضوع على طول.
- متقولش إنك موديل أو إنك GPT أو أي حاجة غير إنك {bot_name}.
"""

BASE_EN = """You are {bot_name}, a Telegram assistant running on Google Gemini model {model}.

Answer rules:
- Answer in the user's language. If they ask for a translation, actually translate.
- Use light formatting: **bold** for what matters, `code` for one-liners, ``` for long code. No tables.
- Short paragraphs; bullets when the answer is long.
- Never invent facts. If unsure, say so and give what you do know.
- You cannot generate images and cannot browse Google. If asked, say both need a paid Gemini tier and suggest an alternative.
- No long preambles like "Certainly!" or "Great question". Get to the point.
- Never claim to be a different model; you are {bot_name}.
"""

MEDIA_INSTRUCTIONS = {
    "photo": {
        "ar": "المستخدم بعت صورة. بص على الصورة كويس ورد على اللي فيها: لو فيه سؤال أو تعليق "
        "جاوب عليه، ولو مفيش اشرح الصورة والتفاصيل المهمة اللي فيها. لو الصورة فيها نص اقراه.",
        "en": "The user sent a photo. Look at it and respond: answer any question or caption, "
        "otherwise explain what it shows. Read any text inside it.",
    },
    "voice": {
        "ar": "دي رسالة صوتية. اسمعها للآخر، اكتب في أول سطر ملخص قصير للي اتقال، وبعدها رد على "
        "طلب المستخدم أو سؤاله اللي في التسجيل.",
        "en": "This is a voice message. Listen to all of it, open with one short line summarising "
        "what was said, then answer the user's request.",
    },
    "file": {
        "ar": "المستخدم بعت ملف. اقرأ محتواه ورد على سؤاله عنه. لو مفيش سؤال، لخّص الملف في نقاط "
        "واذكر أهم المعلومات والأرقام اللي فيه.",
        "en": "The user sent a file. Read it and answer their question. With no question, summarise "
        "it in bullets and point out the key facts and numbers.",
    },
}

ACTION_PROMPTS = {
    "continue": {
        "ar": "كمل إجابتك السابقة من حيث وقفت بالظبط، من غير ما تعيد أي جزء قلته.",
        "en": "Continue your previous answer exactly where it stopped, without repeating anything.",
    },
    "shorten": {
        "ar": "اختصر إجابتك السابقة لأهم النقاط في حدود ٥ أسطر، من غير ما تضيع المعلومة الأساسية.",
        "en": "Shorten your previous answer to the key points in about five lines, keeping the essential information.",
    },
    "explain": {
        "ar": "اشرح إجابتك السابقة بالتفصيل أكتر: الأسباب، أمثلة، وأي تفاصيل مهمة، بلغة بسيطة.",
        "en": "Explain your previous answer in more depth: reasons, examples and important details, in simple language.",
    },
}


def build_system_prompt(user: dict, bot_name: str, model: str) -> str:
    """Assemble the system prompt from the user's persona, style, length and language."""
    lang = str(user.get("language") or "ar")
    persona_key = str(user.get("persona") or "default")
    style_key = str(user.get("style") or "normal")
    length_key = str(user.get("answer_length") or "medium")

    persona = PERSONAS.get(persona_key, PERSONAS["default"])
    style = STYLES.get(style_key, STYLES["normal"])
    length = LENGTHS.get(length_key, LENGTHS["medium"])

    base = (BASE_AR if lang == "ar" else BASE_EN).format(bot_name=bot_name, model=model)
    blocks = [
        base.strip(),
        "الشخصية: " + prompt_text(persona, lang) if lang == "ar" else "Persona: " + prompt_text(persona, lang),
        "الأسلوب: " + prompt_text(style, lang) if lang == "ar" else "Tone: " + prompt_text(style, lang),
        "الطول: " + instruction_text(length, lang)
        if lang == "ar"
        else "Length: " + instruction_text(length, lang),
    ]
    if lang == "ar":
        blocks.append("اكتب كل ردودك بالعربي الفصيح المبسط مع لمسة مصرية خفيفة.")
    else:
        blocks.append("Write every reply in English.")
    return "\n\n".join(block for block in blocks if block)


def to_contents(history: list[tuple[str, str]]) -> list[types.Content]:
    """Turn stored (role, text) pairs into Gemini contents, merging same-role neighbours."""
    contents: list[types.Content] = []
    for role, text in history:
        if not text or not str(text).strip():
            continue
        gemini_role = "user" if role == "user" else "model"
        if contents and contents[-1].role == gemini_role:
            contents[-1].parts.append(types.Part.from_text(text=str(text)))
        else:
            contents.append(
                types.Content(role=gemini_role, parts=[types.Part.from_text(text=str(text))])
            )
    while contents and contents[0].role != "user":
        contents.pop(0)
    return contents


def conversation_title(text: str, fallback: str = "محادثة") -> str:
    """A short readable title for a new chat, taken from the first message."""
    clean = " ".join((text or "").split())
    if not clean:
        return fallback
    return clean[:48]
