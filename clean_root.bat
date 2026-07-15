@echo off
echo Cleaning up legacy root files (app.js, database.py, style.css, server.py, etc.)...
del app.js
del database.py
del football_booking.db
del football_booking_db.sql
del index.html
del init_db.py
del server.py
del style.css
echo Legacy root files removed successfully!
pause
