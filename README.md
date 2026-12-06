# AEGIS Command — Secret Agent & Spy Mission Management System

A full-stack confidential intelligence-agency management system built with **Python Flask**, **MySQL 8.0**, **Bootstrap 5**, **Chart.js**, **Font Awesome**, and a dark glassmorphism control-room UI.

## Architecture & Project Structure

```
secret-agent-management/
├── app.py                  # Flask application factory & security headers
├── config.py               # Environment-driven configuration
├── database.py             # PyMySQL connection & parameterized query helpers
├── init_db.py              # Automated schema creation & seed script
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── database/
│   └── schema.sql          # Normalized 10-table MySQL schema + sample data
├── models/                 # Parameterized SQL data models & input validators
├── routes/                 # Protected page & REST API blueprints + CSRF checks
├── templates/              # Jinja2 HTML5 control-room templates
├── static/                 # Custom dark-navy CSS, Chart.js & fetch JS modules
└── tests/
    └── test_app.py         # Automated verification test suite
```

## Database Tables (MySQL)

1. `admin_users` — Authenticated control-room administrators (PBKDF2-SHA256 password hashes)
2. `agents` — Secret agent codenames, real identities, contact details, clearances, statuses
3. `skills` — Master catalog of operational & technical skills
4. `agent_skills` — Many-to-many specialization mapping with proficiency & notes
5. `missions` — Covert operations, objectives, locations, schedules, priorities & statuses
6. `mission_assignments` — Multi-agent mission assignments, roles, completion dates, outcomes & ratings
7. `equipment` — Tactical gadgets, serial numbers, condition, availability & assigned agent
8. `teams` — Strike teams, designated team leaders & operational status
9. `team_members` — Many-to-many agent-to-team roster with roles
10. `intelligence_reports` — Mission-linked intelligence reports, informant details & confidentiality levels

## Quick Start

1. **Configure Environment**
   Copy `.env.example` to `.env` and set your MySQL password:
   ```bash
   copy .env.example .env
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Initialize MySQL Database & Sample Data**
   ```bash
   python init_db.py
   ```

4. **Run the Application**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

   **Default Evaluation Credentials:**
   - **Username:** `director`
   - **Password:** `AegisCommand@2026`
