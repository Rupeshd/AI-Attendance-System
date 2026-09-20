from database.database import get_user_by_username
from auth.password import verify_password

def authenticate_user(username, password):
    user = get_user_by_username(username)

    if user is None:
        return None 

    if not verify_password(password, user["password_hash"]):
        return None
    
    return user