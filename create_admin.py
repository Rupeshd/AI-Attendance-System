from auth.password import hash_password
from database.database import create_user

username = "admin"
password = "admin123"

password_hash = hash_password(password)

user_id = create_user(
    username,
    password_hash,
    "admin"
)

print("Admin user created!")
print("User ID:", user_id)
print("Username:", username)
print("Password:", password)
