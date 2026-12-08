# iCaseHub – Academic MCA Mini Project Documentation

**Project Title:** iCaseHub – Apple iPhone Back Case E-Commerce Website  
**Course:** Master of Computer Applications (MCA)  
**Architecture:** Django Model-View-Template (MVT) Pattern  
**Technology Stack:** Python 3, Django 6, SQLite 3, HTML5, CSS3, JavaScript  

---

## 1. Introduction

Electronic commerce platforms have transformed retail by allowing consumers to purchase targeted lifestyle accessories anytime, anywhere. Within mobile accessories, Apple iPhone owners represent a uniquely discerning market demographic demanding precision fit, MagSafe compatibility, high-end materials, and distinct aesthetics.

**AppleCase** is an academic full-stack e-commerce project designed specifically for this specialized niche. Unlike bloated multi-brand retail platforms that cater generically to hundreds of conflicting smartphone models, AppleCase focuses **100% on Apple iPhone back cases**. The platform incorporates clean modern design inspired by Apple's minimalist aesthetic, paired with comprehensive back-end business logic including catalog navigation, session-based shopping cart handling, user authentication, customer wishlists, and end-to-end order processing.

---

## 2. Problem Statement

Existing multi-brand mobile accessory stores suffer from multiple usability limitations:
1. **Catalog Clutter:** Users must sift through hundreds of non-relevant Android brands (Samsung, Xiaomi, Vivo, etc.) just to locate an iPhone case.
2. **Inaccurate Fitment Descriptions:** Generic product listings frequently fail to distinguish between standard, Plus, Pro, and Pro Max dimensions.
3. **Overly Complex User Journeys:** Many web stores enforce aggressive mandatory login hurdles prior to cart creation, raising friction and drop-off rates.
4. **Poor Mobile Optimization:** Cumbersome table layouts and heavyweight JavaScript dependencies cause sluggish performance on handheld mobile devices.

---

## 3. Objectives of the Proposed System

- **Dedicated Brand Focus:** Exclusively showcase back cases engineered for Apple iPhone models (from iPhone 11 series up to the cutting-edge iPhone 17 series).
- **Clear Categorization:** Segment cases into 8 intuitive material and utility categories (Silicone, Transparent, MagSafe, Leather, Shockproof, Premium, Slim, Designer).
- **Frictionless Session Cart:** Allow guest shoppers to add items, modify quantities, and review live subtotal and savings calculations without requiring prior account registration.
- **Robust Role Separation:** Strictly separate everyday customer operations (`/cart/`, `/checkout/`, `/orders/`, `/profile/`) from administrative management (`/admin/`).
- **High-Performance Vanilla Frontend:** Deliver a lightweight, fast-loading, responsive interface built with pure CSS3 variables and Vanilla JavaScript, avoiding heavy external frameworks.
- **Viva-Ready Academic Structure:** Maintain clean, readable, modular Python/Django code adhering to PEP 8 standards with comprehensive inline comments.

---

## 4. Existing System vs. Proposed System

| Parameter | Existing Generic E-Commerce | AppleCase (Proposed System) |
| :--- | :--- | :--- |
| **Catalog Scope** | Scattered across hundreds of phone brands | 100% dedicated to Apple iPhone back cases |
| **Model Filtering** | Cluttered dropdowns with irrelevant models | Visual grid filtered specifically by iPhone generation |
| **Cart Storage** | Often requires forced authentication | Session-based (persistent across guest browsing) |
| **Frontend Weight** | Heavy bundle sizes (React, Bootstrap, external libs) | Ultra-lightweight Vanilla HTML5/CSS3/JavaScript |
| **Code Structure** | Obfuscated or multi-repository microservices | Clean, educational Django Model-View-Template (MVT) |
| **Demo Setup** | Complex external payment gateway APIs & keys | Academic simulated payment mode + Cash on Delivery |

---

## 5. Scope of the Project

The scope of AppleCase encompasses:
- Browsing cases by iPhone generation (iPhone 11 through iPhone 17).
- Filtering cases by style category, model compatibility, price threshold, and ratings.
- Keyword searching across product titles, descriptions, and compatibility tags.
- Detailed product analysis featuring pricing, stock status, ratings, and related recommendations.
- Non-intrusive shopping cart persistence using Django sessions.
- User registration, login authentication, and customer profile management.
- Personalized product wishlisting.
- Checkout workflow with delivery address capture, payment mode selection, and order ID generation.
- Customer order history review with step-by-step dispatch status tracking.
- Administrative control panel for inventory maintenance and order fulfillment.

---

## 6. System Requirements

