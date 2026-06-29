import { useEffect, useState } from "react";
import { User } from "firebase/auth";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { firebaseConfigured } from "./firebase";
import { signInGoogle, signOutUser, subscribeAuth } from "./auth";
import Dashboard from "./pages/Dashboard";
import Posts from "./pages/Posts";
import Settings from "./pages/Settings";

function Login() {
  return (
    <div className="login">
      <div className="card login-card">
        <img src="/logo.svg" alt="Hipercube" className="logo" onError={(e) => (e.currentTarget.style.display = "none")} />
        <h1>Marketing Hipercube</h1>
        <p>Painel de postagens IA — Instagram & LinkedIn</p>
        {!firebaseConfigured ? (
          <p className="error">Configure VITE_FIREBASE_* no build.</p>
        ) : (
          <button type="button" onClick={() => signInGoogle()}>Entrar com Google</button>
        )}
      </div>
    </div>
  );
}

function Shell({ user, children }: { user: User; children: React.ReactNode }) {
  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">Hipercube Marketing</div>
        <nav>
          <a href="/">Dashboard</a>
          <a href="/posts">Postagens</a>
          <a href="/settings">Configuração</a>
        </nav>
        <div className="user">
          <span>{user.email}</span>
          <button type="button" className="link" onClick={() => signOutUser()}>Sair</button>
        </div>
      </aside>
      <main>{children}</main>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => subscribeAuth((u) => {
    setUser(u);
    setLoading(false);
  }), []);

  if (loading) return <div className="loading">Carregando…</div>;
  if (!user) return <Login />;

  return (
    <BrowserRouter>
      <Shell user={user}>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/posts" element={<Posts />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Shell>
    </BrowserRouter>
  );
}
