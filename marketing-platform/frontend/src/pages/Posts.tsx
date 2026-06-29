import { useEffect, useState } from "react";
import { api, Post } from "../api";

export default function Posts() {
  const [posts, setPosts] = useState<Post[]>([]);
  const [selected, setSelected] = useState<Post | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.posts(100).then(setPosts).catch((e) => setError(String(e)));
  }, []);

  return (
    <div className="page">
      <header className="page-header">
        <h1>Postagens</h1>
      </header>
      {error && <p className="error">{error}</p>}
      <div className="split">
        <table className="table card">
          <thead>
            <tr>
              <th>ID</th>
              <th>Título</th>
              <th>Status</th>
              <th>Data</th>
            </tr>
          </thead>
          <tbody>
            {posts.map((p) => (
              <tr key={p.id} onClick={() => setSelected(p)} className={selected?.id === p.id ? "active" : ""}>
                <td>{p.id}</td>
                <td>{p.news_title || "—"}</td>
                <td><span className={`badge ${p.status}`}>{p.status}</span></td>
                <td>{new Date(p.created_at).toLocaleString("pt-BR")}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="card detail">
          {selected ? (
            <>
              <h2>#{selected.id}</h2>
              {selected.image_url && <img src={selected.image_url} alt="" className="preview" />}
              <h3>Instagram</h3>
              <pre>{selected.instagram_text}</pre>
              <p className="muted">ID: {selected.instagram_post_id || "—"}</p>
              <h3>LinkedIn</h3>
              <pre>{selected.linkedin_text}</pre>
              <p className="muted">ID: {selected.linkedin_post_id || "—"}</p>
              {selected.source_url && <a href={selected.source_url} target="_blank" rel="noreferrer">Fonte</a>}
              {selected.error && <p className="error">{selected.error}</p>}
            </>
          ) : (
            <p className="muted">Selecione uma postagem</p>
          )}
        </div>
      </div>
    </div>
  );
}
