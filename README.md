# HR Management System + Device Gateway

This project is a simple HR system with real-time communication to devices.

## Features
- Add / Delete users
- Store user data in SQLite
- Save user photos
- Real-time updates using WebSocket
- Search users (by name or ID)
- Device simulation support

## Run Project

### 1. Install dependencies
pip install -r requirements.txt

### 2. Run server
python main.py

### 3. Open in browser
http://127.0.0.1:8080/hr

## Tech Stack
- Python
- FastAPI
- WebSocket
- SQLite

## Future Plans
- Connect to real devices (AI06)
- Odoo RPC integration
- Authentication system