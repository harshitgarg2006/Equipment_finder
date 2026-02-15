# NIT Jalandhar Equipment Portal

A real-time laboratory equipment allocation and queue management system developed for hackathon deployment.

## Features

* Live equipment search from central database (Google Sheet)
* Automatic allocation based on available quantity
* Waiting queue when equipment unavailable
* Return system auto-assigns next user
* Roll number based identification
* Clean web interface

## Tech Stack

* Python (Flask)
* SQLite
* Pandas
* HTML/CSS
* Render deployment

## Local Setup

1. Clone repository

```
git clone <repo-link>
cd flowunlock
```

2. Create virtual environment

```
python -m venv venv
venv\Scripts\activate
```

3. Install dependencies

```
pip install -r requirements.txt
```

4. Initialize database

```
python init_db.py
```

5. Run server

```
python app.py
```

Open browser:

```
http://127.0.0.1:5000
```

## Deployment

Hosted on Render using Gunicorn production server.

## Purpose

Designed to solve equipment conflicts in engineering labs by providing transparent allocation and automatic queuing.
