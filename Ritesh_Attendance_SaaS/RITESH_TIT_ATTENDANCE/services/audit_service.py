from datetime import datetime
from database.connection import get_connection

def log_action(college_id, actor_id, action, details):
    with get_connection() as con:
        con.execute(
            "INSERT INTO audit_logs(college_id,actor_id,action,details,created_at) VALUES(?,?,?,?,?)",
            (college_id, actor_id, action, details, datetime.now().isoformat(timespec="seconds"))
        )
