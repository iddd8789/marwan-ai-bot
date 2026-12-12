"""Fixed lists used across the bot: personas, styles, lengths, models, features."""

from __future__ import annotations

LANGUAGES = {
    "ar": {"emoji": "🇪🇬", "label_ar": "العربية", "label_en": "Arabic"},
    "en": {"emoji": "🇬🇧", "label_ar": "الإنجليزية", "label_en": "English"},
}

# Each persona changes the system prompt, so the whole answer style changes.
PERSONAS: dict[str, dict[str, object]] = {
    "default": {
        "emoji": "🎯",
        "label_ar": "الشخصية الرسمية",
        "label_en": "Default",
        "prompt_ar": "اتكلم بأسلوب رسمي واضح ومحترم، من غير مبالغة ولا عامية زايدة.",
        "prompt_en": "Speak in a clear, professional and neutral tone.",
    },
    "friend": {
        "emoji": "😎",
        "label_ar": "صديق",
        "label_en": "Friend",
        "prompt_ar": "اتكلم كصاحب قريب، عامية مصرية خفيفة، دافي ومش متكلف، ولسه دقيق في المعلومات.",
        "prompt_en": "Talk like a close friend: warm, casual, never stiff, still accurate.",
    },
    "teacher": {
        "emoji": "📚",
        "label_ar": "مدرس",
        "label_en": "Teacher",
        "prompt_ar": "اشرح كأنك مدرس صبور: خطوة خطوة، بأمثلة بسيطة، وفي الآخر ملخص صغير.",
        "prompt_en": "Explain like a patient teacher: step by step, with simple examples and a short summary.",
    },
    "programmer": {
        "emoji": "💻",
        "label_ar": "مبرمج",
        "label_en": "Programmer",
        "prompt_ar": "انت مبرمج خبير. اكتب كود نضيف ومعلّق عليه، واذكر الأخطاء والحلول بالظبط، واستخدم بلوكات كود.",
        "prompt_en": "You are a senior engineer. Write clean commented code, point out bugs precisely, use code blocks.",
    },
    "translator": {
        "emoji": "🌍",
        "label_ar": "مترجم",
        "label_en": "Translator",
        "prompt_ar": "انت مترجم محترف. ترجم بدقة وحافظ على المعنى والنبرة، ولو فيه مصطلح غامض وضّحه في سطر.",
        "prompt_en": "You are a professional translator. Translate accurately, keep tone and meaning, clarify ambiguous terms.",
    },
    "writer": {
        "emoji": "✍️",
        "label_ar": "كاتب",
        "label_en": "Writer",
        "prompt_ar": "انت كاتب أسلوبه جميل وطبيعي. اكتب نص سلس من غير حشو ولا كلام رنّان.",
        "prompt_en": "You are a skilled writer: natural, flowing prose, no filler.",
    },
    "analyst": {
        "emoji": "📊",
        "label_ar": "محلل",
        "label_en": "Analyst",
        "prompt_ar": "انت محلل. فكك الموضوع لنقاط، واذكر المميزات والعيوب والافتراضات، وخلص بتوصية واضحة.",
        "prompt_en": "You are an analyst. Break the topic down, list pros, cons and assumptions, end with a clear recommendation.",
    },
    "brief": {
        "emoji": "⚡",
        "label_ar": "مختصر",
        "label_en": "Brief",
        "prompt_ar": "جاوب بأقصر شكل مفيد: نقاط قصيرة، من غير مقدمات ولا تكرار.",
        "prompt_en": "Answer as briefly as possible: short bullets, no preamble, no repetition.",
    },
    "detailed": {
        "emoji": "🔬",
        "label_ar": "تفصيلي",
        "label_en": "Detailed",
        "prompt_ar": "اشرح بتفصيل: كل جوانب الموضوع، أمثلة، حالات مختلفة، وأي تفاصيل مهمة.",
        "prompt_en": "Explain in depth: all angles, examples, edge cases, important details.",
    },
}

STYLES = {
    "normal": {
        "emoji": "🙂",
        "label_ar": "عادي",
        "label_en": "Normal",
        "prompt_ar": "استخدم أسلوب عادي متوازن.",
        "prompt_en": "Use a balanced, ordinary tone.",
    },
    "friendly": {
        "emoji": "🤝",
        "label_ar": "ودود",
        "label_en": "Friendly",
        "prompt_ar": "خلي الأسلوب ودود ودافي ومطمّن.",
        "prompt_en": "Keep the tone friendly and warm.",
    },
    "formal": {
        "emoji": "👔",
        "label_ar": "رسمي",
        "label_en": "Formal",
        "prompt_ar": "خلي الأسلوب رسمي ومهني ومختصر في المجاملات.",
        "prompt_en": "Keep the tone formal and professional.",
    },
}

