import sqlite3
import json
import os
import time
import secrets
import hashlib
import hmac
import smtplib
import ssl
from pathlib import Path
from email.message import EmailMessage
from contextlib import contextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr, Field

BASE = Path(__file__).resolve().parent
app = FastAPI(title="TicketConnect Advanced")
PRICE = 180
SEATS = [f"{r}{n}" for r in "ABCDE" for n in range(1,9)]
SHOWS = ["10:30 AM", "2:30 PM", "6:30 PM", "9:30 PM"]
SECRET = secrets.token_bytes(32)

@contextmanager
def db():
    conn = sqlite3.connect(BASE / "advanced.db", timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

with db() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS otp(
      email TEXT PRIMARY KEY,
      digest TEXT, expires REAL,
      sent REAL, attempts INTEGER
    );
    CREATE TABLE IF NOT EXISTS sessions(
      token TEXT PRIMARY KEY,
      email TEXT, expires REAL
    );
    CREATE TABLE IF NOT EXISTS reviews(
      movie TEXT, email TEXT,
      rating INTEGER, review TEXT,
      PRIMARY KEY(movie,email)
    );
    CREATE TABLE IF NOT EXISTS bookings(
      id TEXT PRIMARY KEY,
      movie TEXT, email TEXT,
      showtime TEXT, seats TEXT,
      amount INTEGER, created REAL
    );
    CREATE TABLE IF NOT EXISTS reserved(
      movie TEXT, showtime TEXT,
      seat TEXT, booking TEXT,
      PRIMARY KEY(movie,showtime,seat)
    );
    """)

def catalogue():
    return json.loads(
        (BASE/"frontend/public/movies.json")
        .read_text(encoding="utf-8-sig")
    )

def movie(mid):
    for m in catalogue():
        if str(m["pageid"]) == mid:
            return m
    raise HTTPException(404,"Movie not found")

from admin_email import send_admin_email as mail

def digest(email, code):
    return hmac.new(
        SECRET,(email+code).encode(),
        hashlib.sha256
    ).hexdigest()

def verified(c, token):
    row = c.execute(
        "SELECT email FROM sessions WHERE token=? AND expires>?",
        (token,time.time())
    ).fetchone()
    if not row:
        raise HTTPException(401,"Verify your email first")
    return row["email"]

class EmailInput(BaseModel):
    email: EmailStr

class VerifyInput(EmailInput):
    code: str = Field(min_length=6,max_length=6)

class ReviewInput(BaseModel):
    token: str
    movie: str
    rating: int = Field(ge=1,le=5)
    review: str = Field(max_length=1000)

class BookingInput(BaseModel):
    token: str
    movie: str
    showtime: str
    seats: list[str] = Field(min_length=1,max_length=8)

@app.get("/api/movies")
def movies():
    return catalogue()

@app.post("/api/otp/send")
def send_otp(data: EmailInput):
    email = str(data.email).lower()
    now = time.time()
    code = f"{secrets.randbelow(1000000):06d}"

    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute(
            "SELECT sent FROM otp WHERE email=?",(email,)
        ).fetchone()

        if row and now-row["sent"]<60:
            raise HTTPException(429,"Wait 60 seconds")

        c.execute(
            "INSERT OR REPLACE INTO otp VALUES(?,?,?,?,?)",
            (email,digest(email,code),now+300,now,0)
        )

    try:
        mail(email,"TicketConnect verification",
             f"Your OTP is {code}. Valid for 5 minutes.")
    except Exception:
        raise HTTPException(503,"Email delivery failed. Check Gmail settings.")

    return {"message":"OTP sent"}

@app.post("/api/otp/verify")
def verify_otp(data: VerifyInput):
    email = str(data.email).lower()
    token = None

    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute(
            "SELECT * FROM otp WHERE email=?",(email,)
        ).fetchone()

        if not row or row["expires"]<time.time() or row["attempts"]>=5:
            raise HTTPException(400,"OTP expired or attempts exceeded")

        if hmac.compare_digest(row["digest"],digest(email,data.code)):
            token = secrets.token_urlsafe(32)
            c.execute("DELETE FROM otp WHERE email=?",(email,))
            c.execute(
                "INSERT INTO sessions VALUES(?,?,?)",
                (token,email,time.time()+3600)
            )
        else:
            c.execute(
                "UPDATE otp SET attempts=attempts+1 WHERE email=?",
                (email,)
            )

    if not token:
        raise HTTPException(400,"Incorrect OTP")

    return {"token":token}

@app.get("/api/details/{mid}")
def details(mid: str):
    m = movie(mid)
    with db() as c:
        rows = c.execute(
            "SELECT rating,review FROM reviews WHERE movie=?",
            (mid,)
        ).fetchall()

    reviews = [dict(r) for r in rows]
    avg = round(sum(r["rating"] for r in reviews)/len(reviews),1) if reviews else None
    return {
        **m,"rating":avg,"reviews":reviews,
        "shows":SHOWS,"price":PRICE
    }

@app.post("/api/review")
def review(data: ReviewInput):
    movie(data.movie)
    with db() as c:
        email = verified(c,data.token)
        c.execute(
            "INSERT OR REPLACE INTO reviews VALUES(?,?,?,?)",
            (data.movie,email,data.rating,data.review)
        )
    return {"message":"Review saved"}

@app.get("/api/seats/{mid}")
def seats(mid: str, showtime: str):
    movie(mid)
    if showtime not in SHOWS:
        raise HTTPException(400,"Invalid show")
    with db() as c:
        rows = c.execute(
            "SELECT seat FROM reserved WHERE movie=? AND showtime=?",
            (mid,showtime)
        ).fetchall()
    return {"all":SEATS,"booked":[r["seat"] for r in rows]}

@app.post("/api/book")
def book(data: BookingInput):
    m = movie(data.movie)
    selected = list(set(data.seats))

    if data.showtime not in SHOWS or any(s not in SEATS for s in selected):
        raise HTTPException(400,"Invalid seat or show")

    bid = "TC-"+secrets.token_hex(6).upper()
    amount = len(selected)*PRICE

    try:
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            email = verified(c,data.token)

            c.execute(
                "INSERT INTO bookings VALUES(?,?,?,?,?,?,?)",
                (bid,data.movie,email,data.showtime,
                 ",".join(selected),amount,time.time())
            )

            for seat in selected:
                c.execute(
                    "INSERT INTO reserved VALUES(?,?,?,?)",
                    (data.movie,data.showtime,seat,bid)
                )
    except sqlite3.IntegrityError:
        raise HTTPException(409,"Seat already booked. Refresh seats.")

    sent = True

    try:
        mail(email,"TicketConnect booking confirmed",
             f"Booking ID: {bid}\n"
             f"Movie: {m['title']}\n"
             f"Demo Cinema\nShow: {data.showtime}\n"
             f"Seats: {', '.join(selected)}\n"
             f"Amount: INR {amount}\n"
             "Payment: Simulation\nEnjoy your movie!")
    except Exception:
        sent = False

    return {"booking":bid,"amount":amount,"email_sent":sent}

@app.get("/",response_class=HTMLResponse)
def home():
    return (BASE/"advanced.html").read_text(encoding="utf-8-sig")
