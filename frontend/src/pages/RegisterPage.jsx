import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext.jsx";
import { AuthCard, Field, SubmitButton } from "./AuthForm.jsx";

export default function RegisterPage() {
  const { register, user } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    setBusy(true);
    try {
      await register(name.trim(), email, password);
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (user) return <Navigate to="/" replace />;

  return (
    <AuthCard title="Create your account" error={error}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label="Name" id="name" required value={name}
          onChange={(e) => setName(e.target.value)} autoComplete="name" />
        <Field label="Email" id="email" type="email" required value={email}
          onChange={(e) => setEmail(e.target.value)} autoComplete="email" />
        <Field label="Password" id="password" type="password" required value={password}
          onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" />
        <SubmitButton busy={busy}>Create account</SubmitButton>
      </form>
      <p className="mt-4 text-center text-sm text-slate-600">
        Already registered?{" "}
        <Link to="/login" className="font-medium text-indigo-600 hover:underline">
          Log in
        </Link>
      </p>
    </AuthCard>
  );
}
