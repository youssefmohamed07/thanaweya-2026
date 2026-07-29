import sqlite3
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import BarChart, PieChart, Reference
from openpyxl.utils import get_column_letter

print("⏳ جاري قراءة البيانات وتجهيز التقرير الشامل...")

# 1. الاتصال بقاعدة البيانات وقراءة البيانات
conn = sqlite3.connect("database.db")
df_raw = pd.read_sql_query("SELECT total_degree, student_case_desc FROM students", conn)
conn.close()

# تحويل عمود الدرجات إلى أرقام لتفادي الأخطاء
df_raw['total_degree'] = pd.to_numeric(df_raw['total_degree'], errors='coerce').fillna(0)
df_raw['student_case_desc'] = df_raw['student_case_desc'].astype(str)

total_students = len(df_raw)
passed_students = len(df_raw[df_raw['student_case_desc'].str.contains('ناجح', na=False)])
pass_rate = (passed_students / total_students * 100) if total_students > 0 else 0

top_students = len(df_raw[df_raw['total_degree'] >= 288]) # >= 90%
avg_degree = df_raw['total_degree'].mean()
avg_percentage = (avg_degree / 320 * 100) if total_students > 0 else 0

# 2. تقسيم الشرائح المحددة من 320
def get_tier(deg):
    if deg >= 304:
        return 'من 95% إلى 100%'
    elif deg >= 288:
        return 'من 90% إلى أقل من 95%'
    elif deg >= 272:
        return 'من 85% إلى أقل من 90%'
    elif deg >= 240:
        return 'من 75% إلى أقل من 85%'
    elif deg >= 208:
        return 'من 65% إلى أقل من 75%'
    elif deg >= 160:
        return 'من 50% إلى أقل من 65%'
    else:
        return 'أقل من 50%'

df_raw['tier'] = df_raw['total_degree'].apply(get_tier)

tier_order = [
    'من 95% إلى 100%',
    'من 90% إلى أقل من 95%',
    'من 85% إلى أقل من 90%',
    'من 75% إلى أقل من 85%',
    'من 65% إلى أقل من 75%',
    'من 50% إلى أقل من 65%',
    'أقل من 50%'
]

tier_counts = df_raw['tier'].value_counts().reindex(tier_order, fill_value=0).reset_index()
tier_counts.columns = ['الشريحة', 'العدد']
tier_counts['النسبة'] = (tier_counts['العدد'] / total_students * 100).round(2)

# الشريحة الأكثر سيطرة
dominant_row = tier_counts.loc[tier_counts['العدد'].idxmax()]
dominant_tier = dominant_row['الشريحة']
dominant_count = dominant_row['العدد']
dominant_pct = dominant_row['النسبة']

# توزيع حالات الطلاب
status_counts = df_raw['student_case_desc'].value_counts().head(4).reset_index()
status_counts.columns = ['الحالة', 'العدد']
status_counts['النسبة'] = (status_counts['العدد'] / total_students * 100).round(2)

# -------------------------------------------------------------
# أ) إنشاء ملف الإكسيل الاحترافي (إحصائيات_النتيجة.xlsx)
# -------------------------------------------------------------
wb = openpyxl.Workbook()

# التبويب الأول: لوحة التحليلات
ws_dash = wb.active
ws_dash.title = "لوحة التحليلات"
ws_dash.views.sheetView[0].rightToLeft = True

# التبويب الثاني: البيانات التفصيلية
ws_data = wb.create_sheet(title="البيانات التفصيلية")
ws_data.views.sheetView[0].rightToLeft = True

# أنماط التنسيق
font_header = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
fill_header = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")

# كتابة بيانات الشرائح في التبويب الثاني
ws_data.append(["الشريحة", "عدد الطلاب", "النسبة المئوية"])
for cell in ws_data[1]:
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = Alignment(horizontal="center")

for _, row in tier_counts.iterrows():
    ws_data.append([row['الشريحة'], row['العدد'], row['النسبة'] / 100])

for r in range(2, 9):
    ws_data.cell(row=r, column=2).number_format = '#,##0'
    ws_data.cell(row=r, column=3).number_format = '0.0%'

# كتابة الحالات
ws_data.append([])
ws_data.append(["الحالة", "عدد الطلاب", "النسبة المئوية"])
for cell in ws_data[10]:
    cell.font = font_header
    cell.fill = fill_header
    cell.alignment = Alignment(horizontal="center")

for _, row in status_counts.iterrows():
    ws_data.append([row['الحالة'], row['العدد'], row['النسبة'] / 100])

