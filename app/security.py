from datetime import datetime, timedelta, timezone
import bcrypt
import jwt

SECRET_KEY = "secret_key123123123asd23eawda23edwdsq34a5%#$#5$Rsefdssa"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE = 60 * 720 # 1 week

def hash_password(raw_password: str):
    hashed_bytes = bcrypt.hashpw(raw_password.encode('utf-8'), bcrypt.gensalt())
    return hashed_bytes.decode() 

def check_password(raw_password, hashed_password):
    return bcrypt.checkpw(raw_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_token(user_id: int):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_EXPIRE),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub", None)
        return int(user_id)
    except jwt.PyJWTError:
        return
