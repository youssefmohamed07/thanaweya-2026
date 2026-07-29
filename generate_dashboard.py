import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

# 1. جلب البيانات من قاعدة البيانات
conn = sqlite3.connect("database.db")

# الإحصائيات العامة (KPIs)
total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
passed_students = conn.execute("SELECT COUNT(*) FROM students WHERE student_case_desc LIKE '%ناجح%'").fetchone()[0]
top_students = conn.execute("SELECT COUNT(*) FROM students WHERE total_degree >= 288").fetchone()[0] # >= 90%
avg_degree = conn.execute("SELECT AVG(total_degree) FROM students").fetchone()[0] or 0

pass_rate = (passed_students / total_students * 100) if total_students > 0 else 0
avg_percentage = (avg_degree / 320 * 100) if avg_degree > 0 else 0

# توزيع الشرائح
tier_query = """
SELECT 
    CASE 
        WHEN total_degree >= 304 THEN '95% - 100%'
        WHEN total_degree >= 288 AND total_degree < 304 THEN '90% - 95%'
        WHEN total_degree >= 272 AND total_degree < 288 THEN '85% - 90%'
        WHEN total_degree >= 240 AND total_degree < 272 THEN '75% - 85%'
        WHEN total_degree >= 208 AND total_degree < 240 THEN '65% - 75%'
        WHEN total_degree >= 160 AND total_degree < 208 THEN '50% - 65%'
        ELSE '< 50%'
    END AS ' الشريحة',
    COUNT(*) AS 'العدد'
FROM students
GROUP BY ' الشريحة'
ORDER BY MIN(total_degree) DESC;
"""
df_tiers = pd.read_sql_query(tier_query, conn)

# توزيع حالات الطلاب (ناجح / دور ثان / إلخ)
status_query = """
SELECT student_case_desc AS 'الحالة', COUNT(*) AS 'العدد'
FROM students
GROUP BY student_case_desc
ORDER BY 'العدد' DESC
LIMIT 4;
"""
df_status = pd.read_sql_query(status_query, conn)
conn.close()

# 2. إعداد تصميم الداشبورد (Dark Mode Dashboard Theme)
plt.style.use('dark_background')
fig = plt.figure(figsize=(14, 9), facecolor='#0e1117', dpi=300)

# تقسيم الصفحة إلى شبكة (Grid Layout)
gs = gridspec.GridSpec(3, 2, height_ratios=[0.12, 0.28, 0.60], hspace=0.4, wspace=0.25)

# --- Header: العنوان الرئيسي ---
ax_title = fig.add_subplot(gs[0, :])
ax_title.axis('off')
ax_title.text(0.5, 0.6, 'THANAWYA AMMA 2026 ANALYTICS DASHBOARD', 
              fontsize=18, fontweight='bold', color='#00e676', ha='center')
ax_title.text(0.5, 0.1, 'التقرير التحليلي الشامل لنتائج الثانوية العامة', 
              fontsize=12, color='#888888', ha='center')

# --- Row 1: KPI Cards (كروت الأرقام الرئيسية) ---
kpis = [
    ("إجمالي الطلاب", f"{total_students:,}", "#29b6f6"),
    ("نسبة النجاح العامة", f"{pass_rate:.1f}%", "#00e676"),
    ("المتفوقون (+90%)", f"{top_students:,}", "#ab47bc"),
    ("متوسط مجموع الجمهورية", f"{avg_percentage:.1f}%", "#ffb74d")
]

for i, (title, val, color) in enumerate(kpis):
    # إنشاء كارت لكل رقم
    ax_kpi = fig.add_subplot(gs[1, 0 if i < 2 else 1]) if i in [0, 2] else None
    # ترتيب الأربع كروت بشكل متناسق
    x_pos = 0.05 + (i * 0.235)
    
    # خلفية الكارت
    rect = plt.Rectangle((x_pos, 0.62), 0.21, 0.22, transform=fig.transFigure,
                         facecolor='#1e222d', edgecolor=color, linewidth=1.5, boxstyle="round,pad=0.03")
    fig.patches.append(rect)
    
    # نصوص الكارت
    fig.text(x_pos + 0.105, 0.77, title, color='#aaaaaa', fontsize=10, ha='center', fontweight='bold')
    fig.text(x_pos + 0.105, 0.67, val, color=color, fontsize=16, ha='center', fontweight='bold')

# --- Body Left: Bar Chart (توزيع الشرائح) ---
ax_bar = fig.add_subplot(gs[2, 0])
ax_bar.set_facecolor('#14171f')
bars = ax_bar.barh(df_tiers[' الشريحة'], df_tiers['العدد'], color='#00e676', edgecolor='none', height=0.6)

# إضافة القيم فوق البارات
max_val = df_tiers['العدد'].max() if not df_tiers.empty else 1
for bar in bars:
    w = bar.get_width()
    pct = (w / total_students * 100) if total_students > 0 else 0
    ax_bar.text(w + (max_val * 0.02), bar.get_y() + bar.get_height()/2, 
                f'{w:,} ({pct:.1f}%)', va='center', ha='left', color='#ffffff', fontsize=8, fontweight='bold')

ax_bar.set_title('توزيع الطلاب حسب شرائح المجاميع', fontsize=12, pad=12, color='#00e676', fontweight='bold')
ax_bar.set_xlim(0, max_val * 1.25)
ax_bar.invert_yaxis()
ax_bar.grid(axis='x', linestyle='--', alpha=0.1)
ax_bar.spines['top'].set_visible(False)
ax_bar.spines['right'].set_visible(False)

# --- Body Right: Donut Chart (توزيع الحالات) ---
ax_pie = fig.add_subplot(gs[2, 1])
ax_pie.set_facecolor('#14171f')

colors = ['#00e676', '#ff1744', '#ffb74d', '#29b6f6']
wedges, texts, autotexts = ax_pie.pie(
    df_status['العدد'], 
    labels=df_status['الحالة'], 
    autopct='%1.1f%%',
    startangle=140,
    colors=colors[:len(df_status)],
    wedgeprops=dict(width=0.4, edgecolor='#0e1117', linewidth=2),
    textprops=dict(color='white', fontsize=9)
)

for autotext in autotexts:
    autotext.set_color('black')
    autotext.set_weight('bold')

ax_pie.set_title('توزيع حالات الطلاب (نجاح / دور ثان)', fontsize=12, pad=12, color='#00e676', fontweight='bold')

# 3. حفظ الداشبورد كصورة عالية الجودة
plt.savefig("dashboard_analytics_2026.png", facecolor=fig.get_facecolor(), bbox_inches='tight')
print("🚀 تم توليد صورة الداشبورد بنجاح باسم: dashboard_analytics_2026.png")