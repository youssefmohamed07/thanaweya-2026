import sqlite3

DB_NAME = "database.db"

conn = sqlite3.connect(DB_NAME)
cursor = conn.cursor()

# 1. البحث التلقائي عن اسم الجدول الحقيقي داخل ملف قاعدة البيانات
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

if not tables:
    print("❌ خطأ: لم يتم العثور على أي جدول داخل قاعدة البيانات database.db")
else:
    # أخذ أول جدول موجود في الملف تلقائياً
    TABLE_NAME = tables[0][0]
    print(f"🔍 تم اكتشاف اسم الجدول الحقيقي: '{TABLE_NAME}'")

    print("⚡ جاري تسريع قاعدة البيانات وإنشاء الـ Indexes...")

    # 2. إنشاء الفهارس للأعمدة
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_seat ON [{TABLE_NAME}] (seating_no);"
    )
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_name ON [{TABLE_NAME}] (arabic_name);"
    )
    cursor.execute(
        f"CREATE INDEX IF NOT EXISTS idx_degree ON [{TABLE_NAME}]"
        " (total_degree);"
    )

    conn.commit()
    print("✅ تم تسريع قاعدة البيانات بنجاح!")

conn.close()