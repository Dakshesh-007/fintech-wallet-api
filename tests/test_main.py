"""
Automated tests for FinTech P2P Wallet API

Test Coverage:
1. User Registration
2. User Login (JWT Authentication)
3. Wallet Operations (Deposit)
4. Transfer Success (Balance Updates)
5. Transfer Failure (Insufficient Funds)
6. Idempotency (Double-Spending Prevention)
"""
import pytest
from decimal import Decimal
from fastapi.testclient import TestClient


# ============================================
# Test 1: User Registration
# ============================================

def test_register_user_success(client):
    """
    Test successful user registration.
    Verify: User is created and wallet is auto-created.
    """
    response = client.post("/register", json={
        "username": "testuser",
        "email": "testuser@example.com",
        "password": "securepass123"
    })
    
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "testuser@example.com"
    assert "id" in data
    assert "password" not in data  # Password should not be in response


def test_register_duplicate_username(client):
    """
    Test registration with duplicate username.
    Verify: Returns 400 error.
    """
    # Register first user
    client.post("/register", json={
        "username": "duplicate",
        "email": "user1@example.com",
        "password": "pass123"
    })
    
    # Try to register with same username
    response = client.post("/register", json={
        "username": "duplicate",
        "email": "user2@example.com",
        "password": "pass456"
    })
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


def test_register_duplicate_email(client):
    """
    Test registration with duplicate email.
    Verify: Returns 400 error.
    """
    # Register first user
    client.post("/register", json={
        "username": "user1",
        "email": "duplicate@example.com",
        "password": "pass123"
    })
    
    # Try to register with same email
    response = client.post("/register", json={
        "username": "user2",
        "email": "duplicate@example.com",
        "password": "pass456"
    })
    
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"].lower()


# ============================================
# Test 2: User Login (JWT)
# ============================================

def test_login_success(client):
    """
    Test successful login and JWT token generation.
    Verify: Returns access token.
    """
    # Register user first
    client.post("/register", json={
        "username": "loginuser",
        "email": "login@example.com",
        "password": "loginpass123"
    })
    
    # Login
    response = client.post("/login", data={
        "username": "loginuser",
        "password": "loginpass123"
    })
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["access_token"]) > 50  # JWT token should be long


def test_login_wrong_password(client):
    """
    Test login with incorrect password.
    Verify: Returns 401 error.
    """
    # Register user
    client.post("/register", json={
        "username": "secureuser",
        "email": "secure@example.com",
        "password": "correctpass"
    })
    
    # Try login with wrong password
    response = client.post("/login", data={
        "username": "secureuser",
        "password": "wrongpass"
    })
    
    assert response.status_code == 401
    assert "incorrect" in response.json()["detail"].lower()


def test_login_nonexistent_user(client):
    """
    Test login with non-existent username.
    Verify: Returns 401 error.
    """
    response = client.post("/login", data={
        "username": "ghostuser",
        "password": "anypass"
    })
    
    assert response.status_code == 401


# ============================================
# Test 3: Protected Endpoints (Authentication)
# ============================================

def test_get_user_profile(client, alice_token):
    """
    Test getting current user profile with JWT token.
    Verify: Returns user information.
    """
    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "alice"
    assert data["email"] == "alice@example.com"


def test_get_wallet_info(client, alice_token):
    """
    Test getting wallet information.
    Verify: Wallet exists with 0 initial balance.
    """
    response = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "balance" in data
    assert Decimal(str(data["balance"])) == Decimal("0.00")
    assert data["currency"] == "INR"


def test_unauthorized_access(client):
    """
    Test accessing protected endpoint without token.
    Verify: Returns 401 error.
    """
    response = client.get("/users/me")
    
    assert response.status_code == 401


# ============================================
# Test 4: Wallet Deposit
# ============================================

def test_deposit_success(client, alice_token):
    """
    Test depositing money to wallet.
    Verify: Balance increases correctly.
    """
    # Deposit 100.00
    response = client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 100.00}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert Decimal(str(data["balance"])) == Decimal("100.00")


