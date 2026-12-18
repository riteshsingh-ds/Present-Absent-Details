# Ritesh TIT Attendance Portal

A modular Streamlit + SQLite attendance management MVP designed around the supplied TIT student-app screenshots.

## UI direction
- TIT-inspired white / very light grey background.
- Deep red gradient header and red primary buttons.
- Visible dark labels and white input fields.
- Student portal navigation inspired by the supplied screenshots: Dashboard, Attendance, Notices, ID/Admit Card and Timetable.
- Admin, Teacher and HOD have role-specific dashboards.

## File structure
See the project tree in the project handoff. Each page, service, database layer, reusable component and utility is separated into its own module.

## Database location
By default, the database is created automatically at:

`data/attendance.db`

The database is stored on the machine/server running Streamlit, not in the browser. To choose another location, set `ATTENDANCE_DB_PATH` before starting the app. Back up the database file regularly. Do not commit it to GitHub.

## Windows installation

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

The first launch displays the initial administrator setup. Use a strong password of at least 10 characters.

## Initial workflow
1. Admin creates department HODs, teachers and students.
2. For each student, enter the exact enrollment number encoded in the existing ID-card barcode.
3. Teacher selects branch, academic year, semester, section, subject, lecture label, date and start time.
4. Teacher starts the session and scans each physical ID card using a USB barcode scanner in keyboard-wedge mode. The scanner should type the enrollment number into the scan field; submit/press Enter to record it.
5. Duplicate scans are rejected. Cards outside the selected class roster are rejected.
6. Teacher closes the session. Unscanned students in the selected roster are marked absent.
7. HOD sees only the assigned department and can correct records in closed sessions with a mandatory reason. Every correction is recorded in `attendance_history`.
8. Admin can inspect all branches, accounts, sessions, attendance records and audit logs.

## Attendance calculation
Attendance percentage is calculated from completed (closed) lecture sessions:

`present lectures / all recorded lectures * 100`

The below-75% warning is an indicator only. Confirm TIT's official policy, practical/lab weighting, condonation, approved leave and exam eligibility rules before using it for official decisions.

## Security and operational limitations
- This is a local pilot MVP, not an official TIT ERP integration.
- SQLite is suitable for local testing and a limited pilot. For simultaneous college-wide use, migrate to managed PostgreSQL and enforce authorization at the database/API layer.
- HOD restrictions are checked in service functions and HOD pages; test role boundaries before deployment.
- The barcode proves that an ID-card barcode was presented, not that the card owner personally attended. Establish a college-approved anti-proxy process and manual exception procedure.
- No actual TIT student records are included. Admin must import/create authorized records.
- No fees, exam eligibility, library, bus or health-card integration is represented as live because no official data source/API was supplied.
- Back up `data/attendance.db` and restrict access to the host computer. Do not publish the database or secrets in a public repository.

## Added
- App-style student screens, camera barcode scan, bunk detection, admin/HOD search, CSV import.
- Put the college logo at `assets/logo.png` to show it on login.
- Camera scanning needs localhost or HTTPS.

Developed by Ritesh Kumar. Student project, not an official TIT system.
