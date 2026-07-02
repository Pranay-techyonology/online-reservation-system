# Online Reservation System

A full-stack web application built with **Flask** and **SQLite** that allows
users to register, log in, browse bookable services (tables, rooms, slots),
and make or cancel reservations. Includes an admin dashboard to manage all
bookings.

## Features

- User registration & login (passwords hashed with Werkzeug)
- Browse available services
- Book a reservation for a specific date, time slot, and party size
- Prevents double-booking of the same slot
- View and cancel your own reservations
- Admin dashboard to view/cancel all reservations
- Flash messages for user feedback

## Tech Stack

- Python 3.10+
- Flask
- Flask-SQLAlchemy (SQLite database)
- Jinja2 templates + vanilla CSS

## Project Structure

```
online-reservation-system/
├── app.py                 # Main Flask application (routes, models)
├── requirements.txt
├── templates/              # Jinja2 HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── reserve.html
│   ├── reservations.html
│   └── dashboard.html
├── static/css/style.css
└── .gitignore
```

## Setup & Run

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/online-reservation-system.git
cd online-reservation-system

# 2. Create a virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Initialize the database with sample services + admin user
flask --app app.py init-db

# 5. Run the app
python app.py
```

Visit **http://127.0.0.1:5000** in your browser.

## Demo Admin Login

```
username: admin
password: admin123
```

## Possible Extensions

- Email confirmation for bookings
- Payment integration
- Calendar view of availability
- REST API version for mobile clients

## License

MIT
