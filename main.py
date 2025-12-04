from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from jose import JWTError, jwt
from typing import Optional
import logging
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from database import engine, get_db, Base
from models import User, Wallet, Transaction
from schemas import (
    UserCreate, UserResponse, WalletResponse, 
    TransactionCreate, TransactionResponse,
    DepositRequest, TransferRequest
)
from utils import (
    get_password_hash, 
    verify_password, 
    create_access_token,
    SECRET_KEY,
    ALGORITHM
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('fintech_api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)

# Initialize FastAPI app with metadata
app = FastAPI(
    title="Secure P2P Transaction API",
    description="""
    ## A high-performance FinTech backend API with JWT authentication and atomic transaction support.
    
    ### Features:
    * **User Authentication**: Secure JWT-based authentication with bcrypt password hashing
    * **Wallet Management**: Individual wallets for each user with INR currency support
    * **P2P Transfers**: Safe peer-to-peer money transfers with ACID compliance
    * **Transaction History**: Complete audit trail of all transactions
    * **Atomic Operations**: Race-condition-free financial operations
    
    ### Tech Stack:
    * FastAPI - Modern, high-performance web framework
    * SQLAlchemy - Powerful ORM with transaction support
    * SQLite - Lightweight database
    * PyJWT - JSON Web Token authentication
    * Bcrypt - Secure password hashing
    """,
    version="1.0.0",
    contact={
        "name": "FinTech API",
        "email": "contact@example.com",
    },
    license_info={
        "name": "MIT",
    }
)

# Add rate limiter to app state
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# OAuth2 scheme for token authentication
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


# ============================================
# Global Exception Handlers
# ============================================

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler for all unhandled exceptions.
    Prevents exposing internal errors to clients.
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal Server Error"}
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """
    Handler for ValueError exceptions (logic errors).
    """
    logger.warning(f"ValueError occurred: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


# ============================================
# Authentication Dependency
# ============================================

async def get_current_user(
    token: str = Depends(oauth2_scheme), 
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency to get the current authenticated user from JWT token.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Decode JWT token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        
        if username is None:
            raise credentials_exception
            
    except JWTError:
        raise credentials_exception
    
    # Fetch user from database
    user = db.query(User).filter(User.username == username).first()
    
    if user is None:
        raise credentials_exception
    
    return user


# ============================================
# Authentication Endpoints
# ============================================

@app.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["Authentication"])
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    """
    Register a new user and automatically create a wallet.
    
    - **username**: Unique username for the account
    - **email**: Valid email address
    - **password**: Secure password (will be hashed)
    
    Returns the created user and automatically creates an empty wallet.
    """
    # Check if username already exists
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Check if email already exists
    existing_email = db.query(User).filter(User.email == user_data.email).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash the password
    hashed_password = get_password_hash(user_data.password)
    
    # Create new user
    new_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed_password
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Automatically create a wallet for the new user
    new_wallet = Wallet(
        user_id=new_user.id,
        balance=0.0,
        currency="INR"
    )
    
    db.add(new_wallet)
    db.commit()
    db.refresh(new_wallet)
    
    return new_user


@app.post("/login", tags=["Authentication"])
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    """
    Login endpoint that returns a JWT access token.
    
    - **username**: Your username
    - **password**: Your password
    
    Returns a JWT token to be used in the Authorization header for protected endpoints.
    """
    # Find user by username
    user = db.query(User).filter(User.username == form_data.username).first()
    
    # Verify user exists and password is correct
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create JWT access token
    access_token = create_access_token(data={"sub": user.username})
    
    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ============================================
# Test Endpoints
# ============================================

@app.get("/", tags=["General"])
def root():
    """
    Root endpoint to verify API is running.
    
    Health check endpoint to confirm the API is operational.
    """
    return {
        "message": "Welcome to Secure P2P Transaction API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/users/me", response_model=UserResponse, tags=["User"])
def read_users_me(current_user: User = Depends(get_current_user)):
    """
    Get current authenticated user's information.
    
    Requires authentication. Returns the profile of the currently logged-in user.
    """
    return current_user


@app.get("/wallet/me", response_model=WalletResponse, tags=["Wallet"])
def get_my_wallet(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current authenticated user's wallet information.
    
    Requires authentication. Returns wallet details including balance and currency.
    """
    wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    return wallet


# ============================================
# Wallet Operations (FinTech Core)
# ============================================

@app.post("/wallet/deposit", response_model=WalletResponse, tags=["Wallet"])
def deposit_to_wallet(
    deposit_data: DepositRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deposit money into the current user's wallet.
    
    - **amount**: Positive amount to deposit (for testing purposes)
    
    Requires authentication. Adds the specified amount to your wallet balance.
    """
    # Validate amount
    if deposit_data.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deposit amount must be positive"
        )
    
    # Get user's wallet
    wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    # Add amount to wallet
    wallet.balance += deposit_data.amount
    
    db.commit()
    db.refresh(wallet)
    
    return wallet


@app.post("/wallet/transfer", response_model=TransactionResponse, tags=["Wallet"])
@limiter.limit("5/minute")
def transfer_money(
    request: Request,
    transfer_data: TransferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Transfer money from current user's wallet to another user's wallet.
    
    - **receiver_username**: Username of the recipient
    - **amount**: Positive amount to transfer
    - **idempotency_key**: Optional unique key to prevent duplicate transfers
    
    Requires authentication. Uses atomic database transactions to ensure ACID properties.
    Validates sufficient balance before executing the transfer.
    
    **Idempotency**: If the same idempotency_key is used multiple times, the transfer
    will only be executed once, and subsequent requests will return the original transaction.
    """
    # IDEMPOTENCY CHECK: Check if this transaction already exists
    if transfer_data.idempotency_key:
        existing_transaction = db.query(Transaction).filter(
            Transaction.idempotency_key == transfer_data.idempotency_key
        ).first()
        
        if existing_transaction:
            logger.info(
                f"Idempotent request detected. Returning existing transaction ID: {existing_transaction.id}"
            )
            return existing_transaction
    
    # Validate amount
    if transfer_data.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transfer amount must be positive"
        )
    
    # Get sender's wallet
    sender_wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    
    if not sender_wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sender wallet not found"
        )
    
    # Check if sender has sufficient balance
    if sender_wallet.balance < transfer_data.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient balance. Available: {sender_wallet.balance}, Required: {transfer_data.amount}"
        )
    
    # Find receiver by username
    receiver = db.query(User).filter(User.username == transfer_data.receiver_username).first()
    
    if not receiver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receiver not found"
        )
    
    # Prevent self-transfer
    if receiver.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot transfer to yourself"
        )
    
    # Get receiver's wallet
    receiver_wallet = db.query(Wallet).filter(Wallet.user_id == receiver.id).first()
    
    if not receiver_wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Receiver wallet not found"
        )
    
    # Begin atomic transaction with explicit transaction boundary
    try:
        # Start transaction explicitly
        db.begin_nested()  # Creates a savepoint for atomic operations
        
        # Lock wallets to prevent race conditions (SELECT FOR UPDATE)
        sender_wallet = db.query(Wallet).filter(
            Wallet.user_id == current_user.id
        ).with_for_update().first()
        
        receiver_wallet = db.query(Wallet).filter(
            Wallet.user_id == receiver.id
        ).with_for_update().first()
        
        # Re-check balance inside transaction (critical for race condition prevention)
        if sender_wallet.balance < transfer_data.amount:
            db.rollback()
            logger.warning(
                f"Transfer failed - Insufficient funds for {current_user.username}. "
                f"Available: {sender_wallet.balance}, Required: {transfer_data.amount}"
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient balance. Available: {sender_wallet.balance}, Required: {transfer_data.amount}"
            )
        
        # Deduct from sender
        sender_wallet.balance -= transfer_data.amount
        
        # Add to receiver
        receiver_wallet.balance += transfer_data.amount
        
        # Create transaction record with idempotency_key
        transaction = Transaction(
            sender_wallet_id=sender_wallet.id,
            receiver_wallet_id=receiver_wallet.id,
            amount=transfer_data.amount,
            status="completed",
            idempotency_key=transfer_data.idempotency_key
        )
        
        db.add(transaction)
        
        # Commit all changes atomically
        db.commit()
        db.refresh(transaction)
        
        # Log successful transfer
        logger.info(
            f"Transfer of {transfer_data.amount} INR from {current_user.username} "
            f"to {transfer_data.receiver_username} successful. Transaction ID: {transaction.id}"
        )
        
        return transaction
        
    except HTTPException:
        # Re-raise HTTP exceptions (like insufficient balance)
        raise
    except Exception as e:
        # Rollback on any error
        db.rollback()
        logger.error(
            f"Transfer failed for {current_user.username}: {str(e)}",
            exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transfer failed: {str(e)}"
        )


@app.get("/wallet/history", response_model=list[TransactionResponse], tags=["Wallet"])
def get_transaction_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get transaction history for the current user (both sent and received).
    
    Requires authentication. Returns a list of all transactions where you are either
    the sender or receiver, ordered by most recent first.
    """
    # Get user's wallet
    wallet = db.query(Wallet).filter(Wallet.user_id == current_user.id).first()
    
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found"
        )
    
    # Get all transactions where user is sender or receiver
    transactions = db.query(Transaction).filter(
        (Transaction.sender_wallet_id == wallet.id) | 
        (Transaction.receiver_wallet_id == wallet.id)
    ).order_by(Transaction.timestamp.desc()).all()
    
    return transactions
