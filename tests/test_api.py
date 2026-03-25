from __future__ import annotations

from io import BytesIO


def auth_header(token: str) -> dict[str, str]:
  return {"Authorization": f"Bearer {token}"}


def register_user(client, email: str, opening_balance: int):
  response = client.post(
    "/register",
    json={
      "full_name": "Test User",
      "email": email,
      "phone_number": "9999999999",
      "password": "SecurePass123",
      "account_type": "SAVINGS",
      "initial_deposit": opening_balance
    }
  )
  assert response.status_code == 201, response.text
  return response.json()


def test_banking_flow_and_ai_endpoints(client, monkeypatch):
  from backend.services.rag_service import rag_service
  from backend.voice.speech_service import speech_to_text_service

  monkeypatch.setattr(
    rag_service,
    "ask",
    lambda question: (
      f"Grounded answer for: {question}",
      [{"source": "loan_policy.txt", "content_preview": "Loan rates start at 10.50 percent."}]
    )
  )
  monkeypatch.setattr(speech_to_text_service, "transcribe", lambda filename, audio_bytes: "What are banking policies?")

  primary = register_user(client, "primary@example.com", 120000)
  secondary = register_user(client, "secondary@example.com", 5000)

  token = primary["access_token"]
  account_id = primary["accounts"][0]["id"]
  destination_account = secondary["accounts"][0]["account_number"]

  login_response = client.post(
    "/login",
    json={"email": "primary@example.com", "password": "SecurePass123"}
  )
  assert login_response.status_code == 200

  accounts_response = client.get("/accounts", headers=auth_header(token))
  assert accounts_response.status_code == 200
  assert len(accounts_response.json()) == 1

  balance_response = client.get(f"/balance?account_id={account_id}", headers=auth_header(token))
  assert balance_response.status_code == 200
  assert balance_response.json()["account"]["account_number"] == primary["accounts"][0]["account_number"]

  deposit_response = client.post(
    "/deposit",
    headers=auth_header(token),
    json={"account_id": account_id, "amount": 5000, "description": "Salary credit"}
  )
  assert deposit_response.status_code == 200

  withdraw_response = client.post(
    "/withdraw",
    headers=auth_header(token),
    json={"account_id": account_id, "amount": 2000, "description": "ATM cash"}
  )
  assert withdraw_response.status_code == 200

  transfer_response = client.post(
    "/transfer",
    headers=auth_header(token),
    json={
      "from_account_id": account_id,
      "to_account_number": destination_account,
      "amount": 60000,
      "description": "Vendor payment"
    }
  )
  assert transfer_response.status_code == 200
  assert "alert" in transfer_response.json()

  transactions_response = client.get(
    f"/transactions?account_id={account_id}&limit=20",
    headers=auth_header(token)
  )
  assert transactions_response.status_code == 200
  assert transactions_response.json()["count"] >= 4

  eligibility_response = client.post(
    "/loan/eligibility",
    headers=auth_header(token),
    json={"account_id": account_id, "amount": 50000, "tenure_months": 24}
  )
  assert eligibility_response.status_code == 200
  assert eligibility_response.json()["eligible"] is True

  loan_response = client.post(
    "/loan/apply",
    headers=auth_header(token),
    json={
      "account_id": account_id,
      "amount": 50000,
      "tenure_months": 24,
      "loan_type": "Personal Loan",
      "purpose": "College fees"
    }
  )
  assert loan_response.status_code == 200
  assert loan_response.json()["loan"]["status"] == "APPROVED"

  rag_response = client.post("/ask", json={"question": "What is loan interest rate?"})
  assert rag_response.status_code == 200
  assert "Grounded answer" in rag_response.json()["answer"]

  voice_response = client.post(
    "/voice-query",
    files={"file": ("sample.wav", BytesIO(b"fake-bytes"), "audio/wav")}
  )
  assert voice_response.status_code == 200
  assert voice_response.json()["transcribed_text"] == "What are banking policies?"


def test_overdraft_prevention_creates_failed_transaction(client):
  registration = register_user(client, "overdraft@example.com", 1000)
  token = registration["access_token"]
  account_id = registration["accounts"][0]["id"]

  blocked_response = client.post(
    "/withdraw",
    headers=auth_header(token),
    json={"account_id": account_id, "amount": 5000, "description": "Should fail"}
  )
  assert blocked_response.status_code == 400
  assert "Overdrafts are not allowed" in blocked_response.text

  transactions_response = client.get(
    f"/transactions?account_id={account_id}&limit=10",
    headers=auth_header(token)
  )
  assert transactions_response.status_code == 200
  items = transactions_response.json()["items"]
  assert any(item["status"] == "FAILED" for item in items)
