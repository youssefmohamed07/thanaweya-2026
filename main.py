import os
import sqlite3
import zipfile
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# --- فك ضغط قاعدة البيانات تلقائياً إذا لم تكن موجودة ---
if not os.path.exists("database.db") and os.path.exists("database.zip"):
    print("⏳ جاري فك ضغط قاعدة البيانات...")
    with zipfile.ZipFile("database.zip", "r") as zip_ref:
        zip_ref.extractall(".")
    print("✅ تم فك ضغط قاعدة البيانات بنجاح!")

app = FastAPI(title="Thanaweya Amma 2026 API")

# السماح للفرونت إند يتصل بالـ API بدون مشاكل (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = "database.db"
MAX_DEGREE = 320  # المجموع الكلي للدفعة
TOTAL_STUDENTS = 919396  # الإجمالي التقريبي لطلاب الجمهورية


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_table_name(cursor):
    """التعرف التلقائي على اسم الجدول لضمان عدم حدوث أي خطأ"""
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    if not tables:
        raise Exception("لم يتم العثور على أي جدول داخل قاعدة البيانات.")
    return tables[0][0]


def estimate_college(percentage: float) -> str:
    if percentage >= 90.0:
        return (
            "مؤهل لمنافسة القمة: القطاع الطبي والشارع الهندسي الممتاز (طب،"
            " أسنان، علاج طبيعي، حاسبات)."
        )
    elif percentage >= 80.0:
        return (
            "مؤهل لمنافسة ممتازة: كليات الهندسة، الحاسبات والمعلومات، الفنون"
            " التطبيقية، والتجارة باللغة الإنجليزية."
        )
    elif percentage >= 70.0:
        return (
            "مؤهل للقطاع الأوسط: كليات العلوم، العلوم الصحّة، التجارة،"
            " الآداب، الحقوق، والتربية."
        )
    elif percentage >= 60.0:
        return (
            "مؤهل للقطاع الإنساني: كليات الحقوق، الآداب، الخدمة الاجتماعية،"
            " والمعاهد العليا المتخصصة."
        )
    else:
        return (
            "المنافسة متاحة في كليات الحقوق والخدمة الاجتماعية والمعاهد الفنية"
            " والصناعية/التجارية."
        )


def calculate_rank(cursor, table_name: str, total_degree: float) -> int:
    cursor.execute(
        f"SELECT COUNT(*) + 1 FROM [{table_name}] WHERE total_degree > ?",
        (total_degree,),
    )
    return cursor.fetchone()[0]


@app.get("/")
def home():
    return {"status": "Online", "message": "Thanaweya 2026 API Engine Running"}


# Endpoint البحث برقم الجلوس
@app.get("/api/search/seat")
def search_by_seat(seat: str = Query(..., description="رقم الجلوس")):
    conn = get_db_connection()
    cursor = conn.cursor()

    table_name = get_table_name(cursor)

    cursor.execute(
        f"SELECT * FROM [{table_name}] WHERE seating_no = ?", (seat.strip(),)
    )
    student = cursor.fetchone()

    if not student:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="رقم الجلوس غير موجود، تأكد من الرقم وأعد المحاولة.",
        )

    score = float(student["total_degree"])
    rank = calculate_rank(cursor, table_name, score)
    conn.close()

    percentage = round((score / MAX_DEGREE) * 100, 2)
    percentile = round(((TOTAL_STUDENTS - rank) / TOTAL_STUDENTS) * 100, 1)

    return {
        "success": True,
        "data": {
            "name": student["arabic_name"],
            "seat_number": student["seating_no"],
            "total_score": score,
            "max_score": MAX_DEGREE,
            "percentage": percentage,
            "rank": rank,
            "status": student["student_case_desc"],
            "percentile_text": f"أعلى من {percentile}% من طلاب الجمهورية",
            "percentile_val": percentile,
            "expected_college": estimate_college(percentage),
        },
    }


# Endpoint البحث بالاسم
@app.get("/api/search/name")
def search_by_name(
    name: str = Query(..., description="اسم الطالب"), limit: int = 10
):
    conn = get_db_connection()
    cursor = conn.cursor()

    table_name = get_table_name(cursor)

    query = f"SELECT * FROM [{table_name}] WHERE arabic_name LIKE ? LIMIT ?"
    cursor.execute(query, (f"%{name.strip()}%", limit))
    students = cursor.fetchall()

    if not students:
        conn.close()
        raise HTTPException(
            status_code=404,
            detail="لم نجد أي طالب بهذا الاسم، جرب البحث برقم الجلوس.",
        )

    results = []
    for s in students:
        score = float(s["total_degree"])
        rank = calculate_rank(cursor, table_name, score)
        percentage = round((score / MAX_DEGREE) * 100, 2)
        percentile = round(((TOTAL_STUDENTS - rank) / TOTAL_STUDENTS) * 100, 1)

        results.append({
            "name": s["arabic_name"],
            "seat_number": s["seating_no"],
            "total_score": score,
            "max_score": MAX_DEGREE,
            "percentage": percentage,
            "rank": rank,
            "status": s["student_case_desc"],
            "percentile_text": f"أعلى من {percentile}% من الطلاب",
            "percentile_val": percentile,
            "expected_college": estimate_college(percentage),
        })

    conn.close()
    return {"success": True, "count": len(results), "data": results}