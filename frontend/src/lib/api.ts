import type {
  AuthResponse,
  BalanceResponse,
  LoanApplicationResponse,
  LoanEligibility,
  OperationResponse,
  RagResponse,
  TransactionHistoryResponse,
  TransferResponse,
  VoiceResponse
} from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

type HttpMethod = "GET" | "POST";

interface RequestOptions {
  method?: HttpMethod;
  token?: string;
  body?: BodyInit | null;
  isJson?: boolean;
}

function formatErrorDetail(detail: unknown): string {
  if (typeof detail === "string") {
    return detail;
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === "string") {
          return item;
        }
        if (item && typeof item === "object") {
          const record = item as { loc?: unknown[]; msg?: string; detail?: string };
          const path = Array.isArray(record.loc) ? record.loc.join(" -> ") : "";
          const message = record.msg ?? record.detail ?? "Validation error";
          return path ? `${path}: ${message}` : message;
        }
        return "Validation error";
      })
      .join(" | ");
  }

  if (detail && typeof detail === "object") {
    const record = detail as { message?: string; detail?: string };
    return record.message ?? record.detail ?? JSON.stringify(detail);
  }

  return "Request failed.";
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", token, body, isJson = true } = options;
  const headers = new Headers();
  if (isJson) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body
    });
  } catch {
    throw new Error(
      `Unable to reach the backend at ${API_BASE_URL}. Make sure FastAPI is running and CORS allows the frontend origin.`
    );
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Request failed." }));
    throw new Error(formatErrorDetail(payload.detail ?? payload));
  }

  return (await response.json()) as T;
}

export const api = {
  baseUrl: API_BASE_URL,

  register(payload: {
    full_name: string;
    email: string;
    phone_number?: string;
    password: string;
    account_type: string;
    initial_deposit: number;
  }) {
    return request<AuthResponse>("/register", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  },

  login(payload: { email: string; password: string }) {
    return request<AuthResponse>("/login", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  },

  getAccounts(token: string) {
    return request<BalanceResponse["account"][]>("/accounts", { token });
  },

  getBalance(token: string, accountId: number) {
    return request<BalanceResponse>(`/balance?account_id=${accountId}`, { token });
  },

  deposit(token: string, payload: { account_id: number; amount: number; description?: string }) {
    return request<OperationResponse>("/deposit", {
      method: "POST",
      token,
      body: JSON.stringify(payload)
    });
  },

  withdraw(token: string, payload: { account_id: number; amount: number; description?: string }) {
    return request<OperationResponse>("/withdraw", {
      method: "POST",
      token,
      body: JSON.stringify(payload)
    });
  },

  transfer(
    token: string,
    payload: { from_account_id: number; to_account_number: string; amount: number; description?: string }
  ) {
    return request<TransferResponse>("/transfer", {
      method: "POST",
      token,
      body: JSON.stringify(payload)
    });
  },

  getTransactions(token: string, accountId: number) {
    return request<TransactionHistoryResponse>(`/transactions?account_id=${accountId}&limit=30`, { token });
  },

  checkLoanEligibility(token: string, payload: { account_id: number; amount: number; tenure_months: number }) {
    return request<LoanEligibility>("/loan/eligibility", {
      method: "POST",
      token,
      body: JSON.stringify(payload)
    });
  },

  applyLoan(
    token: string,
    payload: {
      account_id: number;
      amount: number;
      tenure_months: number;
      loan_type: string;
      purpose: string;
    }
  ) {
    return request<LoanApplicationResponse>("/loan/apply", {
      method: "POST",
      token,
      body: JSON.stringify(payload)
    });
  },

  ask(question: string) {
    return request<RagResponse>("/ask", {
      method: "POST",
      body: JSON.stringify({ question })
    });
  },

  async voiceQuery(file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return request<VoiceResponse>("/voice-query", {
      method: "POST",
      body: formData,
      isJson: false
    });
  }
};