for r in range(11, 15):
    ws_data.cell(row=r, column=2).number_format = '#,##0'
    ws_data.cell(row=r, column=3).number_format = '0.0%'

# إضافة الرسومات البيانية لتبويب اللوحة (Dashboard)
chart_bar = BarChart()
chart_bar.type = "bar" # رسم أفقي
chart_bar.style = 10
chart_bar.title = "توزيع الطلاب حسب شرائح المجاميع"
chart_bar.y_axis.title = "الشريحة"
chart_bar.x_axis.title = "عدد الطلاب"
chart_bar.legend = None
chart_bar.width = 16
chart_bar.height = 11

data_ref_tiers = Reference(ws_data, min_col=2, min_row=1, max_row=8)
cats_ref_tiers = Reference(ws_data, min_col=1, min_row=2, max_row=8)
chart_bar.add_data(data_ref_tiers, titles_from_data=True)
chart_bar.set_categories(cats_ref_tiers)
ws_dash.add_chart(chart_bar, "B2")

chart_pie = PieChart()
chart_pie.title = "توزيع حالات الطلاب (نجاح / دور ثان)"
chart_pie.style = 10
chart_pie.width = 13
chart_pie.height = 11

data_ref_status = Reference(ws_data, min_col=2, min_row=10, max_row=14)
cats_ref_status = Reference(ws_data, min_col=1, min_row=11, max_row=14)
chart_pie.add_data(data_ref_status, titles_from_data=True)
chart_pie.set_categories(cats_ref_status)
ws_dash.add_chart(chart_pie, "L2")

# ضبط عروض الأعمدة
for ws in [ws_dash, ws_data]:
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

wb.save("إحصائيات_النتيجة.xlsx")
print("✅ 1. تم إنشاء ملف الإكسيل التفاعلي: إحصائيات_النتيجة.xlsx")

# -------------------------------------------------------------
# ب) إنشاء صفحة الداشبورد المودرن (dashboard.html)
# -------------------------------------------------------------
max_count = tier_counts['العدد'].max() if tier_counts['العدد'].max() > 0 else 1

bar_rows_html = ""
for _, row in tier_counts.iterrows():
    pct_bar = (row['العدد'] / max_count * 100)
    bar_rows_html += f"""
    <div class="bar-row">
        <div class="bar-label">{row['الشريحة']}</div>
        <div class="bar-track"><div class="bar-fill" style="width: {pct_bar:.1f}%;"></div></div>
        <div class="bar-val">{row['العدد']:,} ({row['النسبة']}%)</div>
    </div>
    """

status_rows_html = ""
colors = ['#00e676', '#29b6f6', '#ffb74d', '#ff1744']
for i, (_, row) in enumerate(status_counts.iterrows()):
    color = colors[i % len(colors)]
    status_rows_html += f"""
    <tr>
        <td style="color:{color}; font-weight:bold;">{row['الحالة']}</td>
        <td>{row['العدد']:,}</td>
        <td>{row['النسبة']}%</td>
    </tr>
    """

