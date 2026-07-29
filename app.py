import gzip
import os
import shutil
import sqlite3
from urllib.parse import quote
import streamlit as st

# 1. فك ضغط قاعدة البيانات بآمان وبدون استهلاك للـ RAM (Streaming)
if not os.path.exists("database.db") and os.path.exists("database.db.gz"):
    with gzip.open("database.db.gz", "rb") as f_in:
        with open("database.db", "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)

# 2. إعدادات الصفحة
st.set_page_config(
    page_title="نتيجة الثانوية العامة 2026",
    page_icon="🎓",
    layout="centered",
)

MAX_SCORE = 320  # المجموع الكلي

# 3. تنسيق التصميم بالألوان والخطوط (Custom CSS)
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap');

    /* خلفية الصفحة العامة */
    html, body, [class*="css"], .stApp {
        font-family: 'Cairo', sans-serif !important;
        direction: rtl;
        text-align: right;
        background: linear-gradient(135deg, #f5ece1 0%, #e5d7c3 100%) !important;
        background-attachment: fixed !important;
    }

    /* إخفاء عناصر استريمليت الافتراضية */
    #MainMenu, footer, header {visibility: hidden;}

    /* ضبط العرض الرئيسي */
    .main .block-container {
        max-width: 850px;
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }

    /* مربع الهيدر الكحلي */
    .header-box {
        background-color: #1d2b3a;
        color: #ffffff;
        padding: 30px 20px;
        border-radius: 20px 20px 0 0;
        text-align: center;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    .header-title {
        font-size: 32px;
        font-weight: 800;
        margin-bottom: 5px;
        color: #ffffff;
    }
    .header-sub {
        font-size: 14px;
        color: #cbd5e1;
        margin-bottom: 15px;
    }

    /* حقول الإدخال */
    div[data-baseweb="input"] {
        border-radius: 12px !important;
        border: 1px solid #e2e8f0 !important;
        background-color: #ffffff !important;
    }

    /* الأزرار العنابية */
    .stButton > button {
        width: 100%;
        background-color: #800f13 !important;
        color: white !important;
        font-weight: 700 !important;
        font-size: 16px !important;
        border-radius: 10px !important;
        padding: 10px 0 !important;
        border: none !important;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        background-color: #5c0a0d !important;
        box-shadow: 0 4px 12px rgba(128, 15, 19, 0.3);
    }

    /* بانر التليجرام */
    .telegram-banner {
        background-color: #f7eedd;
        border: 1px dashed #c2a886;
        color: #1d2b3a;
        padding: 12px 20px;
        border-radius: 12px;
        text-align: center;
        font-size: 15px;
        font-weight: 700;
        margin: 20px 0 10px 0;
    }
    .telegram-banner a {
        color: #800f13 !important;
        text-decoration: underline;
        font-weight: 800;
        margin-right: 5px;
    }

    /* كروت النتيجة */
    .result-card {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 15px;
        padding: 15px 10px;
        text-align: center;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
        margin-bottom: 10px;
    }
    .result-title {
        color: #64748b;
        font-size: 12px;
        font-weight: 600;
    }
    .result-val {
        color: #1e293b;
        font-size: 18px;
        font-weight: 800;
        margin-top: 4px;
    }
    .student-name-box {
        background-color: #ffffff;
        border-right: 5px solid #800f13;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
        font-size: 20px;
        font-weight: 700;
        color: #1e293b;
        margin: 20px 0 15px 0;
    }

    /* تخصيص شريط التقدم */
    .stProgress > div > div > div > div {
        background-color: #800f13 !important;
    }
    </style>
""",
    unsafe_allow_html=True,
)

# 4. الهيدر الكحلي
st.markdown(
    """
    <div class="header-box">
        <div class="header-title">نتيجة الثانوية العامة 2026</div>
        <div class="header-sub">ابحث برقم الجلوس أو بالاسم للحصول على النتيجة فوراً</div>
    </div>
""",
    unsafe_allow_html=True,
)


# 5. دوال الاستعلام من قاعدة البيانات
@st.cache_data(ttl=3600)
def search_by_seat(seat_num):
    conn = sqlite3.connect("file:database.db?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM students WHERE seating_no = ?", (str(seat_num),)
    )
    results = cursor.fetchall()
    conn.close()
    return [dict(row) for row in results]


@st.cache_data(ttl=3600)
def search_by_name(name):
    conn = sqlite3.connect("file:database.db?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM students WHERE arabic_name LIKE ? LIMIT 50",
        (f"%{name}%",),
    )
    results = cursor.fetchall()
    conn.close()
    return [dict(row) for row in results]


@st.cache_data(ttl=3600)
def get_student_rank(total_score):
    try:
        conn = sqlite3.connect("file:database.db?mode=ro", uri=True)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT COUNT(*) + 1 FROM students WHERE total_degree > ?",
            (float(total_score),),
        )
        rank = cursor.fetchone()[0]
        conn.close()
        return rank
    except Exception:
        return "-"


try:
    # 6. خيارات البحث
    col_seat, col_name = st.columns(2)

    with col_seat:
        st.markdown("##### 📍 البحث برقم الجلوس")
        with st.form("seat_form"):
            seat_num = st.text_input("رقم الجلوس:", placeholder="مثال: 2001974")
            btn_seat = st.form_submit_button("عرض النتيجة 🔍")

    with col_name:
        st.markdown("##### 👤 البحث بالاسم")
        with st.form("name_form"):
            student_name = st.text_input("الاسم:", placeholder="مثال: محمد عصام")
            btn_name = st.form_submit_button("بحث بالاسم 🔍")

    # 7. بانر قناة التليجرام
    st.markdown(
        """
        <div class="telegram-banner">
            📢 تابعنا على التليجرام لمعرفة جديد النتائج والخدمات: 
            <a href="https://t.me/Highschool0000" target="_blank">t.me/Highschool0000 ↗</a>
        </div>
    """,
        unsafe_allow_html=True,
    )

    # 8. منطق البحث والعرض
    results = None

    if btn_seat and seat_num.strip():
        results = search_by_seat(seat_num.strip())
    elif btn_name and student_name.strip():
        results = search_by_name(student_name.strip())

    if results is not None:
        if len(results) > 0:
            for row in results:
                # استخراج البيانات والحسابات
                total_score = row.get("total_degree", 0)

                try:
                    score_num = float(total_score)
                    pct_val = (score_num / MAX_SCORE) * 100
                    percentage_str = f"{pct_val:.2f}%"
                    rank_num = get_student_rank(score_num)
                    rank_str = f"#{rank_num:,}" if isinstance(rank_num, int) else "-"
                except (ValueError, TypeError):
                    score_num = 0.0
                    pct_val = 0.0
                    percentage_str = "-"
                    rank_str = "-"

                # 🎉 إطلاق البالونات تلقائياً للمتفوقين الحاصلين على 85% أو أكثر
                if pct_val >= 85:
                    st.balloons()

                st.markdown(
                    f'<div class="student-name-box">👤 الطالب/ة:'
                    f' {row.get("arabic_name", "")}</div>',
                    unsafe_allow_html=True,
                )

                # عرض النتيجة في 4 كروت رئيسية متناسقة
                c1, c2, c3, c4 = st.columns(4)

                with c1:
                    st.markdown(
                        f"""
                        <div class="result-card">
                            <div class="result-title">المجموع الكلي</div>
                            <div class="result-val">{total_score} / {MAX_SCORE}</div>
                        </div>
                    """,
                        unsafe_allow_html=True,
                    )
                with c2:
                    st.markdown(
                        f"""
                        <div class="result-card">
                            <div class="result-title">النسبة المئوية</div>
                            <div class="result-val" style="color: #800f13;">{percentage_str}</div>
                        </div>
                    """,
                        unsafe_allow_html=True,
                    )
                with c3:
                    st.markdown(
                        f"""
                        <div class="result-card">
                            <div class="result-title">الترتيب جمهورية</div>
                            <div class="result-val" style="color: #1d2b3a;">{rank_str}</div>
                        </div>
                    """,
                        unsafe_allow_html=True,
                    )
                with c4:
                    st.markdown(
                        f"""
                        <div class="result-card">
                            <div class="result-title">حالة الطالب</div>
                            <div class="result-val">{row.get("student_case_desc", "-")}</div>
                        </div>
                    """,
                        unsafe_allow_html=True,
                    )

                # 📊 شريط التقدم البصري لمجموع الطالب
                st.write("**نسبة التحصيل من المجموع النهائي:**")
                progress_ratio = min(max(score_num / MAX_SCORE, 0.0), 1.0)
                st.progress(progress_ratio)

                # 📲 زر مشاركة النتيجة عبر WhatsApp
                share_text = (
                    f"🎓 نتيجة الثانوية العامة 2026:\n"
                    f"👤 الطالب/ة: {row.get('arabic_name', '')}\n"
                    f"📊 المجموع: {total_score} من {MAX_SCORE} ({percentage_str})\n"
                    f"🏆 الترتيب على الجمهورية: {rank_str}\n\n"
                    f"📲 تابع النتائج والتحديثات عبر التليجرام: https://t.me/Highschool0000"
                )
                whatsapp_url = f"https://api.whatsapp.com/send?text={quote(share_text)}"

                st.markdown(
                    f"""
                    <div style="text-align: center; margin-top: 15px; margin-bottom: 25px;">
                        <a href="{whatsapp_url}" target="_blank" style="
                            background-color: #25D366;
                            color: white;
                            padding: 12px 24px;
                            text-decoration: none;
                            border-radius: 10px;
                            font-weight: 700;
                            font-size: 15px;
                            display: inline-block;
                            box-shadow: 0 4px 10px rgba(37, 211, 102, 0.3);
                        ">
                            📲 مشاركة النتيجة عبر WhatsApp
                        </a>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("<hr style='border-top: 1px dashed #cbd5e1;'>", unsafe_allow_html=True)
        else:
            st.error("❌ لم يتم العثور على أي نتائج طابقت البيانات المكتوبة.")

except Exception as e:
    st.error(f"حدث خطأ أثناء البحث: {e}")