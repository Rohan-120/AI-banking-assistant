import { FormEvent, useDeferredValue, useEffect, useMemo, useState, useTransition } from "react";
import { SectionCard } from "./components/SectionCard";
import { api } from "./lib/api";
import { isSpeechSupported, speakText } from "./lib/speech";
import { clearSession, loadSession, saveSession } from "./lib/storage";
import type {
  Account,
  AuthResponse,
  LoanApplicationResponse,
  LoanEligibility,
  RagResponse,
  SessionState,
  Transaction,
  VoiceResponse
} from "./types";

type AuthMode = "login" | "register";
type NoticeTone = "success" | "error" | "info";

interface Notice {
  tone: NoticeTone;
  message: string;
}

const defaultRegisterForm = {
  full_name: "Aarav Sharma",
  email: "aarav@example.com",
  phone_number: "9876543210",
  password: "SecurePass123",
  account_type: "SAVINGS",
  initial_deposit: 25000
};

const defaultLoginForm = {
  email: "aarav@example.com",
  password: "SecurePass123"
};

const defaultMoneyForm = {
  amount: 1000,
  description: ""
};

const defaultTransferForm = {
  to_account_number: "",
  amount: 500,
  description: "Peer transfer"
};

const defaultLoanForm = {
  amount: 100000,
  tenure_months: 24,
  loan_type: "Personal Loan",
  purpose: "Education and living expenses"
};

function toNumber(value: number | string | null | undefined): number {
  if (typeof value === "number") {
    return value;
  }
  if (typeof value === "string") {
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : 0;
  }
  return 0;
}

function formatCurrency(value: number | string | null | undefined): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2
  }).format(toNumber(value));
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short"
  }).format(new Date(value));
}

function formatAmountForSpeech(value: number | string | null | undefined): string {
  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: 2
  }).format(toNumber(value));
}

function maskAccount(accountNumber: string): string {
  return `${accountNumber.slice(0, 4)} **** ${accountNumber.slice(-4)}`;
}

function mergeAccount(accounts: Account[], updatedAccount: Account): Account[] {
  return accounts.map((account) => (account.id === updatedAccount.id ? updatedAccount : account));
}

function buildSession(response: AuthResponse): SessionState {
  return {
    token: response.access_token,
    user: response.user,
    accounts: response.accounts
  };
}

