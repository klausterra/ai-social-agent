import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";

export default function Settings() {
  const [config, setConfig] = useState<Record<string, string>>({});
  const [message, setMessage] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.config().then(setConfig).catch((e) => setMessage(String(e)));
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setMessage("");
    try {
      const updated = await api.updateConfig({
        schedule_cron: config.schedule_cron,
        instagram_account: config.instagram_account,
        instagram_account_id: config.instagram_account_id,
        public_image_base: config.public_image_base,
        enabled: config.enabled,
      });
      setConfig(updated);
      setMessage("Configuração salva.");
    } catch (err) {
      setMessage(String(err));
    } finally {
      setSaving(false);
    }
  }

  function setField(key: string, value: string) {
    setConfig((c) => ({ ...c, [key]: value }));
  }

  return (
    <div className="page">
      <header className="page-header"><h1>Configuração</h1></header>
      {message && <p className="notice">{message}</p>}
      <form className="card form" onSubmit={onSubmit}>
        <label>
          Cron (3x/dia padrão)
          <input value={config.schedule_cron || ""} onChange={(e) => setField("schedule_cron", e.target.value)} />
        </label>
        <label>
          Conta Instagram
          <input value={config.instagram_account || ""} onChange={(e) => setField("instagram_account", e.target.value)} />
        </label>
        <label>
          Instagram Account ID
          <input value={config.instagram_account_id || ""} onChange={(e) => setField("instagram_account_id", e.target.value)} />
        </label>
        <label>
          Base URL imagens
          <input value={config.public_image_base || ""} onChange={(e) => setField("public_image_base", e.target.value)} />
        </label>
        <label>
          Agente ativo
          <select value={config.enabled || "true"} onChange={(e) => setField("enabled", e.target.value)}>
            <option value="true">Sim</option>
            <option value="false">Não</option>
          </select>
        </label>
        <button type="submit" disabled={saving}>{saving ? "Salvando…" : "Salvar"}</button>
      </form>
      <section className="card">
        <h2>Firebase Auth</h2>
        <p className="muted">
          Adicione <code>marketing.hipercube.ia.br</code> em Firebase Console → Authentication →
          Authorized domains (mesmo projeto da Academy Hipercube).
        </p>
      </section>
    </div>
  );
}
