# 🛡️ AEGIS COMMAND
### Agent Management & Mission Control System

AEGIS COMMAND is a Python Flask-based web application designed to manage agents, teams, missions, equipment, and operational reports through a centralized dashboard.

## 🚀 Features

- 🔐 **Authentication:** Secure login interface.
- 👤 **Agent Management:** Manage agent information.
- 🎯 **Mission Management:** Organize and track missions.
- 👥 **Team Management:** Manage teams and members.
- 🧰 **Equipment Management:** Maintain equipment records.
- 📊 **Dashboard:** View important operational information.
- 📄 **Reports:** Access and manage reports.
- 🗂️ **History:** View previous activities.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming |
| Flask | Backend framework |
| MySQL | Database |
| PyMySQL | Database connectivity |
| HTML | Webpage structure |
| CSS | Styling |
| JavaScript | Interactive functionality |

## 📁 Project Structure

```text
AEGIS-COMMAND/
│
├── app.py
├── config.py
├── database.py
├── init_db.py
├── requirements.txt
├── README.md
│
├── database/
│   └── schema.sql
│
├── models/
├── routes/
├── static/
│   ├── css/
│   ├── images/
│   └── js/
│
├── templates/
└── tests/
```

## ⚙️ Installation & Setup

### 1. Clone the repository

```bash
git clone https://github.com/rakshitpatial38352-ui/AEGIS-COMMAND.git
```

### 2. Open the project folder

```bash
cd AEGIS-COMMAND
```

### 3. Create a virtual environment

```bash
python -m venv venv
```

### 4. Activate the environment

Windows:

```bash
venv\Scripts\activate
```

### 5. Install dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure MySQL

Create a `.env` file in the project directory with your database credentials:

```env
MYSQL_HOST=127.0.0.1
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=secret_agent_db
```

Do not upload your `.env` file to GitHub.

### 7. Initialize the database

Follow the database setup instructions in `init_db.py` and `database/schema.sql`.

### 8. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 🎯 Project Objective

The main objective of AEGIS COMMAND is to demonstrate how Python, Flask, and MySQL can work together to create a centralized management application with an interactive web interface.

## 👨‍💻 Developer

**Rakshit Patial**

B.Tech – Computer Science & Engineering  
Shoolini University

## ⭐ Support

If you find this project interesting, consider giving the repository a star!

---

**Built with Python, Flask & MySQL.**