### 6.1 Software Requirements
- **Operating System:** Windows 10/11, macOS, or Linux
- **Language:** Python 3.10 or higher (Tested on Python 3.14)
- **Web Framework:** Django 5.x / 6.x
- **Image Processing:** Pillow 10.x / 12.x
- **Database:** SQLite 3 (Default relational engine bundled with Python)
- **Browser:** Any modern web browser (Google Chrome, Mozilla Firefox, Microsoft Edge, Safari)

### 6.2 Hardware Requirements (Minimal)
- **Processor:** Intel Core i3 or equivalent AMD processor (2.0 GHz+)
- **RAM:** 4 GB minimum (8 GB recommended)
- **Storage:** 500 MB free hard disk space

---

## 7. System Architecture (Django MVT Pattern)

Django utilizes the **Model-View-Template (MVT)** architectural design pattern:

```text
       HTTP Request
            │
            ▼
     [ urls.py ] (URL Dispatcher)
            │
            ▼
    [ views.py ] (Business Logic & Controllers)
       │         ▲
       │ Query   │ Data
       ▼         │
   [ models.py ] (ORM Layer) ◄──► [ SQLite Database ]
       │
       ▼ Renders Context Data
  [ templates/ ] (HTML5 Presentation + static/ CSS & JS)
       │
       ▼
   HTTP Response (Rendered HTML Page to Browser)
```

1. **Model (`models.py`):** Defines the database structure and relationships. Handles data validation and abstracts SQL queries via Django ORM.
2. **View (`views.py`):** Acts as the controller. Receives HTTP requests, executes business logic (e.g. cart calculations, authentication checks, order generation), queries Models, and sends context data to Templates.
3. **Template (`templates/`):** Presentation layer. Renders dynamic HTML using Django Template Language (DTL) tags such as `{% for %}`, `{% if %}`, and `{{ variable }}`.

---

## 8. Functional Modules

### 8.1 User Management & Authentication Module
- User registration with unique username and email validation.
- Password encryption using Django's default PBKDF2 with SHA-256 algorithm.
- Session-based login and logout workflows.
- User profile dashboard displaying contact info, member tenure, and count of active orders and wishlist items.

### 8.2 Product Catalog & Search Module
- Dynamic multi-criteria product filtering:
  - By category slug (`/category/<slug>/`).
  - By iPhone model identifier (`/model/<id>/`).
  - By minimum and maximum price range.
  - Sorting by price (ascending/descending), rating, or new arrivals.
- Multi-field keyword search querying title, description, category, and iPhone model.

### 8.3 Shopping Cart Module
- Operates on `request.session['cart']`.
- Supports guest shoppers without forcing upfront registration.
- Line item quantity increments and decrements with stock boundary enforcement.
- Automated discount calculation and free shipping threshold (orders &ge; ₹999 receive free delivery).

### 8.4 Wishlist Module
- Personal bookmarking module for authenticated customers.
- Direct one-click toggle from product cards or detail pages.
- Wishlist management interface with single-click "Add to Cart" transfer.

### 8.5 Checkout & Order Fulfillment Module
- Pre-populates logged-in user credentials while allowing custom shipping address entry.
- Supports **Cash on Delivery (COD)** and an explicitly unpaid **Demo Online Payment** option; no real payment is collected or marked paid.
- Generates a formatted order number (e.g. `ORD20260917966`).
- Converts session cart contents into permanent `OrderItem` database records.
- Revalidates current prices and stock before order placement, then creates the order, line items, and inventory deductions atomically.
- Displays a confirmation summary with a printable invoice receipt.

### 8.6 Admin Management Module
- Custom navy-and-blue Django admin dashboard at `/admin/` with permission-aware metrics, recent orders, sales trend, top products, order statuses, low-stock alerts, and inquiry notifications based on stored database records.
- Sidebar links to the existing product, category, iPhone model, customer, order, inventory, inquiry, reports, profile, and logout workflows.
- Pre-populated slugs, search bars, and hierarchical filters for products and orders.
- Product creation/editing with image upload, search, filtering, pagination, and delete actions.
- Direct inline editing of prices, stock quantities, and availability statuses, with server-side stock input validation.
- Order progression updates (`Pending` &rarr; `Confirmed` &rarr; `Packed` &rarr; `Shipped` &rarr; `Delivered`).
- Staff can review and resolve contact inquiries saved by the contact form.
- Paid revenue includes only orders marked paid and not cancelled; the sales chart and top-selling list use real order and line-item records.

---

## 9. Database Design & Schema Details

