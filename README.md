# TicketConnect

A full-stack movie ticket booking portfolio project.

## Features

- Multi-language movie catalogue
- Movie posters and available details
- Movie search and language filters
- Latest and blockbuster movie collections
- Customer ratings and reviews
- Email OTP verification
- Admin SMTP email service
- Interactive seat selection
- Demo movie show timings
- Database-level double-booking prevention
- Simulated payment and booking
- Booking confirmation emails
- Swagger API documentation

## Technology Stack

- Python
- FastAPI
- SQLite
- HTML5
- CSS3
- JavaScript
- React and Vite (original frontend)
- Gmail SMTP
- Git and GitHub

## Run Locally

Configure the administrator Gmail account and
Google App Password securely on your computer.

Run the startup script after configuring the
encrypted Windows admin email credentials.

    powershell.exe -ExecutionPolicy Bypass -File .\start-ticketconnect.ps1

Website: http://127.0.0.1:8010

Swagger: http://127.0.0.1:8010/docs

## Security

- Admin credentials stored outside the repository
- Secure random six-digit OTP
- Five-minute OTP expiry
- Limited OTP verification attempts
- OTP resend cooldown
- Database uniqueness constraints

## Project Scope

This is an educational portfolio application.
Show timings and payments are simulated.
Movie images and metadata depend on imported
catalogue sources. Email delivery requires valid
administrator SMTP configuration.

## Developer

Surasani Yaswanth Reddy
