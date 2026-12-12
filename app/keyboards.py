"""Inline keyboards for every menu in the bot."""

from __future__ import annotations

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from .constants import FEATURES, LENGTHS, LANGUAGES, MODELS, PAID_ONLY, PERSONAS, STYLES
from .texts import label, note

MENU = {
    "ar": {
        "chat": "💬 محادثة",
        "new": "🆕 محادثة جديدة",
        "history": "🕘 السجل",
        "fav": "⭐ المفضلة",
        "persona": "🎭 الشخصية",
        "settings": "⚙️ الإعدادات",
        "help": "❓ مساعدة",
        "about": "ℹ️ عن البوت",
        "language": "🌍 اللغة",
        "style": "🗣 الأسلوب",
        "length": "📏 الطول",
        "memory": "🧠 الذاكرة",
        "clear": "🧹 مسح السياق",
        "search": "🔍 بحث في السجل",
        "del_all": "🗑 مسح كل المحادثات",
        "delete_data": "🗑 مسح بياناتي",
        "owner": "👑 لوحة التحكم",
        "confirm": "✅ أيوه متأكد",
        "cancel": "↩️ لا، رجوع",
        "regen": "🔄 إعادة توليد",
        "cont": "➡️ إكمال",
        "short": "✂️ اختصار",
        "explain": "🔬 شرح",
        "copy": "📋 نسخ",
        "share": "🔗 مشاركة",
        "save": "⭐ حفظ",
        "open": "📂 فتح",
        "remove": "🗑 حذف",
        "stats": "📊 إحصائيات",
        "users": "👥 المستخدمين",
        "model": "🧩 الموديل",
        "features": "🔧 المميزات",
        "logs": "🧾 الأخطاء",
        "maintenance": "🛠 الصيانة",
        "next": "➡️",
        "prev": "⬅️",
    },
    "en": {
        "chat": "💬 Chat",
        "new": "🆕 New chat",
        "history": "🕘 History",
        "fav": "⭐ Favorites",
        "persona": "🎭 Persona",
        "settings": "⚙️ Settings",
        "help": "❓ Help",
        "about": "ℹ️ About",
        "language": "🌍 Language",
        "style": "🗣 Style",
        "length": "📏 Length",
        "memory": "🧠 Memory",
        "clear": "🧹 Clear context",
        "search": "🔍 Search history",
        "del_all": "🗑 Delete all chats",
        "delete_data": "🗑 Delete my data",
        "owner": "👑 Owner panel",
        "confirm": "✅ Yes, sure",
        "cancel": "↩️ No, back",
        "regen": "🔄 Regenerate",
        "cont": "➡️ Continue",
        "short": "✂️ Shorten",
        "explain": "🔬 Explain",
        "copy": "📋 Copy",
        "share": "🔗 Share",
        "save": "⭐ Save",
        "open": "📂 Open",
        "remove": "🗑 Delete",
        "stats": "📊 Stats",
        "users": "👥 Users",
        "model": "🧩 Model",
        "features": "🔧 Features",
        "logs": "🧾 Errors",
        "maintenance": "🛠 Maintenance",
        "next": "➡️",
        "prev": "⬅️",
    },
}


def m(key: str, lang: str = "ar") -> str:
    return MENU.get(lang, MENU["ar"]).get(key, MENU["ar"].get(key, key))


def _btn(text: str, data: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text, callback_data=data)


def _grid(items: list[InlineKeyboardButton], per_row: int = 2) -> list[list[InlineKeyboardButton]]:
    return [items[i : i + per_row] for i in range(0, len(items), per_row)]


def main_menu(lang: str = "ar", is_owner: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [_btn(m("chat", lang), "menu:chat"), _btn(m("new", lang), "hist:new")],
        [_btn(m("history", lang), "menu:history"), _btn(m("fav", lang), "menu:fav")],
        [_btn(m("persona", lang), "menu:persona"), _btn(m("settings", lang), "menu:settings")],
        [_btn(m("language", lang), "menu:lang")],
    ]
    locked = [
        _btn(f"{FEATURES['images']['emoji']} {label(FEATURES['images'], lang)}", "hint:images"),
        _btn(f"{FEATURES['files']['emoji']} {label(FEATURES['files'], lang)}", "hint:files"),
        _btn(f"{FEATURES['voice']['emoji']} {label(FEATURES['voice'], lang)}", "hint:voice"),
        _btn(f"{PAID_ONLY['image_gen']['emoji']} {label(PAID_ONLY['image_gen'], lang)}", "lock:image_gen"),
        _btn(
            f"{PAID_ONLY['google_search']['emoji']} {label(PAID_ONLY['google_search'], lang)}",
            "lock:google_search",
        ),
    ]
    rows.extend(_grid(locked, 2))
    rows.append([_btn(m("help", lang), "menu:help"), _btn(m("about", lang), "menu:about")])
    if is_owner:
        rows.append([_btn(m("owner", lang), "owner:home")])
    return InlineKeyboardMarkup(rows)


