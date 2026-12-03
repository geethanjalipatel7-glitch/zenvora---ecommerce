# Zenvora — Home & Aesthetic E-Commerce Web Application

A full-stack e-commerce web application built with **Flask**, **SQLAlchemy**, **Flask-Login**, and **Bootstrap 5**. It supports responsive product browsing, search and category filtering, user authentication and profile management, shopping cart and order placement, live 4-stage order tracking, and an admin dashboard for inventory and order management.

## Tech Stack
- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Werkzeug
- **Database:** SQLite
- **Frontend:** HTML5, Jinja2, Bootstrap 5

## Project Features
- **Storefront, Search & Categories:** Browse products in a responsive grid, search by keyword, filter by category, and view dynamic online product images with automatic fallbacks.
- **User Authentication & Profile:** Register new accounts, log in/out securely, and view/manage user profile details.
- **Cart, Checkout & Order Tracking:** Add items, update quantities, place orders with payment details, and track order progress across **Confirmed → Packed → Shipped → Delivered** under `/orders`.
- **Admin Dashboard (`/admin`):** Add new products, update stock or pricing, remove items, and update customer order statuses.

## Setup & Installation
1. Install dependencies:
   ```bash
   pip install -r requirements.txt