def test_deposit_invalid_amount(client, alice_token):
    """
    Test depositing negative amount.
    Verify: Returns 422 validation error.
    """
    response = client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": -50.00}
    )
    
    assert response.status_code == 422  # Pydantic validation error


# ============================================
# Test 5: Transfer Success
# ============================================

def test_transfer_success(client, alice_token, bob_token):
    """
    Test successful money transfer from Alice to Bob.
    Verify: Both balances update correctly.
    """
    # Alice deposits 500.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 500.00}
    )
    
    # Bob deposits 100.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {bob_token}"},
        json={"amount": 100.00}
    )
    
    # Alice transfers 250.00 to Bob
    transfer_response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 250.00
        }
    )
    
    assert transfer_response.status_code == 200
    transaction = transfer_response.json()
    assert Decimal(str(transaction["amount"])) == Decimal("250.00")
    assert transaction["status"] == "completed"
    
    # Check Alice's balance (500 - 250 = 250)
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    assert Decimal(str(alice_wallet["balance"])) == Decimal("250.00")
    
    # Check Bob's balance (100 + 250 = 350)
    bob_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {bob_token}"}
    ).json()
    assert Decimal(str(bob_wallet["balance"])) == Decimal("350.00")


def test_transfer_decimal_precision(client, alice_token, bob_token):
    """
    Test transfer with precise decimal amounts.
    Verify: No rounding errors (Decimal precision test).
    """
    # Alice deposits 100.10
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 100.10}
    )
    
    # Alice transfers 50.55 to Bob
    client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 50.55
        }
    )
    
    # Check Alice's balance (100.10 - 50.55 = 49.55)
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    
    # This should be EXACTLY 49.55, not 49.54999999 (tests Decimal precision)
    assert Decimal(str(alice_wallet["balance"])) == Decimal("49.55")


# ============================================
# Test 6: Transfer Failure (Insufficient Balance)
# ============================================

def test_transfer_insufficient_balance(client, alice_token, bob_token):
    """
    Test transfer with insufficient balance.
    Verify: Returns 400 error and balance unchanged.
    """
    # Alice deposits 50.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 50.00}
    )
    
    # Alice tries to transfer 100.00 (more than she has)
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00
        }
    )
    
    assert response.status_code == 400
    assert "insufficient" in response.json()["detail"].lower()
    
    # Check Alice's balance is still 50.00
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    assert Decimal(str(alice_wallet["balance"])) == Decimal("50.00")


def test_transfer_to_nonexistent_user(client, alice_token):
    """
    Test transfer to non-existent user.
    Verify: Returns 404 error.
    """
    # Alice deposits money
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 100.00}
    )
    
    # Try to transfer to ghost user
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "ghostuser",
            "amount": 50.00
        }
    )
    
    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


def test_transfer_to_self(client, alice_token):
    """
    Test transfer to self.
    Verify: Returns 400 error.
    """
    # Alice deposits money
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 100.00}
    )
    
    # Try to transfer to herself
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "alice",
            "amount": 50.00
        }
    )
    
    assert response.status_code == 400
    assert "yourself" in response.json()["detail"].lower()


# ============================================
# Test 7: Idempotency (The Critical One!)
# ============================================

