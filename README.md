# TicketConnect
Movie booking portfolio demo: FastAPI, React, SQLite, JWT and WebSockets.

Six sample movies, 18 demo show slots, 40 seats per show, two-minute holds, simulated payment, cancellation and booking history. SQLite write transactions and unique seat keys prevent duplicate allocations. WebSocket snapshots update once per second.

## Run on Windows
Create `.secret` containing a private random key, then run:

    python -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    .venv\Scripts\python.exe -m pytest -q
    .venv\Scripts\python.exe -m uvicorn main:app --port 8001

In another terminal:

    cd frontend
    npm install
    npm run dev

Frontend: http://localhost:5174
API docs: http://localhost:8001/docs

Demo only: fixed undated show slots, typographic movie cards, no admin UI, real payments, distributed Redis or PostgreSQL. Do not use as a production booking service.
