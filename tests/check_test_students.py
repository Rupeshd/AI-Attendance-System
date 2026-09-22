from database.database import get_connection

connection = get_connection()

rows = connection.execute(
    "SELECT id, student_id, name, active "
    "FROM students "
    "WHERE student_id LIKE 'TEST%'"
).fetchall()

for row in rows:
    print(dict(row))

connection.close()