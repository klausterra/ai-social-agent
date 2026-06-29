import { useEffect, useState } from "react";
import { api } from "../api";

export default function Dashboard() {
  const [stats, setStats] = useState<any>(null);
  const [triggering, setTriggering] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.stats().then(setStats).catch((e) => setMessage(String(e)));
  }, []);

  async function handleTrigger() {
    setTriggering(true);
    setMessage("");
    try {
      const res = await api.trigger();
      setMessage(`Post disparado (run #${res.run_id})`);
      setStats(await api.stats());
    } catch (e) {
      setMessage(String(e));
    } finally {
      setTriggering(false);
    }
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1>Dashboard</h1>
        <button type="button" disabled={triggering} onClick={handleTrigger}>
          {triggering ? "Gerando…" : "Gerar post agora"}
        </button>
      </header>
      {message && <p className="notice">{message}</p>}
      {stats && (
        <div className="grid">
          <div className="stat card"><span>Total</span><strong>{stats.total_posts}</strong></div>
          <div className="stat card"><span>Publicados</span><strong>{stats.published}</strong></div>
          <div className="stat card"><span>Falhas</span><strong>{stats.failed}</strong></div>
        </div>
      )}
      {stats?.last_post && (
        <section className="card">
          <h2>Última postagem</h2>
          <p><b>{stats.last_post.news_title}</b></p>
          <p className="muted">{stats.last_post.created_at} — {stats.last_post.status}</p>
          {stats.last_post.image_url && (
            <img src={stats.last_post.image_url} alt="" className="preview" />
          )}
        </section>
      )}
    </div>
  );
}