export default function App() {
  const storedSession = loadSession();
  const [session, setSession] = useState<SessionState | null>(storedSession);
  const [selectedAccountId, setSelectedAccountId] = useState<number | null>(
    storedSession?.accounts[0]?.id ?? null
  );
  const [authMode, setAuthMode] = useState<AuthMode>("register");
  const [registerForm, setRegisterForm] = useState(defaultRegisterForm);
  const [loginForm, setLoginForm] = useState(defaultLoginForm);
  const [depositForm, setDepositForm] = useState(defaultMoneyForm);
  const [withdrawForm, setWithdrawForm] = useState(defaultMoneyForm);
  const [transferForm, setTransferForm] = useState(defaultTransferForm);
  const [loanForm, setLoanForm] = useState(defaultLoanForm);
  const [ragQuestion, setRagQuestion] = useState("What is the loan interest rate?");
  const [voiceFile, setVoiceFile] = useState<File | null>(null);
  const [balanceAccount, setBalanceAccount] = useState<Account | null>(storedSession?.accounts[0] ?? null);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [loanEligibility, setLoanEligibility] = useState<LoanEligibility | null>(null);
  const [loanApplication, setLoanApplication] = useState<LoanApplicationResponse | null>(null);
  const [ragResult, setRagResult] = useState<RagResponse | null>(null);
  const [voiceResult, setVoiceResult] = useState<VoiceResponse | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [transactionFilter, setTransactionFilter] = useState("");
  const [activeAction, setActiveAction] = useState<string | null>(null);
  const [speechEnabled, setSpeechEnabled] = useState(true);
  const [isTransitionPending, startTransition] = useTransition();
  const speechSupported = useMemo(() => isSpeechSupported(), []);

  const deferredTransactionFilter = useDeferredValue(transactionFilter);

  useEffect(() => {
    if (session?.token && (selectedAccountId ?? 0) > 0) {
      void hydrateDashboard(session.token, selectedAccountId ?? undefined);
      return;
    }

    if (session?.token && session.accounts[0]) {
      const nextAccountId = session.accounts[0].id;
      setSelectedAccountId(nextAccountId);
      void hydrateDashboard(session.token, nextAccountId);
    }
  }, []);

  const filteredTransactions = useMemo(() => {
    const term = deferredTransactionFilter.trim().toLowerCase();
    if (!term) {
      return transactions;
    }
    return transactions.filter((transaction) => {
      const haystack = [
        transaction.transaction_type,
        transaction.status,
        transaction.description ?? "",
        transaction.reference_id,
        transaction.account_number ?? "",
        transaction.related_account_number ?? ""
      ]
        .join(" ")
        .toLowerCase();
      return haystack.includes(term);
    });
  }, [deferredTransactionFilter, transactions]);

  async function hydrateDashboard(token: string, preferredAccountId?: number) {
    setActiveAction("dashboard");
    try {
      const accounts = await api.getAccounts(token);
      const nextSelectedId = preferredAccountId ?? accounts[0]?.id ?? null;

      startTransition(() => {
        setSession((current) => {
          if (!current) {
            return current;
          }
          const nextSession = { ...current, accounts };
          saveSession(nextSession);
          return nextSession;
        });
        setSelectedAccountId(nextSelectedId);
      });

      if (nextSelectedId !== null) {
        const [balanceResponse, transactionsResponse] = await Promise.all([
          api.getBalance(token, nextSelectedId),
          api.getTransactions(token, nextSelectedId)
        ]);
        setBalanceAccount(balanceResponse.account);
        setTransactions(transactionsResponse.items);
      }
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function refreshSelectedAccount(token: string, accountId: number) {
    setActiveAction("refresh");
    try {
      const [balanceResponse, transactionsResponse] = await Promise.all([
        api.getBalance(token, accountId),
        api.getTransactions(token, accountId)
      ]);
      setBalanceAccount(balanceResponse.account);
      setTransactions(transactionsResponse.items);

      startTransition(() => {
        setSession((current) => {
          if (!current) {
            return current;
          }
          const nextSession = {
            ...current,
            accounts: mergeAccount(current.accounts, balanceResponse.account)
          };
          saveSession(nextSession);
          return nextSession;
        });
      });
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setActiveAction("auth");
    setNotice(null);
    try {
      const response =
        authMode === "register" ? await api.register(registerForm) : await api.login(loginForm);
      const nextSession = buildSession(response);

      startTransition(() => {
        setSession(nextSession);
        setSelectedAccountId(nextSession.accounts[0]?.id ?? null);
        saveSession(nextSession);
      });

      setNotice({ tone: "success", message: response.message });
      setLoanEligibility(null);
      setLoanApplication(null);
      await hydrateDashboard(nextSession.token, nextSession.accounts[0]?.id);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleAccountSwitch(accountId: number) {
    setSelectedAccountId(accountId);
    if (session?.token) {
      await refreshSelectedAccount(session.token, accountId);
    }
  }

  async function handleDeposit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session?.token || !selectedAccountId) {
      return;
    }
    setActiveAction("deposit");
    setNotice(null);
    try {
      const response = await api.deposit(session.token, {
        account_id: selectedAccountId,
        amount: depositForm.amount,
        description: depositForm.description
      });
      await afterAccountMutation(response.message, response.account);
      speakIfEnabled(
        `${formatAmountForSpeech(response.transaction.amount)} rupees received in account ending with ${response.account.account_number.slice(-4)}.`
      );
      setDepositForm(defaultMoneyForm);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleWithdraw(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session?.token || !selectedAccountId) {
      return;
    }
    setActiveAction("withdraw");
    setNotice(null);
    try {
      const response = await api.withdraw(session.token, {
        account_id: selectedAccountId,
        amount: withdrawForm.amount,
        description: withdrawForm.description
      });
      await afterAccountMutation(response.message, response.account);
      speakIfEnabled(
        `${formatAmountForSpeech(response.transaction.amount)} rupees withdrawn from account ending with ${response.account.account_number.slice(-4)}.`
      );
      setWithdrawForm(defaultMoneyForm);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleTransfer(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session?.token || !selectedAccountId) {
      return;
    }
    setActiveAction("transfer");
    setNotice(null);
    try {
      const response = await api.transfer(session.token, {
        from_account_id: selectedAccountId,
        to_account_number: transferForm.to_account_number,
        amount: transferForm.amount,
        description: transferForm.description
      });
      await afterAccountMutation(response.alert ?? response.message, response.debited_account);
      setTransferForm(defaultTransferForm);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleLoanEligibility(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session?.token || !selectedAccountId) {
      return;
    }
    setActiveAction("eligibility");
    setNotice(null);
    try {
      const response = await api.checkLoanEligibility(session.token, {
        account_id: selectedAccountId,
        amount: loanForm.amount,
        tenure_months: loanForm.tenure_months
      });
      setLoanEligibility(response);
      setNotice({ tone: response.eligible ? "success" : "info", message: response.message });
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleLoanApply() {
    if (!session?.token || !selectedAccountId) {
      return;
    }
    setActiveAction("loan");
    setNotice(null);
    try {
      const response = await api.applyLoan(session.token, {
        account_id: selectedAccountId,
        amount: loanForm.amount,
        tenure_months: loanForm.tenure_months,
        loan_type: loanForm.loan_type,
        purpose: loanForm.purpose
      });
      setLoanApplication(response);
      setLoanEligibility(response.eligibility);
      setNotice({ tone: response.eligibility.eligible ? "success" : "info", message: response.message });
      await hydrateDashboard(session.token, selectedAccountId);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleAskAssistant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setActiveAction("rag");
    setNotice(null);
    try {
      const response = await api.ask(ragQuestion);
      setRagResult(response);
      setNotice({ tone: "success", message: "Knowledge-base answer generated successfully." });
      speakIfEnabled(`Here is the banking help answer. ${response.answer}`);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function handleVoiceSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!voiceFile) {
      setNotice({ tone: "info", message: "Choose a WAV, AIFF, AIF, or FLAC file first." });
      return;
    }
    setActiveAction("voice");
    setNotice(null);
    try {
      const response = await api.voiceQuery(voiceFile);
      setVoiceResult(response);
      setNotice({ tone: "success", message: "Voice query processed successfully." });
      speakIfEnabled(`Here is the spoken answer. ${response.answer}`);
    } catch (error) {
      handleError(error);
    } finally {
      setActiveAction(null);
    }
  }

  async function afterAccountMutation(message: string, updatedAccount: Account) {
    setNotice({ tone: "success", message });
    setBalanceAccount(updatedAccount);
    if (session) {
      const nextSession = {
        ...session,
        accounts: mergeAccount(session.accounts, updatedAccount)
      };
      startTransition(() => {
        setSession(nextSession);
        saveSession(nextSession);
      });
      await refreshSelectedAccount(nextSession.token, updatedAccount.id);
    }
  }

  function handleLogout() {
    clearSession();
    setSession(null);
    setSelectedAccountId(null);
    setBalanceAccount(null);
    setTransactions([]);
    setLoanEligibility(null);
    setLoanApplication(null);
    setRagResult(null);
    setVoiceResult(null);
    setNotice({ tone: "info", message: "Session cleared from this browser." });
  }

  function handleError(error: unknown) {
    const message = error instanceof Error ? error.message : "Something went wrong.";
    setNotice({ tone: "error", message });
  }

  function speakIfEnabled(text: string) {
    if (!speechEnabled || !speechSupported) {
      return;
    }
    speakText(text);
  }

  const currentAccount =
    session?.accounts.find((account) => account.id === selectedAccountId) ?? balanceAccount ?? null;
  const totalBalance = session?.accounts.reduce((sum, account) => sum + toNumber(account.balance), 0) ?? 0;

  return (
    <div className="app-shell">
      <div className="hero-glow hero-glow--left" />
      <div className="hero-glow hero-glow--right" />
      <header className="hero">
        <div className="hero__copy">
          <p className="hero__eyebrow">AI-Powered Banking Assistant</p>
          <h1>Banking operations, policy intelligence, and voice search in one modern dashboard.</h1>
          <p className="hero__lead">
            This frontend connects directly to the FastAPI backend for JWT auth, account workflows,
            loan checks, RAG-based policy answers, and voice-to-text banking support.
          </p>
          <div className="hero__chips">
            <span>FastAPI + MySQL</span>
            <span>JWT + bcrypt</span>
            <span>LangChain RAG</span>
            <span>Voice Query</span>
          </div>
        </div>
        <aside className="auth-panel">
          <div className="auth-panel__tabs">
            <button className={authMode === "register" ? "is-active" : ""} onClick={() => setAuthMode("register")} type="button">
              Register
            </button>
            <button className={authMode === "login" ? "is-active" : ""} onClick={() => setAuthMode("login")} type="button">
              Login
            </button>
          </div>
          <form className="auth-panel__form" onSubmit={handleAuth}>
            {authMode === "register" ? (
              <>
                <label>
                  Full Name
                  <input value={registerForm.full_name} onChange={(event) => setRegisterForm((current) => ({ ...current, full_name: event.target.value }))} required />
                </label>
                <label>
                  Email
                  <input type="email" value={registerForm.email} onChange={(event) => setRegisterForm((current) => ({ ...current, email: event.target.value }))} required />
                </label>
                <label>
                  Phone Number
                  <input value={registerForm.phone_number} onChange={(event) => setRegisterForm((current) => ({ ...current, phone_number: event.target.value }))} />
                </label>
                <div className="form-grid form-grid--compact">
                  <label>
                    Password
                    <input type="password" value={registerForm.password} onChange={(event) => setRegisterForm((current) => ({ ...current, password: event.target.value }))} required />
                  </label>
                  <label>
                    Account Type
                    <select value={registerForm.account_type} onChange={(event) => setRegisterForm((current) => ({ ...current, account_type: event.target.value }))}>
                      <option value="SAVINGS">Savings</option>
                      <option value="CURRENT">Current</option>
                      <option value="FIXED_DEPOSIT">Fixed Deposit</option>
                    </select>
                  </label>
                </div>
                <label>
                  Opening Deposit
                  <input type="number" min="0" value={registerForm.initial_deposit} onChange={(event) => setRegisterForm((current) => ({ ...current, initial_deposit: Number(event.target.value) }))} />
                </label>
              </>
            ) : (
              <>
                <label>
                  Email
                  <input type="email" value={loginForm.email} onChange={(event) => setLoginForm((current) => ({ ...current, email: event.target.value }))} required />
                </label>
                <label>
                  Password
                  <input type="password" value={loginForm.password} onChange={(event) => setLoginForm((current) => ({ ...current, password: event.target.value }))} required />
                </label>
              </>
            )}
            <button className="button button--primary" type="submit" disabled={activeAction === "auth"}>
              {activeAction === "auth" ? "Working..." : authMode === "register" ? "Create account" : "Sign in"}
            </button>
          </form>
        </aside>
      </header>

      {notice ? <div className={`notice notice--${notice.tone}`}>{notice.message}</div> : null}

      <main className="dashboard">
        <section className="stats-grid">
          <article className="stat-card">
            <span>Total Portfolio</span>
            <strong>{formatCurrency(totalBalance)}</strong>
            <small>Across all linked accounts</small>
          </article>
          <article className="stat-card">
            <span>Selected Account</span>
            <strong>{currentAccount ? formatCurrency(currentAccount.balance) : "Not selected"}</strong>
            <small>{currentAccount ? currentAccount.account_type : "Authenticate to continue"}</small>
          </article>
          <article className="stat-card">
            <span>Transactions Loaded</span>
            <strong>{transactions.length}</strong>
            <small>{deferredTransactionFilter ? `${filteredTransactions.length} after filter` : "Latest activity feed"}</small>
          </article>
          <article className="stat-card">
            <span>Project Status</span>
            <strong>{session ? "Live session" : "Awaiting login"}</strong>
            <small>{isTransitionPending ? "Refreshing UI state..." : "Frontend connected to API base URL"}</small>
          </article>
        </section>

        <section className="panel-grid panel-grid--wide">
          <SectionCard
            eyebrow="Customer Session"
            title={session ? `Welcome, ${session.user.full_name}` : "Authenticate to unlock the dashboard"}
            description={
              session
                ? `${session.user.email} is signed in. Switch accounts, run transactions, and query the banking knowledge base.`
                : "Use the sample register or login form on the right. A JWT token is stored in local storage after successful authentication."
            }
            action={
              <div className="inline-actions">
                <button
                  className="button button--ghost"
                  type="button"
                  onClick={() => setSpeechEnabled((current) => !current)}
                  disabled={!speechSupported}
                >
                  {speechSupported ? (speechEnabled ? "Voice On" : "Voice Off") : "Speech Unsupported"}
                </button>
                {session ? (
                  <button className="button button--ghost" type="button" onClick={handleLogout}>
                    Logout
                  </button>
                ) : (
                  <span className="status-pill">Swagger + React ready</span>
                )}
              </div>
            }
          >
            {session ? (
              <div className="accounts-strip">
                {session.accounts.map((account) => (
                  <button key={account.id} className={`account-chip ${account.id === selectedAccountId ? "is-selected" : ""}`} onClick={() => void handleAccountSwitch(account.id)} type="button">
                    <span>{account.account_type}</span>
                    <strong>{maskAccount(account.account_number)}</strong>
                    <small>{formatCurrency(account.balance)}</small>
                  </button>
                ))}
              </div>
            ) : (
              <p className="muted-copy">
                The dashboard becomes interactive after login. The backend already exposes Swagger docs at
                <code> /docs</code>, and this frontend sits on top as the presentation layer.
              </p>
            )}
          </SectionCard>
        </section>

        <section className="panel-grid">
          <SectionCard
            eyebrow="Banking Actions"
            title="Deposits and withdrawals"
            description="Run money movement operations with server-side validation. Fixed deposit accounts are blocked automatically."
          >
            <div className="action-grid">
              <form onSubmit={handleDeposit} className="mini-form">
                <h3>Deposit</h3>
                <label>
                  Amount
                  <input
                    type="number"
                    min="1"
                    value={depositForm.amount}
                    onChange={(event) =>
                      setDepositForm((current) => ({ ...current, amount: Number(event.target.value) }))
                    }
                  />
                </label>
                <label>
                  Description
                  <input
                    value={depositForm.description}
                    onChange={(event) =>
                      setDepositForm((current) => ({ ...current, description: event.target.value }))
                    }
                  />
                </label>
                <button className="button" type="submit" disabled={!session || activeAction === "deposit"}>
                  {activeAction === "deposit" ? "Depositing..." : "Deposit funds"}
                </button>
              </form>

              <form onSubmit={handleWithdraw} className="mini-form">
                <h3>Withdraw</h3>
                <label>
                  Amount
                  <input
                    type="number"
                    min="1"
                    value={withdrawForm.amount}
                    onChange={(event) =>
                      setWithdrawForm((current) => ({ ...current, amount: Number(event.target.value) }))
                    }
                  />
                </label>
                <label>
                  Description
                  <input
                    value={withdrawForm.description}
                    onChange={(event) =>
                      setWithdrawForm((current) => ({ ...current, description: event.target.value }))
                    }
                  />
                </label>
                <button className="button" type="submit" disabled={!session || activeAction === "withdraw"}>
                  {activeAction === "withdraw" ? "Withdrawing..." : "Withdraw funds"}
                </button>
              </form>
            </div>
          </SectionCard>

          <SectionCard
            eyebrow="Transfers"
            title="Peer transfer and fraud alerts"
            description="Transfers update both accounts, preserve audit logs, and raise a large-transfer alert above the configured threshold."
          >
            <form onSubmit={handleTransfer} className="mini-form">
              <label>
                Destination Account Number
                <input
                  value={transferForm.to_account_number}
                  onChange={(event) =>
                    setTransferForm((current) => ({ ...current, to_account_number: event.target.value }))
                  }
                />
              </label>
              <div className="form-grid form-grid--compact">
                <label>
                  Amount
                  <input
                    type="number"
                    min="1"
                    value={transferForm.amount}
                    onChange={(event) =>
                      setTransferForm((current) => ({ ...current, amount: Number(event.target.value) }))
                    }
                  />
                </label>
                <label>
                  Description
                  <input
                    value={transferForm.description}
                    onChange={(event) =>
                      setTransferForm((current) => ({ ...current, description: event.target.value }))
                    }
                  />
                </label>
              </div>
              <button className="button button--primary" type="submit" disabled={!session || activeAction === "transfer"}>
                {activeAction === "transfer" ? "Transferring..." : "Transfer now"}
              </button>
            </form>
          </SectionCard>
        </section>

        <section className="panel-grid">
          <SectionCard
            eyebrow="Loans"
            title="Eligibility checks and loan application"
            description="The UI reflects the backend rules for minimum balance, account type, and amount-based rate calculation."
          >
            <form onSubmit={handleLoanEligibility} className="mini-form">
              <div className="form-grid">
                <label>
                  Requested Amount
                  <input
                    type="number"
                    min="10000"
                    value={loanForm.amount}
                    onChange={(event) =>
                      setLoanForm((current) => ({ ...current, amount: Number(event.target.value) }))
                    }
                  />
                </label>
                <label>
                  Tenure (Months)
                  <input
                    type="number"
                    min="6"
                    max="84"
                    value={loanForm.tenure_months}
                    onChange={(event) =>
                      setLoanForm((current) => ({ ...current, tenure_months: Number(event.target.value) }))
                    }
                  />
                </label>
                <label>
                  Loan Type
                  <input
                    value={loanForm.loan_type}
                    onChange={(event) =>
                      setLoanForm((current) => ({ ...current, loan_type: event.target.value }))
                    }
                  />
                </label>
                <label>
                  Purpose
                  <input
                    value={loanForm.purpose}
                    onChange={(event) =>
                      setLoanForm((current) => ({ ...current, purpose: event.target.value }))
                    }
                  />
                </label>
              </div>
              <div className="inline-actions">
                <button className="button" type="submit" disabled={!session || activeAction === "eligibility"}>
                  {activeAction === "eligibility" ? "Checking..." : "Check eligibility"}
                </button>
                <button
                  className="button button--primary"
                  type="button"
                  disabled={!session || activeAction === "loan"}
                  onClick={() => void handleLoanApply()}
                >
                  {activeAction === "loan" ? "Applying..." : "Apply for loan"}
                </button>
              </div>
            </form>

            {loanEligibility ? (
              <div className="result-box">
                <h3>{loanEligibility.eligible ? "Eligible" : "Not eligible"}</h3>
                <p>{loanEligibility.message}</p>
                <dl className="definition-grid">
                  <div>
                    <dt>Requested</dt>
                    <dd>{formatCurrency(loanEligibility.requested_amount)}</dd>
                  </div>
                  <div>
                    <dt>Max Eligible</dt>
                    <dd>{formatCurrency(loanEligibility.max_eligible_amount)}</dd>
                  </div>
                  <div>
                    <dt>Interest Rate</dt>
                    <dd>{loanEligibility.interest_rate ? `${loanEligibility.interest_rate}%` : "N/A"}</dd>
                  </div>
                  <div>
                    <dt>Estimated EMI</dt>
                    <dd>
                      {loanEligibility.estimated_monthly_installment
                        ? formatCurrency(loanEligibility.estimated_monthly_installment)
                        : "N/A"}
                    </dd>
                  </div>
                </dl>
              </div>
            ) : null}

            {loanApplication ? (
              <div className="result-box result-box--accent">
                <h3>Latest application</h3>
                <p>{loanApplication.loan.eligibility_message}</p>
                <p>
                  <strong>Status:</strong> {loanApplication.loan.status}
                </p>
              </div>
            ) : null}
          </SectionCard>

          <SectionCard
            eyebrow="Knowledge Assistant"
            title="RAG-based banking help"
            description="Questions are answered from indexed banking documents only, with source snippets returned by the backend."
          >
            <form onSubmit={handleAskAssistant} className="mini-form">
              <label>
                Ask a banking policy question
                <textarea rows={5} value={ragQuestion} onChange={(event) => setRagQuestion(event.target.value)} />
              </label>
              <button className="button button--primary" type="submit" disabled={activeAction === "rag"}>
                {activeAction === "rag" ? "Searching..." : "Ask assistant"}
              </button>
            </form>

            {ragResult ? (
              <div className="result-box">
                <h3>Answer</h3>
                <p>{ragResult.answer}</p>
                <div className="source-list">
                  {ragResult.sources.map((source) => (
                    <article className="source-card" key={`${source.source}-${source.content_preview}`}>
                      <strong>{source.source}</strong>
                      <p>{source.content_preview}</p>
                    </article>
                  ))}
                </div>
              </div>
            ) : null}
          </SectionCard>
        </section>

        <section className="panel-grid">
          <SectionCard
            eyebrow="Voice Query"
            title="Speech to text meets RAG"
            description="Upload a supported audio file and the backend will transcribe it before sending the text into the banking document assistant."
          >
            <form onSubmit={handleVoiceSubmit} className="mini-form">
              <label className="file-picker">
                <span>{voiceFile ? voiceFile.name : "Choose WAV, AIFF, AIF, or FLAC file"}</span>
                <input
                  type="file"
                  accept=".wav,.aiff,.aif,.flac,audio/wav,audio/x-wav,audio/flac,audio/aiff"
                  onChange={(event) => setVoiceFile(event.target.files?.[0] ?? null)}
                />
              </label>
              <button className="button" type="submit" disabled={activeAction === "voice"}>
                {activeAction === "voice" ? "Processing..." : "Send voice query"}
              </button>
            </form>

            {voiceResult ? (
              <div className="result-box">
                <h3>Voice Result</h3>
                <p>
                  <strong>Transcript:</strong> {voiceResult.transcribed_text}
                </p>
                <p>
                  <strong>Answer:</strong> {voiceResult.answer}
                </p>
              </div>
            ) : null}
          </SectionCard>

          <SectionCard
            eyebrow="Audit Trail"
            title="Recent transaction history"
            description="Server-side transaction logs are surfaced here with reference IDs, statuses, and flagged transfer indicators."
            action={
              session && selectedAccountId ? (
                <button
                  className="button button--ghost"
                  type="button"
                  onClick={() => void refreshSelectedAccount(session.token, selectedAccountId)}
                >
                  Refresh
                </button>
              ) : null
            }
          >
            <div className="toolbar">
              <input
                placeholder="Filter by type, status, reference, or account"
                value={transactionFilter}
                onChange={(event) => setTransactionFilter(event.target.value)}
              />
              <span className="status-pill status-pill--soft">
                {currentAccount ? maskAccount(currentAccount.account_number) : "No account selected"}
              </span>
            </div>

            <div className="transaction-list">
              {filteredTransactions.length ? (
                filteredTransactions.map((transaction) => (
                  <article className="transaction-row" key={transaction.id}>
                    <div>
                      <strong>{transaction.transaction_type.replace(/_/g, " ")}</strong>
                      <p>{transaction.description ?? "No description provided"}</p>
                    </div>
                    <div>
                      <strong>{formatCurrency(transaction.amount)}</strong>
                      <p>{transaction.status}</p>
                    </div>
                    <div>
                      <strong>{transaction.reference_id}</strong>
                      <p>{formatDate(transaction.created_at)}</p>
                    </div>
                    <div>
                      {transaction.is_flagged ? (
                        <span className="status-pill status-pill--danger">Flagged</span>
                      ) : (
                        <span className="status-pill status-pill--soft">Normal</span>
                      )}
                    </div>
                  </article>
                ))
              ) : (
                <p className="muted-copy">
                  {session
                    ? "No transactions match the current filter."
                    : "Authenticate first to load transaction history."}
                </p>
              )}
            </div>
          </SectionCard>
        </section>
      </main>
    </div>
  );
}
