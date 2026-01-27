# Expense Tracker - Python Flask Application

A full-stack personal finance management system built entirely with Python technologies.

## Features
<img width="1365" height="599" alt="image" src="https://github.com/user-attachments/assets/f8c1073d-4c43-4262-978e-f25491be6a7c" />
<img width="1365" height="599" alt="image" src="https://github.com/user-attachments/assets/5aef16b8-bb34-422d-ab03-68abf31abbb6" />

- **User Authentication**: Secure registration, login, and logout with password hashing
- **Transaction Management**: Add, edit, delete, and filter income/expense transactions
- **Category Management**: Default and custom categories
- **Dashboard & Analytics**: Visual charts showing spending patterns using Chart.js
- **Monthly Reports**: Generate and export financial reports to CSV
- **Responsive Design**: Modern UI with Bootstrap 5 and custom CSS

## Tech Stack

- **Backend**: Flask, Flask-Login, Flask-WTF, Flask-SQLAlchemy
- **Frontend**: Jinja2 Templates, HTML5, CSS3, Bootstrap 5
- **Database**: SQLite3
- **Charts**: Chart.js

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python run.py
```

3. Open your browser and navigate to:
```
http://localhost:5000
```

## Usage

1. Register a new account
2. Log in with your credentials
3. Add income and expense transactions
4. View your dashboard for financial insights
5. Generate monthly reports
6. Export data to CSV

## Project Structure

```
expense-tracker/
│
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # Database models
│   ├── forms.py             # WTForms
│   ├── auth.py              # Authentication routes
│   ├── routes.py            # Main application routes
│   ├── templates/           # Jinja2 templates
│   └── static/              # CSS files
│
├── instance/
│   └── database.db          # SQLite database (auto-created)
│
├── run.py                   # Application entry point
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Security Features

- Password hashing with Werkzeug
- CSRF protection with Flask-WTF
- Session-based authentication
- SQL injection protection via SQLAlchemy ORM

## License

MIT License
