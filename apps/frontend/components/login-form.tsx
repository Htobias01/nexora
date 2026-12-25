"use client";

import { ArrowRight, Eye, EyeOff, LockKeyhole, Store } from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

type LoginResponse = { access_token: string; token_type: "bearer" };

export function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const response = await fetch("/api/backend/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      const body = (await response.json()) as LoginResponse | { detail?: string };
      if (!response.ok || !("access_token" in body)) {
        throw new Error("detail" in body ? body.detail : "Não foi possível entrar.");
      }
      sessionStorage.setItem("nexora.access_token", body.access_token);
      router.replace("/");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível entrar.");
    } finally {
      setPending(false);
    }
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
          <span className="eyebrow">OPERAÇÃO COMERCIAL, CONECTADA</span>
          <h1>Seu atendimento. Seu canal. Seu negócio.</h1>
          <p>Conecte conversas, catálogo e pedidos em uma operação simples de acompanhar.</p>
        </div>
        <div className="story-foot">
          <span className="story-orbit orbit-one" />
          <span className="story-orbit orbit-two" />
          <span className="story-orbit orbit-three" />
          <span className="story-foot-label">AUTOMAÇÃO COMERCIAL INTELIGENTE</span>
        </div>
      </section>
      <section className="login-panel">
        <div className="login-card">
          <div className="mobile-brand brand-lockup" aria-hidden="true">
            <span className="brand-mark">
              <span />
              <span />
              <i />
            </span>
            <span className="brand-name">NEXORA</span>
          </div>
          <span className="eyebrow">BEM-VINDO DE VOLTA</span>
          <h2>Acesse sua operação</h2>
          <p className="login-description">Entre com as credenciais da sua conta.</p>
          <form className="login-form" onSubmit={submit}>
            <label htmlFor="email">E-mail</label>
            <div className="field-wrap">
              <Store size={18} aria-hidden="true" />
              <input
                id="email"
                type="email"
                autoComplete="username"
                placeholder="voce@estabelecimento.com.br"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                required
              />
            </div>
            <label htmlFor="password">Senha</label>
            <div className="field-wrap">
              <LockKeyhole size={18} aria-hidden="true" />
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="Digite sua senha"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
              <button
                className="password-toggle"
                type="button"
                onClick={() => setShowPassword((value) => !value)}
                aria-label={showPassword ? "Ocultar senha" : "Mostrar senha"}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {error && (
              <p className="form-error" role="alert">
                {error}
              </p>
            )}
            <button className="primary-button login-submit" type="submit" disabled={pending}>
              {pending ? "Entrando…" : "Entrar na plataforma"}
              {!pending && <ArrowRight size={18} />}
            </button>
          </form>
          <p className="login-security">
            <LockKeyhole size={14} /> Conexão protegida · Seus dados são privados
          </p>
          <p className="auth-switch">
            Novo por aqui? <a href="/register">Criar workspace</a>
          </p>
        </div>
        <footer className="login-footer">© 2026 NEXORA · Plataforma de operação comercial</footer>
      </section>
    </main>
  );
}
