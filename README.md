## 👨‍💻 Developer

**Name:** Joel Baby Jacob  
**Course:** Master of Computer Applications (MCA)  
**Project:** iCaseHub – iPhone Backcase Store Management System  
**Technology:** Python, Django, HTML, CSS, JavaScript

# 📱 iCaseHub – iPhone Backcase Store Management System

## 📌 Project Overview

**iCaseHub** is a web-based e-commerce application developed using Python Django. It is designed to simplify the buying and management of iPhone back cases through an online platform.

The system allows customers to explore different iPhone back case collections, select products based on their iPhone models, add products to their shopping cart, and place orders.

It also provides an admin panel to manage products, categories, stock, customer details, and orders efficiently.

## 🎯 Objectives

- To develop an online platform for purchasing iPhone back cases.
- To provide an easy-to-use shopping experience.
- To manage products, categories, and inventory.
- To simplify customer order management.
- To provide an admin dashboard for store management.

## ✨ Key Features

### 👤 Customer Module
- Customer Registration and Login
- Browse Available Products
- Search and Filter Products
- View Product Details
- Select iPhone Models
- Add Products to Shopping Cart
- Manage Cart Items
- Place Orders
- View Order History
- Track Order Status

### 🔐 Admin Module
- Admin Login
- Dashboard Management
- Add, Edit, and Delete Products
- Manage Product Categories
- Manage iPhone Models
- Update Product Prices
- Manage Stock Availability
- View Customer Orders
- Update Order Status

## 📱 Product Categories

The application supports different iPhone back case collections:

- Silicone Cases
- Transparent Cases
- Special Offers

Supported iPhone models include:

- iPhone 11 Series
- iPhone 12 Series
- iPhone 13 Series
- iPhone 14 Series
- iPhone 15 Series
- iPhone 16 Series
- iPhone 17 Series

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend Programming |
| Django | Web Framework |
| HTML5 | Webpage Structure |
| CSS3 | Styling |
| JavaScript | Frontend Interactions |
| SQLite | Database (if configured) |
| Bootstrap | Responsive UI (if used) |

## ⚙️ Installation and Setup

Follow these steps to run the project locally.

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/iCaseHub.git
```

### 2. Navigate to the Project Folder

```bash
cd iCaseHub
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Apply Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 7. Create Superuser

```bash
python manage.py createsuperuser
```

### 8. Run the Development Server

```bash
python manage.py runserver
```

Open your browser and visit:

```text
http://127.0.0.1:8000/
```

Admin Panel:

```text
http://127.0.0.1:8000/admin/
```

## 📂 Project Structure

```text
iCaseHub/
│
├── manage.py
├── requirements.txt
│
├── project/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── app/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   └── admin.py
│
├── templates/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── media/
```

*Note: The folder structure above is illustrative. Adjust it to match your actual Django project.*

## 🚀 Future Enhancements

- Online Payment Gateway Integration
- Product Recommendation System using Machine Learning
- Customer Product Reviews and Ratings
- Wishlist Functionality
- Email Notifications for Orders
- Sales Analytics and Reports
- Improved Mobile Responsiveness

## 🎓 Project Information

**Project Name:** iCaseHub – iPhone Backcase Store Management System

**Project Type:** MCA Mini Project

**Backend:** Python Django

**Domain:** E-Commerce / Web Application



---



