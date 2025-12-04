"""
Database Migration Script
Recreates the database with the new schema (Decimal precision and idempotency_key)
"""
import os
from database import engine, Base
from models import User, Wallet, Transaction

# Path to the database file
DB_PATH = "fintech_wallet.db"

def migrate():
    print("🔄 Starting database migration...")
    
    # Backup warning
    if os.path.exists(DB_PATH):
        print(f"⚠️  WARNING: Existing database '{DB_PATH}' will be deleted!")
        response = input("Continue? (yes/no): ")
        if response.lower() != 'yes':
            print("❌ Migration cancelled.")
            return
        
        # Delete old database
        os.remove(DB_PATH)
        print(f"✅ Deleted old database: {DB_PATH}")
    
    # Create new database with updated schema
    Base.metadata.create_all(bind=engine)
    print("✅ Created new database with updated schema:")
    print("   - Wallet.balance: Numeric(10, 2)")
    print("   - Transaction.amount: Numeric(10, 2)")
    print("   - Transaction.idempotency_key: String (unique, nullable)")
    print("\n🎉 Migration complete!")

if __name__ == "__main__":
    migrate()
