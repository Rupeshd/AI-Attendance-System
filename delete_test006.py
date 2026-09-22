import sqlite3

connection = sqlite3.connect("database/attendance.db")

cursor = connection.cursor()

cursor.execute(
    "DELETE FROM students WHERE student_id = ?",
    ("TEST006",)
)

connection.commit()

print("deleted:", cursor.rowcount)

connection.close()