def chat_actions(lang: str = "ar") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [_btn(m("regen", lang), "act:regen"), _btn(m("cont", lang), "act:cont")],
            [_btn(m("short", lang), "act:short"), _btn(m("explain", lang), "act:explain")],
            [_btn(m("copy", lang), "act:copy"), _btn(m("share", lang), "act:share")],
            [_btn(m("save", lang), "act:fav"), _btn(m("new", lang), "hist:new")],
        ]
    )


def _choice_menu(current: str, options: dict, prefix: str, lang: str) -> InlineKeyboardMarkup:
    buttons = []
    for key, item in options.items():
        mark = "✅ " if key == current else ""
        buttons.append(_btn(f"{mark}{item['emoji']} {label(item, lang)}", f"{prefix}:set:{key}"))
    rows = _grid(buttons, 2)
    rows.append([_btn(m("cancel", lang), "menu:main")])
    return InlineKeyboardMarkup(rows)


def persona_menu(current: str, lang: str = "ar") -> InlineKeyboardMarkup:
    return _choice_menu(current, PERSONAS, "persona", lang)


def style_menu(current: str, lang: str = "ar") -> InlineKeyboardMarkup:
    return _choice_menu(current, STYLES, "style", lang)


def length_menu(current: str, lang: str = "ar") -> InlineKeyboardMarkup:
    return _choice_menu(current, LENGTHS, "length", lang)


def language_menu(current: str, lang: str = "ar") -> InlineKeyboardMarkup:
    return _choice_menu(current, LANGUAGES, "lang", lang)


def settings_menu(user: dict, lang: str = "ar") -> InlineKeyboardMarkup:
    memory_on = bool(user.get("memory_enabled"))
    memory_label = f"{m('memory', lang)}: {'✅' if memory_on else '❌'}"
    return InlineKeyboardMarkup(
        [
            [_btn(m("persona", lang), "menu:persona"), _btn(m("style", lang), "menu:style")],
            [_btn(m("length", lang), "menu:length"), _btn(m("language", lang), "menu:lang")],
            [_btn(memory_label, "mem:toggle")],
            [_btn(m("clear", lang), "menu:clear")],
            [_btn(m("delete_data", lang), "menu:deldata")],
            [_btn(m("cancel", lang), "menu:main")],
        ]
    )


def confirm_menu(action: str, lang: str = "ar") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [_btn(m("confirm", lang), f"menu:{action}:yes"), _btn(m("cancel", lang), "menu:main")],
        ]
    )


def history_menu(conversations: list, lang: str = "ar", page: int = 0, has_more: bool = False) -> InlineKeyboardMarkup:
    rows = []
    for conv in conversations:
        title = str(conv["title"])[:32]
        rows.append([_btn(f"📂 {title}", f"hist:open:{conv['id']}")])
    nav = []
    if page > 0:
        nav.append(_btn(m("prev", lang), f"hist:page:{page - 1}"))
    if has_more:
        nav.append(_btn(m("next", lang), f"hist:page:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([_btn(m("search", lang), "hist:search"), _btn(m("new", lang), "hist:new")])
    rows.append([_btn(m("del_all", lang), "hist:delall")])
    rows.append([_btn(m("cancel", lang), "menu:main")])
    return InlineKeyboardMarkup(rows)


def conversation_menu(conv_id: int, lang: str = "ar") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [_btn(m("remove", lang), f"hist:del:{conv_id}")],
            [_btn(m("cancel", lang), "menu:history")],
        ]
    )


def favorites_menu(favorites: list, lang: str = "ar") -> InlineKeyboardMarkup:
    rows = []
    for fav in favorites:
        snippet = str(fav["content"]).replace("\n", " ")[:28]
        rows.append([_btn(f"📄 {snippet}", f"fav:show:{fav['id']}")])
    rows.append([_btn(m("cancel", lang), "menu:main")])
    return InlineKeyboardMarkup(rows)


