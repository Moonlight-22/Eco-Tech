export default function AuthScreen({ mode, form, loading, message, onBack, onModeChange, onSubmit, onFormChange }) {
  const isRegister = mode === "register";
  return (
    <main className="forest-auth-screen">
      <section className="auth-card-dark">
        <button className="back-button" onClick={onBack} aria-label="Back">&lt;</button>
        <h1>{isRegister ? "Register To Eco Tech" : "Login To Eco Tech"}</h1>
        <form onSubmit={onSubmit}>
          <label>Name<input placeholder="Name..." value={form.name} onChange={(event) => onFormChange({ ...form, name: event.target.value })} /></label>
          {isRegister && (
            <label>Email<input type="email" placeholder="Email..." value={form.email} onChange={(event) => onFormChange({ ...form, email: event.target.value })} /></label>
          )}
          <label>Password<input type="password" placeholder="Password..." value={form.password} onChange={(event) => onFormChange({ ...form, password: event.target.value })} /></label>
          {isRegister && (
            <label>Re-Password<input type="password" placeholder="Re-Password..." value={form.confirmPassword} onChange={(event) => onFormChange({ ...form, confirmPassword: event.target.value })} /></label>
          )}
          {message && <p className="notice error compact-error">{message}</p>}
          <button className="white-button" disabled={loading}>{loading ? "Please wait..." : isRegister ? "Register" : "Login"}</button>
        </form>

        <p className="auth-switch">
          {isRegister ? "Already have an account ?" : "If you don't have an account ?"}
          <button onClick={() => onModeChange(isRegister ? "login" : "register")}>{isRegister ? "Login Here" : "Register Here"}</button>
        </p>
      </section>
    </main>
  );
}
