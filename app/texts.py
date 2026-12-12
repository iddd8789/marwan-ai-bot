"""All user-facing text, in Arabic and English."""

from __future__ import annotations

TEXTS: dict[str, dict[str, str]] = {
    "ar": {
        "welcome": (
            "🤖 <b>أهلاً {name} في {bot_name}</b>\n\n"
            "أنا مساعد ذكي شغال على Google Gemini. ابعتلي أي سؤال أو كلام وأنا أرد.\n\n"
            "أقدر أساعدك في: الشرح والتعليم، البرمجة والأكواد، الترجمة، الكتابة والتلخيص، "
            "وحل المسائل.\n\n"
            "الأوامر: /settings لتغيير الشخصية واللغة وأسلوب الرد، و/history لسجل محادثاتك، و/help لكل الأوامر."
        ),
        "welcome_back": "🤖 أهلاً بيك تاني يا {name}.\n\nابعت رسالتك أو اختار من القائمة.",
        "help": (
            "❓ <b>مساعدة</b>\n\n"
            "ابعت أي رسالة عادية وأنا أرد عليها. مفيش أزرار تحت الردود، كل حاجة بأوامر.\n\n"
            "/start البداية\n"
            "/new محادثة جديدة (بيمسح سياق الكلام السابق)\n"
            "/settings الشخصية واللغة وأسلوب الرد والطول والذاكرة\n"
            "/history سجل المحادثات والبحث فيه\n"
            "/fav الردود المحفوظة\n"
            "/regen إعادة توليد آخر رد\n"
            "/continue إكمال آخر رد\n"
            "/shorten اختصار آخر رد\n"
            "/explain شرح آخر رد بتفصيل\n"
            "/copy نسخ آخر رد\n"
            "/save حفظ آخر رد في المفضلة\n"
            "/about عن البوت\n"
            "/cancel إلغاء أي خطوة\n\n"
            "الصور والملفات والرسائل الصوتية: ابعتها على طول وأنا أرد عليها."
        ),
        "commands_list": (
            "⌨️ <b>الأوامر</b>\n\n"
            "/new محادثة جديدة\n"
            "/settings الإعدادات\n"
            "/history سجل المحادثات\n"
            "/fav المفضلة\n"
            "/regen إعادة توليد • /continue إكمال\n"
            "/shorten اختصار • /explain شرح\n"
            "/copy نسخ • /save حفظ\n"
            "/about عن البوت\n"
            "/help مساعدة"
        ),
        "menu_title": "🏠 <b>القائمة الرئيسية</b>\n\nاختار من تحت:",
        "chat_hint": "💬 ابعت رسالتك على طول وأنا أرد.\n\nتحت كل رد هتلاقي أزرار: إعادة توليد، إكمال، اختصار، شرح، نسخ، حفظ.",
        "choose": "اختار من تحت:",
        "back": "🔙 رجوع",
        "main_menu": "🏠 القائمة",
        "cancel_done": "✅ تمام، اتلغت.",
        "done": "✅ تم.",
        "about": (
            "ℹ️ <b>{bot_name}</b>\n\n"
            "بوت ذكاء اصطناعي على تليجرام شغال بـ Google Gemini.\n"
            "الإصدار: {version}\n"
            "الموديل الحالي: <code>{model}</code>\n\n"
            "مميزات مش متاحة على المفتاح المجاني: توليد الصور، والبحث في جوجل."
        ),
        "error_generic": "⚠️ حصل خطأ غير متوقع. جرّب تاني بعد شوية.",
        "error_rate_limit": (
            "⏳ جيميناي مشغول دلوقتي أو وصلنا لحد الطلبات المسموح في الدقيقة.\n"
            "استنى نص دقيقة وجرّب تاني."
        ),
        "error_key": "🔑 مفتاح Gemini غلط أو مش مفعّل. المالك محتاج يظبط المفتاح.",
        "error_model": "🧩 الموديل المطلوب مش موجود على المفتاح ده. جرّب /model تختار موديل تاني.",
        "error_safety": "🚫 جيميناي رفض يرد على الرسالة دي. جرّب تصيغها بشكل تاني.",
        "error_empty": "🤔 مجاش رد من الموديل. جرّب تاني.",
        "error_network": "🌐 في مشكلة في الاتصال بجيميناي. جرّب تاني بعد شوية.",
        "error_too_long": "✂️ الرد طويل أوي فاتقطع. تقدر تدوس ➡️ إكمال وأنا أكمل.",
        "blocked": "🚫 حسابك محظور من استخدام البوت.",
        "maintenance": "🛠 البوت في وضع الصيانة دلوقتي. جرّب تاني بعد شوية.",
        "feature_disabled": "🔒 الميزة دي مقفولة دلوقتي من إدارة البوت.",
        "limit_reached": "⏳ وصلت لحد {limit} طلب في اليوم. المحاولة تاني بكرة إن شاء الله.",
        "chat_new": "🆕 بدأنا محادثة جديدة. السياق القديم مش هيأثر على الردود.",
        "chat_deleted": "🗑 المحادثة اتمسحت.",
        "actions_hint": "تقدر تكمل من الأزرار تحت 👇",
        "copy_hint": "📋 الرسالة دي جاهزة للنسخ، دوس عليها مطولاً أو على أيقونة النسخ.",
        "nothing_to_regenerate": "مفيش رد سابق أعيده. ابعت سؤالك الأول.",
        "regenerate_done": "🔄 عملت الرد تاني:",
        "persona_title": "🎭 <b>اختار شخصية المساعد</b>\n\nالحالية: {current}",
        "persona_set": "✅ الشخصية بقت: {value}",
        "style_title": "🗣 <b>اختار أسلوب الرد</b>\n\nالحالي: {current}",
        "style_set": "✅ الأسلوب بقى: {value}",
        "length_title": "📏 <b>اختار طول الرد</b>\n\nالحالي: {current}",
        "length_set": "✅ الطول بقى: {value}",
        "language_title": "🌍 <b>اختار لغة البوت</b>\n\nالحالية: {current}",
        "language_set": "✅ اللغة بقت: {value}",
        "settings_title": (
            "⚙️ <b>الإعدادات</b>\n\n"
            "🎭 الشخصية: {persona}\n"
            "🗣 الأسلوب: {style}\n"
            "📏 الطول: {length}\n"
            "🌍 اللغة: {language}\n"
            "🧠 الذاكرة: {memory}\n"
            "💬 سياق المحادثة: {context} رسالة\n"
            "📊 طلبات النهاردة: {usage}/{limit}"
        ),
        "memory_on": "مفتوحة",
        "memory_off": "مقفولة",
        "memory_toggled_on": "🧠 الذاكرة اتفتحت: هفضل فاكر سياق المحادثة.",
        "memory_toggled_off": "🧠 الذاكرة اتقفلت: هرد على كل رسالة لوحدها.",
        "settings_context": "🧠 سياق المحادثة الحالي: {context} رسالة.",
        "settings_cleared": "🧹 سياق المحادثة اتمسح. نبدأ من جديد.",
        "settings_delete_all_confirm": (
            "⚠️ ده هيمسح كل محادثاتك ومفضلتك من البوت نهائي.\n"
            "متأكد؟"
        ),
        "settings_delete_all_done": "🗑 كل بياناتك اتمسحت.",
        "history_title": "🕘 <b>سجل المحادثات</b>\n\nاختار محادثة تفتحها:",
        "history_empty": "🕘 مفيش محادثات محفوظة لسه. ابعت رسالة وابدأ.",
        "history_open_title": "🕘 <b>{title}</b>\n{date}\n\n{preview}",
        "history_preview_empty": "(المحادثة فاضية)",
        "history_deleted": "🗑 المحادثة اتمسحت.",
        "history_delete_all_confirm": "⚠️ هتمسح كل المحادثات. متأكد؟",
        "history_delete_all_done": "🗑 كل المحادثات اتمسحت.",
        "history_search_prompt": "🔍 ابعت كلمة أو جملة وأنا أدور في سجل محادثاتك.\n(/cancel للإلغاء)",
        "history_search_empty": "🔍 مفيش نتائج للبحث ده.",
        "history_search_results": "🔍 <b>نتائج البحث عن:</b> <code>{query}</code>",
        "history_new_created": "🆕 محادثة جديدة جاهزة.",
        "fav_title": "⭐ <b>المفضلة</b>\n\nالردود اللي حفظتها:",
        "fav_empty": "⭐ مفيش حاجة في المفضلة. دوس ⭐ تحت أي رد تحفظه.",
        "fav_added": "⭐ اتحفظ في المفضلة.",
        "fav_removed": "🗑 اتشال من المفضلة.",
        "fav_full": "⭐ المفضلة وصلت لحد {limit} عنصر. امسح حاجة الأول.",
        "locked_title": "🔒 <b>الميزة دي مش متاحة</b>",
        "locked_paid": "🔒 <b>{feature}</b>\n\n{reason}",
        "locked_phase2": "🔒 <b>{feature}</b>\n\nالميزة دي جاية في المرحلة الجاية من المشروع، والكود بتاعها لسه مش متظبط.",
        "owner_only": "⛔ الأمر ده للمالك بس.",
        "owner_home": (
            "👑 <b>لوحة التحكم</b>\n\n"
            "👥 المستخدمين: {total_users} (نشطين ٧ أيام: {active_7d})\n"
            "🆕 النهاردة: {new_today} • الأسبوع: {new_week}\n"
            "💬 الرسائل: {total_messages} • 🤖 طلبات AI: {ai_requests}\n"
            "🗂 المحادثات: {conversations} • 🚫 محظورين: {blocked}\n"
            "🧩 الموديل: <code>{model}</code>\n"
            "🛠 الصيانة: {maintenance}\n"
            "⏱ التشغيل: {uptime}"
        ),
        "owner_on": "مفعّلة",
        "owner_off": "مقفولة",
        "owner_users": "👥 <b>آخر {count} مستخدم</b>\n\n{rows}",
        "owner_user_info": (
            "👤 <b>مستخدم {user_id}</b>\n\n"
            "الاسم: {name}\n"
            "اليوزر: {username}\n"
            "تاريخ التسجيل: {created}\n"
            "آخر نشاط: {last_seen}\n"
            "الرسائل: {messages} • طلبات AI: {requests}\n"
            "الشخصية: {persona} • اللغة: {language}\n"
            "محظور: {blocked}"
        ),
        "owner_not_found": "❓ مفيش مستخدم بالـ ID ده.",
        "owner_ban_ok": "🚫 المستخدم {user_id} اتحظر.",
        "owner_unban_ok": "✅ المستخدم {user_id} اتفك الحظر عنه.",
        "owner_model": "🧩 <b>موديلات Gemini المتاحة</b>\n\nالحالي: <code>{model}</code>\n\n{rows}",
        "owner_model_set": "✅ الموديل بقى: <code>{model}</code>",
        "owner_model_unknown": "❓ الموديل ده مش في القائمة. استخدم /model تشوف المتاح.",
        "owner_features": "🔧 <b>مميزات البوت</b>\n\n{rows}",
        "owner_feature_on": "✅ الميزة {feature} اتفتحت.",
        "owner_feature_off": "🔒 الميزة {feature} اتقفلت.",
        "owner_feature_unknown": "❓ مفيش ميزة بالاسم ده. استخدم /features.",
        "owner_logs": "🧾 <b>آخر الأخطاء</b>\n\n{rows}",
        "owner_logs_empty": "🧾 مفيش أخطاء مسجلة. تمام.",
        "owner_maintenance_on": "🛠 وضع الصيانة اتفتح. المستخدمين هيشوفوا رسالة الصيانة.",
        "owner_maintenance_off": "✅ وضع الصيانة اتقفل.",
        "owner_no_owner_id": (
            "⚠️ مفيش OWNER_ID في ملف .env، فمفيش حد يقدر يستخدم أوامر الإدارة.\n"
            "هات الـ ID بتاعك من /whoami وحطه في .env."
        ),
        "whoami": "🆔 الـ ID بتاعك: <code>{user_id}</code>",
        "not_text": "ابعت رسالة نصية بس دلوقتي. الصور والملفات والفويس في المرحلة الجاية.",
        "saved": "✅ اتحفظ.",
        "bc_prompt": (
            "📢 <b>إذاعة</b>\n\nابعت الرسالة اللي عايز تبعتها لكل المستخدمين "
            "(نص، صورة، فيديو، أو ملف).\nهتشوف معاينة وتأكيد قبل الإرسال.\n\n/cancel للإلغاء."
        ),
        "bc_preview": (
            "📢 <b>معاينة الإذاعة</b>\n\nالرسالة اللي فوق دي هي اللي هتتبعت.\n"
            "هتوصل لـ <b>{count}</b> مستخدم (المحظورين مستثنيين).\n\nتأكد؟"
        ),
        "bc_sending": "📢 جاري الإرسال... {done}/{total}",
        "bc_done": "✅ الإذاعة خلصت.\n\nنجح: {sent}\nفشل: {failed}\nالإجمالي: {total}",
        "bc_cancelled": "↩️ الإذاعة اتلغت، مفيش حاجة اتبعتت.",
        "bc_stopped": "⏹ الإذاعة اتوقفت.\n\nنجح: {sent}\nفشل: {failed}",
        "bc_no_draft": "📢 مفيش رسالة جاهزة. استخدم /broadcast الأول.",
        "backup_done": "💾 النسخة الاحتياطية جاهزة ({size}).",
        "backup_failed": "⚠️ النسخ الاحتياطي فشل: {error}",
        "restore_prompt": (
            "♻️ <b>استعادة نسخة احتياطية</b>\n\nابعت ملف قاعدة البيانات (bot-....db).\n"
            "هفحصه الأول، وبعدها هطلب منك تأكيد. مش هيتمسح أي حاجة قبل التأكيد.\n\n/cancel للإلغاء."
        ),
        "restore_invalid": "❌ الملف ده مش نسخة صحيحة من قاعدة بيانات البوت. جرّب ملف تاني أو /cancel.",
        "restore_confirm": (
            "♻️ <b>تأكيد الاستعادة</b>\n\nالملف سليم وفيه {users} مستخدم و{chats} محادثة.\n"
            "قبل الاستعادة هعمل نسخة أمان من قاعدة البيانات الحالية.\n\nمتأكد؟"
        ),
        "restore_done": (
            "✅ الاستعادة تمت.\nنسخة الأمان: {backup}\n\n"
            "افتح /restart عشان البوت يشتغل على البيانات الجديدة من الأول."
        ),
        "restore_failed": "⚠️ الاستعادة فشلت: {error}\nقاعدة البيانات القديمة زي ما هي.",
        "restart_confirm": "♻️ إعادة تشغيل البوت هتقطع أي رد شغال دلوقتي. متأكد؟",
        "restarting": "♻️ بجرب أعيد التشغيل...",
        "confirm_yes": "✅ أيوه، نفذ",
        "confirm_no": "↩️ لا، إلغاء",
        "cancelled": "↩️ اتلغى.",
        "ai_panel": (
            "🧩 <b>إعدادات الذكاء الاصطناعي</b>\n\n"
            "🎛 درجة الإبداع: <code>{temperature}</code>\n"
            "🧠 سياق المحادثة: <code>{context}</code> رسالة\n"
            "📊 حد الطلبات اليومي: <code>{limit}</code>\n"
            "🔤 الموديل: <code>{model}</code>"
        ),
        "ai_reset_done": "✅ إعدادات الذكاء الاصطناعي رجعت للافتراضي.",
        "ai_test_ok": "✅ اتصال Gemini شغال: {detail}",
        "ai_test_fail": "❌ اتصال Gemini فشل: {detail}",
        "admins_title": "👥 <b>المشرفين المساعدين</b>\n\n{rows}",
        "admins_empty": "👥 مفيش مشرفين مساعدين. ضيف واحد بـ /addadmin <ID>.",
        "admin_added": "✅ المستخدم {user_id} بقى مشرف مساعد (قراءة فقط: إحصائيات ومستخدمين وأخطاء).",
        "admin_removed": "🗑 المستخدم {user_id} اتشال من المشرفين.",
        "admin_is_owner": "👑 ده المالك نفسه، مش محتاج صلاحية.",
        "adminlog_title": "🧾 <b>آخر عمليات الإدارة</b>\n\n{rows}",
        "adminlog_empty": "🧾 مفيش عمليات إدارة مسجلة.",
        "helpadmin": (
            "👑 <b>أوامر الإدارة</b>\n\n"
            "/admin لوحة التحكم\n/stats إحصائيات\n/users المستخدمين\n/user &lt;ID&gt; بيانات مستخدم\n"
            "/ban &lt;ID&gt و /unban &lt;ID&gt\n/broadcast إذاعة بمعاينة وتأكيد\n"
            "/maintenance و /unmaintenance\n/restart إعادة تشغيل (بتأكيد)\n"
            "/backup نسخة احتياطية\n/restore استعادة نسخة (بتأكيد)\n"
            "/model و /setmodel\n/aisettings إعدادات الذكاء الاصطناعي\n"
            "/features تشغيل وإيقاف المميزات\n/logs الأخطاء\n/adminlog عمليات الإدارة\n"
            "/admins و /addadmin و /removeadmin"
        ),

        "media_hint_photo": "🖼 ابعت الصورة، ولو عايز اسأل عليها اكتب سؤالك في نفس الرسالة (caption).\n\nأقدر أقرا اللي فيها وأشرحها وأرد على أسئلتك عنها.",
        "media_hint_file": "📄 ابعت ملف PDF أو Word أو TXT، واكتب سؤالك معاه لو عايز.\n\nهقراه وألخصه وأرد على أي سؤال فيه. أقصى حجم 15 ميجا.",
        "media_hint_voice": "🎙 ابعت رسالة صوتية وأنا أسمعها وأرد.\n\nهكتبلك ملخص سريع لكلامك وبعدها الرد.",
        "file_too_large": "📦 الملف أكبر من 15 ميجا، مش هقدر أنزّله. ابعت نسخة أصغر.",
        "unsupported_file": "📄 نوع الملف ده مش مدعوم. المدعوم: PDF، Word (docx)، TXT، CSV، JSON، وأكواد نصية.",
        "media_failed": "⚠️ مش عارف أنزّل الملف من تليجرام. جرّب تبعته تاني.",
        "video_unsupported": "🎬 الفيديو والستيكرز لسه مش مدعومين. ابعت صورة أو ملف أو فويس.",
    },
    "en": {
        "welcome": (
            "🤖 <b>Welcome {name} to {bot_name}</b>\n\n"
            "I'm an AI assistant running on Google Gemini. Send me anything and I'll answer.\n\n"
            "I can help with explanations, coding, translation, writing, summaries and problem solving.\n\n"
            "Commands: /settings to change persona, language and answer style, /history for your chats, /help for everything."
        ),
        "welcome_back": "🤖 Welcome back, {name}.\n\nSend a message or pick from the menu.",
        "help": (
            "❓ <b>Help</b>\n\n"
            "Send any message and I'll answer. No buttons under replies; everything is a command.\n\n"
            "/start start\n"
            "/new new chat (clears the previous context)\n"
            "/settings persona, language, style, length, memory\n"
            "/history chat history and search\n"
            "/fav saved answers\n"
            "/regen regenerate the last answer\n"
            "/continue continue the last answer\n"
            "/shorten shorten the last answer\n"
            "/explain explain the last answer in depth\n"
            "/copy copy the last answer\n"
            "/save save the last answer to favorites\n"
            "/about about\n"
            "/cancel cancel a step\n\n"
            "Photos, files and voice notes: just send them."
        ),
        "commands_list": (
            "⌨️ <b>Commands</b>\n\n"
            "/new new chat\n"
            "/settings settings\n"
            "/history chat history\n"
            "/fav favorites\n"
            "/regen regenerate • /continue continue\n"
            "/shorten shorten • /explain explain\n"
            "/copy copy • /save save\n"
            "/about about\n"
            "/help help"
        ),
        "menu_title": "🏠 <b>Main menu</b>\n\nPick one:",
        "chat_hint": "💬 Just send your message and I'll answer.\n\nUnder every reply you get buttons: regenerate, continue, shorten, explain, copy, save.",
        "choose": "Pick one:",
        "back": "🔙 Back",
        "main_menu": "🏠 Menu",
        "cancel_done": "✅ Cancelled.",
        "done": "✅ Done.",
        "about": (
            "ℹ️ <b>{bot_name}</b>\n\n"
            "A Telegram AI assistant running on Google Gemini.\n"
            "Version: {version}\n"
            "Current model: <code>{model}</code>\n\n"
            "Not available on the free key: image generation and Google search."
        ),
        "error_generic": "⚠️ Something went wrong. Try again in a moment.",
        "error_rate_limit": "⏳ Gemini is busy or we hit the per-minute limit. Try again in half a minute.",
        "error_key": "🔑 The Gemini key is wrong or inactive. The owner needs to fix it.",
        "error_model": "🧩 That model is not available on this key. Try /model to pick another.",
        "error_safety": "🚫 Gemini refused this request. Try phrasing it differently.",
        "error_empty": "🤔 The model returned nothing. Try again.",
        "error_network": "🌐 Can't reach Gemini right now. Try again shortly.",
        "error_too_long": "✂️ The answer was cut. Press ➡️ Continue and I'll finish it.",
        "blocked": "🚫 Your account is blocked from using this bot.",
        "maintenance": "🛠 The bot is in maintenance mode. Try again later.",
        "feature_disabled": "🔒 This feature is switched off by the bot owner.",
        "limit_reached": "⏳ You reached the daily limit of {limit} requests. Try again tomorrow.",
        "chat_new": "🆕 New chat started. The old context no longer affects answers.",
        "chat_deleted": "🗑 Chat deleted.",
        "actions_hint": "You can continue from the buttons below 👇",
        "copy_hint": "📋 Ready to copy: long press the message or tap the copy icon.",
        "nothing_to_regenerate": "There's no previous answer to regenerate. Send your question first.",
        "regenerate_done": "🔄 Regenerated:",
        "persona_title": "🎭 <b>Choose the assistant persona</b>\n\nCurrent: {current}",
        "persona_set": "✅ Persona set to: {value}",
        "style_title": "🗣 <b>Choose the answer style</b>\n\nCurrent: {current}",
        "style_set": "✅ Style set to: {value}",
        "length_title": "📏 <b>Choose the answer length</b>\n\nCurrent: {current}",
        "length_set": "✅ Length set to: {value}",
        "language_title": "🌍 <b>Choose the bot language</b>\n\nCurrent: {current}",
        "language_set": "✅ Language set to: {value}",
        "settings_title": (
            "⚙️ <b>Settings</b>\n\n"
            "🎭 Persona: {persona}\n"
            "🗣 Style: {style}\n"
            "📏 Length: {length}\n"
            "🌍 Language: {language}\n"
            "🧠 Memory: {memory}\n"
            "💬 Context: {context} messages\n"
            "📊 Requests today: {usage}/{limit}"
        ),
        "memory_on": "on",
        "memory_off": "off",
        "memory_toggled_on": "🧠 Memory on: I'll keep the chat context.",
        "memory_toggled_off": "🧠 Memory off: each message is answered on its own.",
        "settings_context": "🧠 Current context: {context} messages.",
        "settings_cleared": "🧹 Chat context cleared. Starting fresh.",
        "settings_delete_all_confirm": "⚠️ This deletes all your chats and favorites for good.\nAre you sure?",
        "settings_delete_all_done": "🗑 All your data was deleted.",
        "history_title": "🕘 <b>Chat history</b>\n\nOpen a chat:",
        "history_empty": "🕘 No saved chats yet. Send a message to start one.",
        "history_open_title": "🕘 <b>{title}</b>\n{date}\n\n{preview}",
        "history_preview_empty": "(empty chat)",
        "history_deleted": "🗑 Chat deleted.",
        "history_delete_all_confirm": "⚠️ This deletes every chat. Are you sure?",
        "history_delete_all_done": "🗑 All chats deleted.",
        "history_search_prompt": "🔍 Send a word or phrase and I'll search your chats.\n(/cancel to stop)",
        "history_search_empty": "🔍 No matches.",
        "history_search_results": "🔍 <b>Results for:</b> <code>{query}</code>",
        "history_new_created": "🆕 New chat ready.",
        "fav_title": "⭐ <b>Favorites</b>\n\nAnswers you saved:",
        "fav_empty": "⭐ Nothing saved yet. Press ⭐ under any answer.",
        "fav_added": "⭐ Saved to favorites.",
        "fav_removed": "🗑 Removed from favorites.",
        "fav_full": "⭐ Favorites reached {limit} items. Remove one first.",
        "locked_title": "🔒 <b>Not available</b>",
        "locked_paid": "🔒 <b>{feature}</b>\n\n{reason}",
        "locked_phase2": "🔒 <b>{feature}</b>\n\nThis feature ships in the next phase; its code is not wired yet.",
        "owner_only": "⛔ Owner only.",
        "owner_home": (
            "👑 <b>Owner panel</b>\n\n"
            "👥 Users: {total_users} (active 7d: {active_7d})\n"
            "🆕 Today: {new_today} • Week: {new_week}\n"
            "💬 Messages: {total_messages} • 🤖 AI requests: {ai_requests}\n"
            "🗂 Chats: {conversations} • 🚫 Blocked: {blocked}\n"
            "🧩 Model: <code>{model}</code>\n"
            "🛠 Maintenance: {maintenance}\n"
            "⏱ Uptime: {uptime}"
        ),
        "owner_on": "on",
        "owner_off": "off",
        "owner_users": "👥 <b>Last {count} users</b>\n\n{rows}",
        "owner_user_info": (
            "👤 <b>User {user_id}</b>\n\n"
            "Name: {name}\n"
            "Username: {username}\n"
            "Joined: {created}\n"
            "Last seen: {last_seen}\n"
            "Messages: {messages} • AI requests: {requests}\n"
            "Persona: {persona} • Language: {language}\n"
            "Blocked: {blocked}"
        ),
        "owner_not_found": "❓ No user with that ID.",
        "owner_ban_ok": "🚫 User {user_id} blocked.",
        "owner_unban_ok": "✅ User {user_id} unblocked.",
        "owner_model": "🧩 <b>Gemini models</b>\n\nCurrent: <code>{model}</code>\n\n{rows}",
        "owner_model_set": "✅ Model set to <code>{model}</code>",
        "owner_model_unknown": "❓ Unknown model. Use /model to see the list.",
        "owner_features": "🔧 <b>Features</b>\n\n{rows}",
        "owner_feature_on": "✅ Feature {feature} is on.",
        "owner_feature_off": "🔒 Feature {feature} is off.",
        "owner_feature_unknown": "❓ No feature with that name. Use /features.",
        "owner_logs": "🧾 <b>Recent errors</b>\n\n{rows}",
        "owner_logs_empty": "🧾 No errors logged.",
        "owner_maintenance_on": "🛠 Maintenance mode on. Users see the maintenance message.",
        "owner_maintenance_off": "✅ Maintenance mode off.",
        "owner_no_owner_id": (
            "⚠️ No OWNER_ID in .env, so nobody can use admin commands.\n"
            "Get your ID from /whoami and put it in .env."
        ),
        "whoami": "🆔 Your ID: <code>{user_id}</code>",
        "not_text": "Send text for now. Images, files and voice arrive in the next phase.",
        "saved": "✅ Saved.",
        "bc_prompt": (
            "📢 <b>Broadcast</b>\n\nSend the message you want every user to get "
            "(text, photo, video or file).\nYou'll see a preview and confirm before it goes out.\n\n/cancel to stop."
        ),
        "bc_preview": (
            "📢 <b>Broadcast preview</b>\n\nThe message above is what will be sent.\n"
            "It reaches <b>{count}</b> users (blocked users excluded).\n\nConfirm?"
        ),
        "bc_sending": "📢 Sending... {done}/{total}",
        "bc_done": "✅ Broadcast finished.\n\nSent: {sent}\nFailed: {failed}\nTotal: {total}",
        "bc_cancelled": "↩️ Broadcast cancelled, nothing was sent.",
        "bc_stopped": "⏹ Broadcast stopped.\n\nSent: {sent}\nFailed: {failed}",
        "bc_no_draft": "📢 No message ready. Start with /broadcast.",
        "backup_done": "💾 Backup ready ({size}).",
        "backup_failed": "⚠️ Backup failed: {error}",
        "restore_prompt": (
            "♻️ <b>Restore a backup</b>\n\nSend the database file (bot-....db).\n"
            "I'll check it first, then ask you to confirm. Nothing is deleted before you confirm.\n\n/cancel to stop."
        ),
        "restore_invalid": "❌ That file isn't a valid bot database. Send another one or /cancel.",
        "restore_confirm": (
            "♻️ <b>Confirm restore</b>\n\nThe file is valid: {users} users and {chats} chats.\n"
            "I'll take a safety backup of the current database first.\n\nSure?"
        ),
        "restore_done": (
            "✅ Restore done.\nSafety backup: {backup}\n\n"
            "Run /restart so the bot starts fresh on the new data."
        ),
        "restore_failed": "⚠️ Restore failed: {error}\nThe old database is untouched.",
        "restart_confirm": "♻️ Restarting drops any reply in flight. Sure?",
        "restarting": "♻️ Restarting...",
        "confirm_yes": "✅ Yes, do it",
        "confirm_no": "↩️ No, cancel",
        "cancelled": "↩️ Cancelled.",
        "ai_panel": (
            "🧩 <b>AI settings</b>\n\n"
            "🎛 Temperature: <code>{temperature}</code>\n"
            "🧠 Context: <code>{context}</code> messages\n"
            "📊 Daily limit: <code>{limit}</code>\n"
            "🔤 Model: <code>{model}</code>"
        ),
        "ai_reset_done": "✅ AI settings back to defaults.",
        "ai_test_ok": "✅ Gemini reachable: {detail}",
        "ai_test_fail": "❌ Gemini failed: {detail}",
        "admins_title": "👥 <b>Assistant admins</b>\n\n{rows}",
        "admins_empty": "👥 No assistant admins yet. Add one with /addadmin <ID>.",
        "admin_added": "✅ User {user_id} is now an assistant admin (read-only: stats, users, errors).",
        "admin_removed": "🗑 User {user_id} removed from admins.",
        "admin_is_owner": "👑 That's the owner, no grant needed.",
        "adminlog_title": "🧾 <b>Recent admin actions</b>\n\n{rows}",
        "adminlog_empty": "🧾 No admin actions logged.",
        "helpadmin": (
            "👑 <b>Admin commands</b>\n\n"
            "/admin panel\n/stats stats\n/users users\n/user &lt;ID&gt; user details\n"
            "/ban &lt;ID&gt and /unban &lt;ID&gt\n/broadcast broadcast with preview and confirm\n"
            "/maintenance and /unmaintenance\n/restart restart (confirmed)\n"
            "/backup backup\n/restore restore (confirmed)\n"
            "/model and /setmodel\n/aisettings AI settings\n"
            "/features feature switches\n/logs errors\n/adminlog admin actions\n"
            "/admins, /addadmin, /removeadmin"
        ),

        "media_hint_photo": "🖼 Send a photo, and add your question as the caption if you have one.\n\nI can read what is in it, explain it and answer questions about it.",
        "media_hint_file": "📄 Send a PDF, Word or TXT file, with your question if you like.\n\nI'll read it, summarise it and answer questions about it. Max 15MB.",
        "media_hint_voice": "🎙 Send a voice message and I'll listen and answer.\n\nI'll open with a quick summary of what you said.",
        "file_too_large": "📦 That file is over 15MB, I can't download it. Send a smaller one.",
        "unsupported_file": "📄 That file type isn't supported. Supported: PDF, Word (docx), TXT, CSV, JSON and text code files.",
        "media_failed": "⚠️ Couldn't download the file from Telegram. Try sending it again.",
        "video_unsupported": "🎬 Video and stickers aren't supported yet. Send a photo, file or voice note.",
    },
}


def t(key: str, lang: str = "ar", **kwargs: object) -> str:
    """Look up a text key, falling back to Arabic and then to the key itself."""
    table = TEXTS.get(lang) or TEXTS["ar"]
    template = table.get(key) or TEXTS["ar"].get(key) or key
    if not kwargs:
        return template
    try:
        return template.format(**kwargs)
    except (KeyError, IndexError, ValueError):
        return template


def label(item: dict[str, object], lang: str = "ar") -> str:
    """Pick the Arabic or English label out of a constants entry."""
    return str(item.get("label_ar" if lang == "ar" else "label_en") or item.get("label_en") or "")


def note(item: dict[str, object], lang: str = "ar") -> str:
    return str(item.get("note_ar" if lang == "ar" else "note_en") or "")


def prompt_text(item: dict[str, object], lang: str = "ar") -> str:
    return str(item.get("prompt_ar" if lang == "ar" else "prompt_en") or "")


def instruction_text(item: dict[str, object], lang: str = "ar") -> str:
    return str(item.get("instruction_ar" if lang == "ar" else "instruction_en") or "")
