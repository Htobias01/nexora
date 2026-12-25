"use client";

import { ArrowRight, LockKeyhole, Store } from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

type RegisterResponse = { access_token: string; tenant_id: string };

export function RegisterForm() {
  const router = useRouter();
  const [businessName, setBusinessName] = useState("");
  const [slug, setSlug] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const response = await fetch("/api/backend/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ business_name: businessName, slug, email, password }),
      });
      const body = (await response.json()) as RegisterResponse | { detail?: string };
      if (!response.ok || !("access_token" in body)) {
        throw new Error("detail" in body ? body.detail : "Não foi possível criar a conta.");
      }
      sessionStorage.setItem("nexora.access_token", body.access_token);
      sessionStorage.setItem("nexora.tenant_id", body.tenant_id);
      router.replace("/");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível criar a conta.");
    } finally {
      setPending(false);
    }
  }

  function updateBusinessName(value: string) {
    setBusinessName(value);
    setSlug(
      value
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/^-|-$/g, "")
        .slice(0, 80),
    );
  }

  return (
    <main className="login-page">
      <section className="login-story" aria-label="NEXORA">
        <a className="brand-lockup" href="/login" aria-label="NEXORA, página de acesso">
          <span className="brand-mark" aria-hidden="true">
            <span />
            <span />
            <i />
          </span>
          <span className="brand-name">NEXORA</span>
        </a>
        <div className="story-copy">
          <span className="eyebrow">SUA OPERAÇÃO, EM UM SÓ LUGAR</span>
          <h1>Comece a construir seu canal próprio.</h1>
          <p>Crie seu workspace para organizar catálogo, atendimento e pedidos.</p>
        </div>
        <div className="story-foot">
          <span className="story-foot-label">TECNOLOGIA PARA O SEU NEGÓCIO</span>
        </div>
      </section>
      <section className="login-panel">
        <div className="login-card register-card">
          <div className="mobile-brand brand-lockup" aria-hidden="true">
            <span className="brand-mark">
              <span />
              <span />
              <i />
            </span>
            <span className="brand-name">NEXORA</span>
          </div>
          <span className="eyebrow">NOVO WORKSPACE</span>
          <h2>Crie sua conta</h2>
          <p className="login-description">Você será o administrador do estabelecimento.</p>
          <form className="login-form" onSubmit={submit}>
            <label htmlFor="business-name">Nome do estabelecimento</label>
            <div className="field-wrap">
              <Store size={18} aria-hidden="true" />
              <input
                id="business-name"
                autoComplete="organization"
                maxLength={160}
                placeholder="Ex.: Café do Centro"
                value={businessName}
                onChange={(event) => updateBusinessName(event.target.value)}
                required
              />
            </div>
            <label htmlFor="slug">Identificador do workspace</label>
            <div className="field-wrap">
              <span className="slug-prefix">nexora/</span>
              <input
                id="slug"
                maxLength={80}
                pattern="[a-z0-9]+([a-z0-9-]*[a-z0-9])?"
                value={slug}
                onChange={(event) => setSlug(event.target.value)}
                required
              />
            </div>
            <label htmlFor="register-email">E-mail</label>
            <div className="field-wrap">
              <input
                id="register-email"
                type="email"
                autoComplete="email"
                placeholder="voce@estabelecimento.com.br"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>
            <label htmlFor="register-password">
              Senha <span>mínimo de 12 caracteres</span>
            </label>
            <div className="field-wrap">
              <LockKeyhole size={18} aria-hidden="true" />
              <input
                id="register-password"
                type="password"
                autoComplete="new-password"
                minLength={12}
                maxLength={256}
                placeholder="Crie uma senha segura"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
            </div>
            {error && (
              <p className="form-error" role="alert">
                {error}
              </p>
            )}
            <button className="primary-button login-submit" type="submit" disabled={pending}>
              {pending ? "Criando workspace…" : "Criar conta e continuar"}
              {!pending && <ArrowRight size={18} />}
            </button>
          </form>
          <p className="register-note">
            O cadastro público pode estar desativado pelo administrador da plataforma.
          </p>
          <p className="login-security">
            <LockKeyhole size={14} /> Conexão protegida · Seus dados são privados
          </p>
          <p className="auth-switch">
            Já tem uma conta? <a href="/login">Entrar</a>
          </p>
        </div>
        <footer className="login-footer">© 2026 NEXORA · Plataforma de operação comercial</footer>
      </section>
    </main>
  );
}
