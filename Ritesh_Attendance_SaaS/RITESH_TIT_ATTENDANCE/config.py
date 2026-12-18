from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = Path(os.getenv("ATTENDANCE_DB_PATH", str(DATA_DIR / "attendance.db")))
COLLEGE_NAME = os.getenv("COLLEGE_NAME", "Technocrats Institute of Technology, Bhopal")
COLLEGE_CODE = os.getenv("COLLEGE_CODE", "TIT-BPL")
APP_TITLE = "TIT Attendance Portal"
ATTENDANCE_THRESHOLD = 75.0