def favorite_item_menu(fav_id: int, lang: str = "ar") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [_btn(m("remove", lang), f"fav:del:{fav_id}")],
            [_btn(m("cancel", lang), "menu:fav")],
        ]
    )


def owner_menu(lang: str = "ar") -> InlineKeyboardMarkup:
    ar = lang == "ar"
    return InlineKeyboardMarkup(
        [
            [_btn(m("stats", lang), "owner:stats"), _btn(m("users", lang), "owner:users")],
            [_btn(m("model", lang), "owner:model"), _btn(m("features", lang), "owner:features")],
            [
                _btn("🧩 " + ("إعدادات AI" if ar else "AI settings"), "owner:ai"),
                _btn(m("logs", lang), "owner:logs"),
            ],
            [
                _btn("📢 " + ("إذاعة" if ar else "Broadcast"), "owner:bc:start"),
                _btn("💾 " + ("نسخة احتياطية" if ar else "Backup"), "owner:backup"),
            ],
            [
                _btn("♻️ " + ("استعادة" if ar else "Restore"), "owner:restore"),
                _btn("🔄 " + ("إعادة تشغيل" if ar else "Restart"), "owner:restart"),
            ],
            [
                _btn("🧾 " + ("سجل الإدارة" if ar else "Admin log"), "owner:adminlog"),
                _btn(m("maintenance", lang), "owner:maintenance"),
            ],
            [_btn(m("cancel", lang), "menu:main")],
        ]
    )


def model_menu(current: str, lang: str = "ar") -> InlineKeyboardMarkup:
    rows = []
    for key, item in MODELS.items():
        mark = "✅ " if key == current else ""
        rows.append([_btn(f"{mark}{item['label_ar']} — {note(item, lang)}", f"owner:model:{key}")])
    rows.append([_btn(m("cancel", lang), "owner:home")])
    return InlineKeyboardMarkup(rows)


def features_menu(features: dict, lang: str = "ar") -> InlineKeyboardMarkup:
    rows = []
    for key, item in FEATURES.items():
        if not item.get("available"):
            continue
        state = "✅" if features.get(key) else "❌"
        rows.append([_btn(f"{state} {item['emoji']} {label(item, lang)}", f"owner:feat:{key}")])
    rows.append([_btn(m("cancel", lang), "owner:home")])
    return InlineKeyboardMarkup(rows)


def confirm_kb(lang: str = "ar") -> InlineKeyboardMarkup:
    """Generic yes/no for sensitive operations. The answer is single use."""
    return InlineKeyboardMarkup(
        [[_btn(m("confirm", lang), "owner:yes"), _btn(m("cancel", lang), "owner:no")]]
    )


def broadcast_kb(lang: str = "ar") -> InlineKeyboardMarkup:
    send = "إرسال للكل" if lang == "ar" else "Send to all"
    return InlineKeyboardMarkup(
        [
            [_btn("📢 " + send, "owner:bc:send")],
            [_btn(m("cancel", lang), "owner:bc:cancel")],
        ]
    )


def broadcast_progress_kb(lang: str = "ar") -> InlineKeyboardMarkup:
    stop = "إيقاف" if lang == "ar" else "Stop"
    return InlineKeyboardMarkup([[_btn("⏹ " + stop, "owner:bc:stop")]])


def ai_panel_kb(lang: str = "ar") -> InlineKeyboardMarkup:
    test = "اختبار الاتصال" if lang == "ar" else "Test connection"
    reset = "إرجاع الافتراضي" if lang == "ar" else "Reset defaults"
    return InlineKeyboardMarkup(
        [
            [_btn("🎛 −", "owner:ai:temperature:-"), _btn("🎛 +", "owner:ai:temperature:+")],
            [_btn("🧠 −", "owner:ai:context:-"), _btn("🧠 +", "owner:ai:context:+")],
            [_btn("📊 −", "owner:ai:limit:-"), _btn("📊 +", "owner:ai:limit:+")],
            [_btn("🔌 " + test, "owner:ai:test")],
            [_btn("↩️ " + reset, "owner:ai:reset")],
            [_btn(m("cancel", lang), "owner:home")],
        ]
    )