def test_idempotency_prevents_double_spending(client, alice_token, bob_token):
    """
    Test idempotency key prevents duplicate transfers.
    
    This is THE MOST CRITICAL TEST for a payment system!
    
    Scenario: Alice clicks "Send $100 to Bob" twice (or network retry)
    Expected: Money deducted only ONCE
    """
    # Alice deposits 500.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 500.00}
    )
    
    idempotency_key = "unique-transfer-12345"
    
    # First transfer request
    response1 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00,
            "idempotency_key": idempotency_key
        }
    )
    
    assert response1.status_code == 200
    transaction1 = response1.json()
    transaction1_id = transaction1["id"]
    
    # Second transfer request with SAME idempotency_key
    response2 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00,
            "idempotency_key": idempotency_key  # SAME KEY!
        }
    )
    
    assert response2.status_code == 200
    transaction2 = response2.json()
    transaction2_id = transaction2["id"]
    
    # CRITICAL: Should return the SAME transaction
    assert transaction1_id == transaction2_id
    
    # CRITICAL: Alice's balance should be 400 (500 - 100), NOT 300 (500 - 100 - 100)
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    assert Decimal(str(alice_wallet["balance"])) == Decimal("400.00")
    
    # CRITICAL: Bob's balance should be 100, NOT 200
    bob_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {bob_token}"}
    ).json()
    assert Decimal(str(bob_wallet["balance"])) == Decimal("100.00")


def test_idempotency_different_keys_create_separate_transactions(client, alice_token, bob_token):
    """
    Test that different idempotency keys create separate transactions.
    Verify: Each unique key results in a new transfer.
    """
    # Alice deposits 500.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 500.00}
    )
    
    # Transfer 1 with key "tx-001"
    response1 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00,
            "idempotency_key": "tx-001"
        }
    )
    
    # Transfer 2 with key "tx-002" (different key)
    response2 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00,
            "idempotency_key": "tx-002"
        }
    )
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    
    transaction1_id = response1.json()["id"]
    transaction2_id = response2.json()["id"]
    
    # Different transactions should have different IDs
    assert transaction1_id != transaction2_id
    
    # Alice's balance should be 300 (500 - 100 - 100)
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    assert Decimal(str(alice_wallet["balance"])) == Decimal("300.00")


def test_transfer_without_idempotency_key(client, alice_token, bob_token):
    """
    Test that transfers work without idempotency key (backward compatible).
    Verify: Multiple transfers without key execute normally.
    """
    # Alice deposits 500.00
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 500.00}
    )
    
    # Transfer 1 without idempotency_key
    response1 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00
        }
    )
    
    # Transfer 2 without idempotency_key
    response2 = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00
        }
    )
    
    assert response1.status_code == 200
    assert response2.status_code == 200
    
    # Both transfers should execute
    alice_wallet = client.get(
        "/wallet/me",
        headers={"Authorization": f"Bearer {alice_token}"}
    ).json()
    assert Decimal(str(alice_wallet["balance"])) == Decimal("300.00")


# ============================================
# Test 8: Transaction History
# ============================================

def test_transaction_history(client, alice_token, bob_token):
    """
    Test transaction history endpoint.
    Verify: Returns all sent and received transactions.
    """
    # Alice deposits and transfers to Bob
    client.post(
        "/wallet/deposit",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"amount": 500.00}
    )
    
    client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 100.00
        }
    )
    
    # Get Alice's transaction history
    response = client.get(
        "/wallet/history",
        headers={"Authorization": f"Bearer {alice_token}"}
    )
    
    assert response.status_code == 200
    transactions = response.json()
    assert len(transactions) >= 1
    assert transactions[0]["status"] == "completed"


# ============================================
# Test 9: Input Validation
# ============================================

def test_transfer_negative_amount(client, alice_token, bob_token):
    """
    Test transfer with negative amount.
    Verify: Returns 422 validation error.
    """
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": -50.00
        }
    )
    
    assert response.status_code == 422


def test_transfer_zero_amount(client, alice_token, bob_token):
    """
    Test transfer with zero amount.
    Verify: Returns 422 validation error.
    """
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "bob",
            "amount": 0.00
        }
    )
    
    assert response.status_code == 422


def test_transfer_empty_username(client, alice_token):
    """
    Test transfer with empty receiver username.
    Verify: Returns 422 validation error.
    """
    response = client.post(
        "/wallet/transfer",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "receiver_username": "",
            "amount": 100.00
        }
    )
    
    assert response.status_code == 422
