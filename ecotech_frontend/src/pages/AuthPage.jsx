import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo.jsx";
import { api, setSession } from "../services/api.jsx";

export default function AuthPage({ mode }) {
  const navigate = useNavigate();
  const isRegister = mode === "register";
  const [form, setForm] = useState({ name: "", email: "", password: "", confirmPassword: "", role: "user" });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event) => {
    event.preventDefault();
    setLoading(true);
    setMessage("");
    try {
      if (isRegister && form.password !== form.confirmPassword) {
        setMessage("Passwords do not match.");
        return;
      }
      const payload = isRegister
        ? { name: form.name, email: form.email, password: form.password }
        : { name: form.name, password: form.password, role: form.role };
      const response = await api.post(isRegister ? "/auth/register" : "/auth/login", payload);
      setSession(response.data);
      navigate(response.data.user.role === "admin" ? "/admin" : "/dashboard");
    } catch (error) {
      setMessage(error.response?.data?.error || error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <section className="split-image" aria-hidden="true" />

      <section className="auth-shell">
          <div className="auth-panel">
            <div className="mb-6 lg:hidden">
              <Logo />
            </div>
            <Link to="/" className="text-sm text-[var(--text-muted)] hover:text-[var(--text-primary)]">
              &lt; Back
            </Link>
            <h1 className="mt-4 text-2xl font-bold text-[var(--text-primary)]">
              {isRegister ? "Register To Eco Tech" : "Login To Eco Tech"}
            </h1>
            <form className="mt-6 space-y-4" onSubmit={submit}>
              <label className="profile-field">
                <span>Name or Email</span>
                <input
                  className="dark-input"
                  value={form.name}
                  onChange={(event) => setForm({ ...form, name: event.target.value })}
                  required
                />
              </label>
              {isRegister && (
                <label className="profile-field">
                  <span>Email</span>
                  <input
                    type="email"
                    className="dark-input"
                    value={form.email}
                    onChange={(event) => setForm({ ...form, email: event.target.value })}
                    required
                  />
                </label>
              )}
              <label className="profile-field">
                <span>Password</span>
                <input
                  type="password"
                  className="dark-input"
                  value={form.password}
                  onChange={(event) => setForm({ ...form, password: event.target.value })}
                  required
                />
              </label>
              {!isRegister && (
                <label className="profile-field">
                  <span>Role</span>
                  <select className="dark-select" value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value })}>
                    <option value="user">User</option>
                    <option value="admin">Admin</option>
                  </select>
                </label>
              )}
              {isRegister && (
                <label className="profile-field">
                  <span>Confirm Password</span>
                  <input
                    type="password"
                    className="dark-input"
                    value={form.confirmPassword}
                    onChange={(event) => setForm({ ...form, confirmPassword: event.target.value })}
                    required
                  />
                </label>
              )}
              {message && <p className="text-sm text-red-400">{message}</p>}
              <button type="submit" className="primary-button w-full" disabled={loading}>
                {loading ? "Please wait..." : isRegister ? "Register" : "Login"}
              </button>
            </form>
            <p className="mt-4 text-center text-sm text-[var(--text-muted)]">
              {isRegister ? "Already have an account?" : "Don't have an account?"}{" "}
              <Link to={isRegister ? "/login" : "/register"} className="text-[var(--green-500)] hover:underline">
                {isRegister ? "Login Here" : "Register Here"}
              </Link>
            </p>
          </div>
        </section>
      </main>
  );
}
