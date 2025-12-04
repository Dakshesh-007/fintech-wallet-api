# 🔐 Secure P2P Transaction API

A high-performance **FinTech backend API** built with **FastAPI**, featuring JWT authentication and atomic transaction support for secure peer-to-peer money transfers.

## 📋 Overview

This project demonstrates a production-ready RESTful API for a digital wallet system with secure user authentication, wallet management, and P2P money transfers. Built with modern Python technologies and following best practices for financial applications.

## ✨ Features

- **🔒 Secure Authentication**: JWT-based authentication with bcrypt password hashing
- **💰 Wallet Management**: Individual wallets for each user with INR currency support
- **💸 P2P Transfers**: Safe peer-to-peer money transfers between users
- **🔄 ACID Compliance**: Atomic database transactions preventing race conditions
- **📊 Transaction History**: Complete audit trail of all sent and received transactions
- **📝 Auto-generated API Docs**: Interactive Swagger UI documentation
- **✅ Input Validation**: Comprehensive request validation using Pydantic
- **🛡️ Security**: Password hashing, JWT tokens, and SQL injection protection

## 🛠️ Tech Stack

- **[FastAPI](https://fastapi.tiangolo.com/)** - Modern, high-performance web framework for building APIs
- **[SQLAlchemy](https://www.sqlalchemy.org/)** - Powerful ORM with transaction support
- **[SQLite](https://www.sqlite.org/)** - Lightweight, serverless database
- **[PyJWT (python-jose)](https://github.com/mpdavis/python-jose)** - JSON Web Token authentication
- **[Passlib](https://passlib.readthedocs.io/)** - Password hashing with bcrypt
- **[Pydantic](https://pydantic-docs.helpmanual.io/)** - Data validation and settings management
- **[Uvicorn](https://www.uvicorn.org/)** - ASGI server for FastAPI

## 📁 Project Structure

```
fintech-project/
│
├── main.py              # FastAPI application and endpoints
├── models.py            # SQLAlchemy database models
├── schemas.py           # Pydantic schemas for validation
├── database.py          # Database configuration and session
├── utils.py             # Security utilities (JWT, password hashing)
├── requirements.txt     # Project dependencies
├── fintech_wallet.db    # SQLite database (created on first run)
└── README.md            # Project documentation
```

## 🚀 Installation & Setup

### Prerequisites

- Python 3.9 or higher
- pip (Python package manager)

### Step 1: Clone the Repository

```bash
git clone <your-repository-url>
cd fintech-project
```

### Step 2: Create Virtual Environment

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**macOS/Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
uvicorn main:app --reload
```

The API will be available at: `http://127.0.0.1:8000`

## 📖 API Documentation

Once the server is running, access the interactive API documentation:

- **Swagger UI**: http://127.0.0.1:8000/docs
- **ReDoc**: http://127.0.0.1:8000/redoc

## 🔌 API Endpoints

### Authentication

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/register` | Register a new user | ❌ |
| POST | `/login` | Login and get JWT token | ❌ |

### User

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/users/me` | Get current user info | ✅ |

### Wallet

| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/wallet/me` | Get current user's wallet | ✅ |
| POST | `/wallet/deposit` | Deposit money to wallet | ✅ |
| POST | `/wallet/transfer` | Transfer money to another user | ✅ |
| GET | `/wallet/history` | Get transaction history | ✅ |

## 💡 Usage Examples

### 1. Register a New User

```bash
curl -X POST "http://127.0.0.1:8000/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "email": "john@example.com",
    "password": "secure_password123"
  }'
```

### 2. Login

```bash
curl -X POST "http://127.0.0.1:8000/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john_doe&password=secure_password123"
```

**Response:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

### 3. Deposit Money

```bash
curl -X POST "http://127.0.0.1:8000/wallet/deposit" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 1000.0
  }'
```

### 4. Transfer Money

```bash
curl -X POST "http://127.0.0.1:8000/wallet/transfer" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "receiver_username": "jane_doe",
    "amount": 250.0
  }'
```

### 5. Get Transaction History

```bash
curl -X GET "http://127.0.0.1:8000/wallet/history" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## 🏗️ Database Schema

### Users Table
- `id`: Primary Key
- `username`: Unique username
- `email`: Unique email address
- `hashed_password`: Bcrypt hashed password

### Wallets Table
- `id`: Primary Key
- `user_id`: Foreign Key to Users
- `balance`: Current balance (Float)
- `currency`: Currency type (default: INR)

### Transactions Table
- `id`: Primary Key
- `sender_wallet_id`: Foreign Key to Wallets
- `receiver_wallet_id`: Foreign Key to Wallets
- `amount`: Transaction amount
- `status`: Transaction status (completed/pending/failed)
- `timestamp`: Transaction timestamp

## 🔐 Security Features

1. **Password Security**: Passwords are hashed using bcrypt before storage
2. **JWT Authentication**: Stateless authentication using JSON Web Tokens
3. **Token Expiration**: Access tokens expire after 30 minutes
4. **SQL Injection Protection**: SQLAlchemy ORM prevents SQL injection attacks
5. **HTTPS Ready**: Can be deployed with SSL/TLS certificates
6. **Input Validation**: Pydantic models validate all incoming data

## 🧪 Testing with Swagger UI

1. Navigate to http://127.0.0.1:8000/docs
2. Click on `/register` and register a new user
3. Use `/login` to get your JWT token
4. Click the **Authorize** button at the top
5. Enter: `Bearer YOUR_JWT_TOKEN`
6. Now you can test all protected endpoints!

## 📈 Future Enhancements

- [ ] Add support for multiple currencies
- [ ] Implement transaction fees
- [ ] Add email verification
- [ ] Implement two-factor authentication (2FA)
- [ ] Add rate limiting for API endpoints
- [ ] Implement withdrawal functionality
- [ ] Add webhook notifications for transactions
- [ ] Create admin dashboard
- [ ] Add transaction reversal/refund capability
- [ ] Implement scheduled payments

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 👤 Author

**Your Name**
- Portfolio: [your-portfolio.com](https://your-portfolio.com)
- LinkedIn: [your-linkedin](https://linkedin.com/in/your-profile)
- GitHub: [@your-github](https://github.com/your-username)

## 🙏 Acknowledgments

- FastAPI documentation and community
- SQLAlchemy for excellent ORM support
- The Python community for amazing libraries

---

⭐ **Star this repository if you find it helpful!**

## 📧 Contact

For any queries or suggestions, feel free to reach out at: contact@example.com

---

**Made with ❤️ and Python**
