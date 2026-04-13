import sys
sys.path.insert(0, '.')
import bcrypt
import os
from sqlalchemy import create_engine, text
import uuid
from dotenv import load_dotenv

load_dotenv(override=False)

ADMIN_EMAIL    = 'admin@admin.com'   # <-- change email here
ADMIN_PASSWORD = 'admin123'          # <-- change password here
ADMIN_NAME     = 'Admin'             # <-- change name here

h = bcrypt.hashpw(ADMIN_PASSWORD[:72].encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
uid = str(uuid.uuid4())
engine = create_engine(os.getenv("DATABASE_URL", "postgresql://postgres:krisha01@localhost:5433/Ecommerce"))

try:
    with engine.connect() as conn:
        existing = conn.execute(text(f"SELECT email FROM \"user\" WHERE email='{ADMIN_EMAIL}'")).fetchone()
        if existing:
            conn.execute(text("UPDATE \"user\" SET is_admin=true, is_deleted=false, password_hash=:h WHERE email=:e"), {'h': h, 'e': ADMIN_EMAIL})
            conn.commit()
            open('admin_result.txt','w').write('Updated existing admin user')
        else:
            conn.execute(text('INSERT INTO "user" (user_id, full_name, email, password_hash, mobile_no, is_admin, is_deleted) VALUES (:a,:b,:c,:d,:e,:f,:g)'),
                {'a': uid, 'b': ADMIN_NAME, 'c': ADMIN_EMAIL, 'd': h, 'e': '0000000000', 'f': True, 'g': False})
            conn.commit()
            open('admin_result.txt','w').write('Created new admin user: ' + uid)
except Exception as ex:
    open('admin_result.txt','w').write('ERROR: ' + str(ex))