html_content = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>داشبورد نتيجة الثانوية العامة 2026</title>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
            background-color: #0e1117;
            color: #ffffff;
            margin: 0;
            padding: 30px;
            direction: rtl;
        }}
        .header {{ text-align: center; margin-bottom: 30px; }}
        .header h1 {{ color: #00e676; margin: 0 0 8px 0; font-size: 26px; font-weight: bold; }}
        .header p {{ color: #888888; margin: 0; font-size: 14px; }}
        .kpi-container {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 16px;
            margin-bottom: 30px;
        }}
        .kpi-card {{
            background-color: #1e222d;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            border: 1px solid #333333;
        }}
        .kpi-title {{ color: #aaaaaa; font-size: 13px; margin-bottom: 8px; font-weight: bold; }}
        .kpi-value {{ font-size: 24px; font-weight: bold; }}
        .charts-container {{
            display: grid;
            grid-template-columns: 3fr 2fr;
            gap: 24px;
        }}
        .chart-card {{
            background-color: #14171f;
            border-radius: 12px;
            padding: 24px;
            border: 1px solid #22252e;
        }}
        .chart-title {{ color: #00e676; font-size: 16px; font-weight: bold; margin-bottom: 24px; text-align: center; }}
        .bar-row {{ display: flex; align-items: center; margin-bottom: 14px; }}
        .bar-label {{ width: 180px; font-size: 13px; text-align: right; padding-left: 10px; color: #dddddd; }}
        .bar-track {{ flex-grow: 1; background-color: #22252e; height: 26px; border-radius: 6px; overflow: hidden; }}
        .bar-fill {{ background-color: #00e676; height: 100%; border-radius: 6px; }}
        .bar-val {{ min-width: 120px; font-size: 12px; font-weight: bold; text-align: left; padding-right: 12px; color: #ffffff; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
        th, td {{ padding: 12px; text-align: center; border-bottom: 1px solid #22252e; font-size: 14px; }}
        th {{ background-color: #1e222d; color: #00e676; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>THANAWYA AMMA 2026 ANALYTICS DASHBOARD</h1>
        <p>التقرير التحليلي الشامل لنتائج الثانوية العامة 2026</p>
    </div>

    <div class="kpi-container">
        <div class="kpi-card" style="border-top: 4px solid #29b6f6;">
            <div class="kpi-title">إجمالي الطلاب</div>
            <div class="kpi-value" style="color: #29b6f6;">{total_students:,}</div>
        </div>
        <div class="kpi-card" style="border-top: 4px solid #00e676;">
            <div class="kpi-title">نسبة النجاح العامة</div>
            <div class="kpi-value" style="color: #00e676;">{pass_rate:.1f}%</div>
        </div>
        <div class="kpi-card" style="border-top: 4px solid #ab47bc;">
            <div class="kpi-title">المتفوقون (+90%)</div>
            <div class="kpi-value" style="color: #ab47bc;">{top_students:,}</div>
        </div>
        <div class="kpi-card" style="border-top: 4px solid #ffb74d;">
            <div class="kpi-title">متوسط الجمهورية</div>
            <div class="kpi-value" style="color: #ffb74d;">{avg_percentage:.1f}%</div>
        </div>
    </div>

    <div class="charts-container">
        <div class="chart-card">
            <div class="chart-title">📊 توزيع الطلاب حسب شرائح المجاميع</div>
            {bar_rows_html}
        </div>

        <div class="chart-card">
            <div class="chart-title">🍩 توزيع حالات الطلاب</div>
            <table>
                <thead>
                    <tr>
                        <th>الحالة</th>
                        <th>عدد الطلاب</th>
                        <th>النسبة</th>
                    </tr>
                </thead>
                <tbody>
                    {status_rows_html}
                </tbody>
            </table>
        </div>
    </div>
</body>
</html>
"""

with open("dashboard.html", "w", encoding="utf-8") as f:
    f.write(html_content)
print("✅ 2. تم توليد صفحة الداشبورد المودرن: dashboard.html")

# -------------------------------------------------------------
# ج) كتابة نص البوست بالعامية المصرية (facebook_post.txt)
# -------------------------------------------------------------
caption = f"""🔥 **الزتونة والأرقام الحقيقية لنتيجة الثانوية العامة 2026** 📊

عايز تعرف النتيجة رايحة فين والمجاميع عاملة إزاي السنة دي؟ دي الخلاصة الرسمية بالأرقام والنسب على مستوى الجمهورية:

🌟 **المؤشرات السريعة:**
• إجمالي عدد الطلاب: {total_students:,} طالب وطالبة 🎓
• نسبة النجاح العامة: {pass_rate:.1f}%
• المتفوقين (جايبين +90%): {top_students:,} طالب 👑
• متوسط مجموع الجمهورية: {avg_percentage:.1f}%

---

📈 **توزيع المجاميع على شرائح الجمهورية:**
"""

for _, row in tier_counts.iterrows():
    caption += f"🔹 {row['الشريحة']}: {row['العدد']:,} طالب ({row['النسبة']}%\n"

caption += f"""
---
🏆 **الشريحة الأكثر سيطرة السنة دي:**
أكبر تجمع للطلاب كان في شريحة **({dominant_tier})** بـ **{dominant_count:,} طالب** (يعني حوالي **{dominant_pct}%** من إجمالي طلاب الثانوية!).

---
🚀 **عايز تعرف ترتيبك الدقيق على مستوى الجمهورية ومستواك بين زمايلك؟**
ادخل حط رقم جلوسك على موقعنا فوراً وشوف ترتيبك:
[ضع رابط موقعك هنا]

#الثانوية_العامة_2026 #نتيجة_الثانوية_العامة #امتحانات_الثانوية #ترتيب_الجمهورية
"""

with open("facebook_post.txt", "w", encoding="utf-8") as f:
    f.write(caption)
print("✅ 3. تم إنشاء نص البوست بالعامية: facebook_post.txt")
print("\n🎉 تم تجهيز كافة المخرجات بنجاح وبأعلى جودة!")