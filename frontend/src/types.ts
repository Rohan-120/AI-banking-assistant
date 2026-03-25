export type AccountType = "SAVINGS" | "CURRENT" | "FIXED_DEPOSIT";

export interface User {
  id: number;
  full_name: string;
  email: string;
  phone_number: string | null;
  is_active: boolean;
  created_at: string;
}

export interface Account {
  id: number;
  account_number: string;
  account_type: AccountType;
  balance: number;
  currency: string;
  is_active: boolean;
  created_at: string;
}

export interface Transaction {
  id: number;
  user_id: number;
  account_id: number;
  account_number?: string | null;
  related_account_id?: number | null;
  related_account_number?: string | null;
  transaction_type: string;
  status: string;
  amount: number;
  description?: string | null;
  reference_id: string;
  is_flagged: boolean;
  flagged_reason?: string | null;
  created_at: string;
}

export interface LoanEligibility {
  eligible: boolean;
  message: string;
  requested_amount: number;
  max_eligible_amount: number;
  interest_rate?: number | null;
  estimated_monthly_installment?: number | null;
}

export interface LoanResult {
  id: number;
  user_id: number;
  account_id: number;
  account_number?: string | null;
  loan_type: string;
  amount: number;
  tenure_months: number;
  interest_rate?: number | null;
  monthly_installment?: number | null;
  status: string;
  purpose: string;
  eligibility_message: string;
  created_at: string;
}

export interface SourceSnippet {
  source: string;
  content_preview: string;
}

export interface AuthResponse {
  message: string;
  access_token: string;
  token_type: string;
  user: User;
  accounts: Account[];
}

export interface TransactionHistoryResponse {
  count: number;
  items: Transaction[];
}

export interface BalanceResponse {
  message: string;
  account: Account;
}

export interface OperationResponse {
  message: string;
  account: Account;
  transaction: Transaction;
}

export interface TransferResponse {
  message: string;
  debited_account: Account;
  credited_account_number: string;
  outgoing_transaction: Transaction;
  incoming_transaction: Transaction;
  alert?: string | null;
}

export interface LoanApplicationResponse {
  message: string;
  eligibility: LoanEligibility;
  loan: LoanResult;
}

export interface RagResponse {
  question: string;
  answer: string;
  sources: SourceSnippet[];
}

export interface VoiceResponse {
  transcribed_text: string;
  answer: string;
  sources: SourceSnippet[];
}

export interface SessionState {
  token: string;
  user: User;
  accounts: Account[];
}
