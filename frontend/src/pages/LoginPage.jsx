import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { AuthCard, Field, SubmitButton } from "./AuthForm.jsx";

export default function LoginPage() {
  const { login, user } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (user) return <Navigate to="/" replace />;

  return (
    <AuthCard title="Log in" error={error}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Email" id="email" type="email" required value={email}
          onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        <Field label="Password" id="password" type="password" required value={password}
          onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" />
        <SubmitButton busy={busy}>Log in</SubmitButton>
      </form>
      <p className="mt-4 text-center text-sm text-slate-600">
        New here?{" "}
        <Link to="/register" className="font-medium text-indigo-600 hover:underline">
          Create an account
        </Link>
      </p>
    </AuthCard>
  );
}