```
+------------------+         +-----------------------+
|     Category     |         |      IPhoneModel      |
+------------------+         +-----------------------+
| id (PK)          |         | id (PK)               |
| name             |         | name                  |
| slug             |         | series                |
| description      |         | description           |
| image            |         | order_priority        |
+--------+---------+         +-----------+-----------+
         | 1                             | 1
         |                               |
         | M                             | M
         +---------------+---------------+
                         |
                         ▼
             +-----------------------+
             |        Product        |
             +-----------------------+
             | id (PK)               |
             | name                  |
             | slug                  |
             | description           |
             | price                 |
             | discount_price        |
             | image                 |
             | category_id (FK)      |
             | iphone_model_id (FK)  |
             | stock                 |
             | rating                |
             | is_featured           |
             | is_available          |
             +-----------+-----------+
                         |
         +---------------+---------------+
         | 1                             | 1
         | M                             | M
         ▼                               ▼
+-----------------------+     +-----------------------+
|       OrderItem       |     |       Wishlist        |
+-----------------------+     +-----------------------+
| id (PK)               |     | id (PK)               |
| order_id (FK)         |     | user_id (FK)          |
| product_id (FK)       |     | product_id (FK)       |
| product_name          |     | created_at            |
| iphone_model_name     |     +-----------------------+
| price                 |
| quantity              |
| subtotal              |
+-----------+-----------+
            | M
            |
            | 1
+-----------▼-----------+
|         Order         |
+-----------------------+
| id (PK)               |
| order_number          |
| user_id (FK)          |
| full_name             |
| phone                 |
| email                 |
| address, city, state  |
| pincode               |
| total_amount          |
| payment_method        |
| payment_status        |
| order_status          |
| created_at            |
+-----------------------+
```

---

## 10. Frequently Asked Viva Questions & Answers

### Q1: What is the MVT architecture in Django?
**Answer:** MVT stands for **Model-View-Template**:
- **Model:** Python classes that define data models and interact with the database via Django ORM.
- **View:** Python functions or classes that receive web requests and return web responses, executing application business logic.
- **Template:** HTML documents enriched with Django Template Language (DTL) tags to present information to users.

### Q2: How is the shopping cart managed before a user logs in?
**Answer:** The cart is maintained in **Django Sessions** (`request.session['cart']`). Django automatically issues a session cookie to the client browser. Cart item IDs, quantities, and prices are stored in session storage on the server until checkout, when the session data is converted into permanent `Order` and `OrderItem` database rows.

### Q3: Why is SQLite chosen for this mini project?
**Answer:** SQLite is an embedded, serverless, zero-configuration relational database engine natively supported by Python. It stores the entire database in a single file (`db.sqlite3`), making the academic project completely portable and effortless to demonstrate across different evaluation systems without requiring an external database server like MySQL or PostgreSQL.

### Q4: How is security handled in AppleCase?
**Answer:**
1. **CSRF Tokens:** Every POST form includes `{% csrf_token %}` to prevent Cross-Site Request Forgery attacks.
2. **Password Hashing:** Passwords are never stored in plaintext; Django hashes them using PBKDF2 with SHA-256 and salted cryptographic keys.
3. **SQL Injection Defense:** Database queries use Django's ORM parameterized query builder rather than raw SQL string concatenation.
4. **Access Control:** Sensitive views are protected with the `@login_required` decorator.

### Q5: How does the search function operate?
**Answer:** The search view extracts query string `q` from the request and uses Django ORM's `Q` object to execute case-insensitive `icontains` filter lookups across product name, description, compatible iPhone model name, and category name simultaneously.

### Q6: How does inventory management work when an order is placed?
**Answer:** During checkout form processing in `views.checkout`, the system iterates through each cart item, retrieves the corresponding `Product` instance from the database, deducts the purchased quantity from `product.stock`, and saves the updated stock count back to the database.

---

## 11. Future Enhancements

1. **Production Payment Gateway Integration:** Integrating Razorpay, Stripe, or PayPal for live card and UPI settlement.
2. **Customer Reviews & Ratings System:** Allowing verified buyers to post photos and text reviews.
3. **Automated Invoice PDF Generation:** Utilizing libraries like `WeasyPrint` or `ReportLab` to produce downloadable PDF invoices.
4. **WhatsApp & SMS Order Tracking:** Dispatching automatic SMS/WhatsApp tracking notifications upon order shipment.

---

## 12. Conclusion

The **AppleCase** project demonstrates a complete, cohesive, and practical implementation of an e-commerce web platform developed using Python and Django. By narrowing the scope exclusively to Apple iPhone accessories and applying clean software design patterns, the system delivers an engaging user experience, reliable order workflows, and a well-structured codebase ideally suited for an MCA Mini Project submission and academic viva defense.
