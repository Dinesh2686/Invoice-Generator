import bcrypt
from config.db_config import DatabaseConnection

class AuthModel:
    @staticmethod
    def hash_password(password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    @staticmethod
    def verify_password(password: str, hashed_password: str) -> bool:
        try:
            # FORCE both inputs into clean byte formats for absolute compatibility
            return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception:
            return False

    @classmethod
    def authenticate_user(cls, username, password):
        query = "SELECT id, username, password_hash, role, full_name FROM users WHERE username = %s AND status = 'Active'"
        result = DatabaseConnection.execute_query(query, (username,))
        
        if result:
            user = result[0]
            # Convert the raw database value explicitly to string before processing
            db_hash = str(user['password_hash']) 
            
            if cls.verify_password(password, db_hash):
                return {"id": user['id'], "role": user['role'], "name": user['full_name']}
        
        return None