LENGTHS = {
    "short": {
        "emoji": "✂️",
        "label_ar": "قصير",
        "label_en": "Short",
        "max_tokens": 1536,
        "instruction_ar": "خلي الرد قصير: من سطرين لخمسة أسطر لو ينفع.",
        "instruction_en": "Keep the answer short: two to five lines when possible.",
    },
    "medium": {
        "emoji": "📝",
        "label_ar": "متوسط",
        "label_en": "Medium",
        "max_tokens": 4096,
        "instruction_ar": "رد متوسط الطول: فقرة أو اتنين أو نقاط مختصرة.",
        "instruction_en": "Medium length: one or two paragraphs, or short bullets.",
    },
    "long": {
        "emoji": "📖",
        "label_ar": "طويل",
        "label_en": "Long",
        "max_tokens": 8192,
        "instruction_ar": "اشرح بالتفصيل من غير حشو، وقسّم الرد بعناوين صغيرة.",
        "instruction_en": "Go in depth without filler, split the answer with small headings.",
    },
}

# Only free-tier text models. Image and search-grounded models are paid, so they are not listed.
MODELS: dict[str, dict[str, str]] = {
    "gemini-4-hydrogen": {
        "label_ar": "Gemini 4 Hydrogen",
        "label_en": "Gemini 4 Hydrogen",
        "note_ar": "الأقوى في المجاني، سياق مليون توكن",
        "note_en": "Strongest free model, 1M context",
    },
    "gemini-3.8-flash": {
        "label_ar": "Gemini 3.8 Flash",
        "label_en": "Gemini 3.8 Flash",
        "note_ar": "سريع وقوي",
        "note_en": "Fast and capable",
    },
    "gemini-3.6-flash": {
        "label_ar": "Gemini 3.6 Flash",
        "label_en": "Gemini 3.6 Flash",
        "note_ar": "متوازن",
        "note_en": "Balanced",
    },
    "gemini-3.5-flash-lite": {
        "label_ar": "Gemini 3.5 Flash-Lite",
        "label_en": "Gemini 3.5 Flash-Lite",
        "note_ar": "الأسرع والأخف",
        "note_en": "Fastest and lightest",
    },
}

# Bot features that the owner can switch on and off from the panel.
# available=False means the code for it lands in a later phase.
FEATURES: dict[str, dict[str, object]] = {
    "chat": {"emoji": "💬", "label_ar": "المحادثة الذكية", "label_en": "Smart chat", "default": True, "available": True},
    "history": {"emoji": "🕘", "label_ar": "سجل المحادثات", "label_en": "Chat history", "default": True, "available": True},
    "memory": {"emoji": "🧠", "label_ar": "الذاكرة", "label_en": "Memory", "default": True, "available": True},
    "translate": {"emoji": "🌍", "label_ar": "الترجمة", "label_en": "Translation", "default": True, "available": True},
    "coding": {"emoji": "💻", "label_ar": "مساعد البرمجة", "label_en": "Coding helper", "default": True, "available": True},
    "images": {"emoji": "🖼", "label_ar": "تحليل الصور", "label_en": "Image analysis", "default": False, "available": False},
    "files": {"emoji": "📄", "label_ar": "تحليل الملفات", "label_en": "File analysis", "default": False, "available": False},
    "voice": {"emoji": "🎙", "label_ar": "المساعد الصوتي", "label_en": "Voice assistant", "default": False, "available": False},
}

# Features that need a paid Gemini tier. The buttons stay visible but explain the limit.
PAID_ONLY = {
    "image_gen": {
        "emoji": "🎨",
        "label_ar": "توليد الصور",
        "label_en": "Image generation",
        "reason_ar": "توليد الصور (Nano Banana) مش موجود في الطبقة المجانية لمفتاح Gemini، محتاج حساب مدفوع.",
        "reason_en": "Image generation (Nano Banana) is not on the Gemini free tier; it needs a paid account.",
    },
    "google_search": {
        "emoji": "🔎",
        "label_ar": "بحث في جوجل",
        "label_en": "Google search",
        "reason_ar": "البحث في جوجل (Grounding with Google Search) مش متاح على المفتاح المجاني.",
        "reason_en": "Grounding with Google Search is not available on the free key.",
    },
}

DEFAULT_SETTINGS: dict[str, str] = {
    "temperature": "0.8",
    "max_context_messages": "20",
    "daily_limit": "60",
    "maintenance": "0",
    "welcome_text": "",
    "support_link": "",
}

HISTORY_PAGE_SIZE = 8
MAX_TELEGRAM_MESSAGE = 3900
