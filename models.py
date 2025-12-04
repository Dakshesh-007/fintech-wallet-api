from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Numeric
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    
    # Relationship with Wallet
    wallet = relationship("Wallet", back_populates="owner", uselist=False)


class Wallet(Base):
    __tablename__ = "wallets"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    balance = Column(Numeric(10, 2), default=0.00, nullable=False)  # DECIMAL(10, 2) for precise money handling
    currency = Column(String, default="INR", nullable=False)
    
    # Relationships
    owner = relationship("User", back_populates="wallet")
    sent_transactions = relationship(
        "Transaction", 
        foreign_keys="Transaction.sender_wallet_id",
        back_populates="sender_wallet"
    )
    received_transactions = relationship(
        "Transaction", 
        foreign_keys="Transaction.receiver_wallet_id",
        back_populates="receiver_wallet"
    )


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    sender_wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    receiver_wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)  # DECIMAL(10, 2) for precise money handling
    status = Column(String, default="pending", nullable=False)  # pending, completed, failed
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    idempotency_key = Column(String, unique=True, nullable=True, index=True)  # Prevent double-spending
    
    # Relationships
    sender_wallet = relationship(
        "Wallet", 
        foreign_keys=[sender_wallet_id],
        back_populates="sent_transactions"
    )
    receiver_wallet = relationship(
        "Wallet", 
        foreign_keys=[receiver_wallet_id],
        back_populates="received_transactions"
    )
