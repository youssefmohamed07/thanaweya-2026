import sqlite3
import pandas as pd

# 1. الاتصال بقاعدة البيانات
conn = sqlite3.connect("database.db")

total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
passed_students = conn.execute("SELECT COUNT(*) FROM students WHERE student_case_desc LIKE '%ناجح%'").fetchone()[0]
top_students = conn.execute("SELECT COUNT(*) FROM students WHERE total_degree >= 288").fetchone()[0] # >= 90%

pass_rate = (passed_students / total_students * 100) if total_students > 0 else 0

# 2. استعلام الشرائح
query = """
SELECT 
    CASE 
        WHEN total_degree >= 304 THEN 'من 95% إلى 100%'
        WHEN total_degree >= 288 AND total_degree < 304 THEN 'من 90% إلى أقل من 95%'
        WHEN total_degree >= 272 AND total_degree < 288 THEN 'من 85% إلى أقل من 90%'
        WHEN total_degree >= 240 AND total_degree < 272 THEN 'من 75% إلى أقل من 85%'
        WHEN total_degree >= 208 AND total_degree < 240 THEN 'من 65% إلى أقل من 75%'
        WHEN total_degree >= 160 AND total_degree < 208 THEN 'من 50% إلى أقل من 65%'
        ELSE 'أقل من 50%'
    END AS 'tier',
    COUNT(*) AS 'count'
FROM students
GROUP BY 'tier'
ORDER BY MIN(total_degree) DESC;
"""

df = pd.read_sql_query(query, conn)
conn.close()

# 3. صياغة النص بأسلوب احترافي للفيسبوك
caption = f"""📊 **التقرير التحليلي الشامل لنتائج الثانوية العامة 2026** 🎓

إليكم الإحصائيات الرسمية وتوزيع شرائح الدرجات على مستوى الجمهورية وفقاً لقاعدة البيانات:

📌 **المؤشرات العامة:**
• إجمالي عدد الطلاب: {total_students:,} طالب وطالبة
• نسبة النجاح العامة: {pass_rate:.1f}%
• عدد الطلاب الحاصلين على 90% فأكثر: {top_students:,} طالب

---

📈 **توزيع الطلاب حسب شرائح المجاميع:**
"""

for _, row in df.iterrows():
    count = row['count']
    pct = (count / total_students * 100) if total_students > 0 else 0
    caption += f"🔹 **{row['tier']}:** {count:,} طالب ({pct:.2f}%)\n"

caption += """
---
🔗 **ابحث عن نتيجتك ورتبك على الجمهورية الآن من خلال موقعنا:**
[ضع رابط موقعك هنا]

#الثانوية_العامة #نتيجة_الثانوية_العامة #تطبيقات #احصائيات
"""

# طباعة النص في الشاشة لنسخه مباشرة
print("="*50)
print(caption)
print("="*50)

# حفظ النص في ملف نصي لتسهيل الفتح والنسخ
with open("facebook_post.txt", "w", encoding="utf-8") as f:
    f.write(caption)

print("\n✅ تم طباعة النص أعلاه، وتم حفظه أيضاً في ملف: facebook_post.txt")