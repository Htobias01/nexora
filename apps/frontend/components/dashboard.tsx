"use client";

import {
  Activity,
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  Bell,
  Check,
  ChevronDown,
  CircleHelp,
  ClipboardList,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  MoreHorizontal,
  Package2,
  Plus,
  RefreshCw,
  Search,
  Send,
  Settings2,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  X,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  api,
  type Conversation,
  type ConversationSummary,
  money,
  type Order,
  type Product,
  type Tenant,
  type UserProfile,
} from "./api";

type Section = "overview" | "orders" | "catalog" | "inbox";

const sectionLabels: Record<Section, string> = {
  overview: "Visão geral",
  orders: "Pedidos",
  catalog: "Cardápio",
  inbox: "Atendimentos",
};

function shortDate(value: string) {
  return new Intl.DateTimeFormat("pt-BR", { dateStyle: "short", timeStyle: "short" }).format(
    new Date(value),
  );
}

export function Dashboard() {
  const router = useRouter();
  const [token, setToken] = useState("");
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [tenant, setTenant] = useState<Tenant | null>(null);
  const [section, setSection] = useState<Section>("overview");
  const [products, setProducts] = useState<Product[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [selectedConversation, setSelectedConversation] = useState<Conversation | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [showProductForm, setShowProductForm] = useState(false);
  const [showOrderForm, setShowOrderForm] = useState(false);
  const [showConversationForm, setShowConversationForm] = useState(false);
  const [mobileNav, setMobileNav] = useState(false);
  const [notice, setNotice] = useState("");
  const [messageText, setMessageText] = useState("");
  const [sendingMessage, setSendingMessage] = useState(false);

  const loadTenantData = useCallback(async (accessToken: string, currentTenant: Tenant) => {
    const base = `/tenants/${currentTenant.id}`;
    const [catalog, orderList, inbox] = await Promise.all([
      api<Product[]>(`${base}/products?limit=100`, accessToken),
      api<Order[]>(`${base}/orders?limit=100`, accessToken),
      api<ConversationSummary[]>(`${base}/conversations?limit=100`, accessToken),
    ]);
    setProducts(catalog);
    setOrders(orderList);
    setConversations(inbox);
  }, []);

  const refresh = useCallback(async () => {
    if (!token || !tenant) return;
    setRefreshing(true);
    setError("");
    try {
      await loadTenantData(token, tenant);
    } catch (reason) {
      if (reason instanceof ApiError && reason.status === 401) {
        sessionStorage.removeItem("nexora.access_token");
        router.replace("/login");
      } else {
        setError(reason instanceof Error ? reason.message : "Não foi possível atualizar os dados.");
      }
    } finally {
      setRefreshing(false);
      setLoading(false);
    }
  }, [loadTenantData, router, tenant, token]);

  useEffect(() => {
    const savedToken = sessionStorage.getItem("nexora.access_token");
    if (!savedToken) {
      router.replace("/login");
      return;
    }
    const accessToken = savedToken;
    setToken(savedToken);
    let cancelled = false;
    async function bootstrap() {
      try {
        const me = await api<UserProfile>("/auth/me", accessToken);
        if (cancelled) return;
        setProfile(me);
        if (me.tenants.length === 0) {
          setError("Sua conta ainda não está vinculada a um estabelecimento.");
          setLoading(false);
          return;
        }
        const savedTenant = sessionStorage.getItem("nexora.tenant_id");
        const currentTenant = me.tenants.find((item) => item.id === savedTenant) ?? me.tenants[0];
        if (!currentTenant) throw new Error("Nenhum estabelecimento disponível para esta conta.");
        setTenant(currentTenant);
        sessionStorage.setItem("nexora.tenant_id", currentTenant.id);
        const base = `/tenants/${currentTenant.id}`;
        const [catalog, orderList, inbox] = await Promise.all([
          api<Product[]>(`${base}/products?limit=100`, accessToken),
          api<Order[]>(`${base}/orders?limit=100`, accessToken),
          api<ConversationSummary[]>(`${base}/conversations?limit=100`, accessToken),
        ]);
        if (cancelled) return;
        setProducts(catalog);
        setOrders(orderList);
        setConversations(inbox);
      } catch (reason) {
        if (reason instanceof ApiError && reason.status === 401) {
          sessionStorage.removeItem("nexora.access_token");
          router.replace("/login");
        } else if (!cancelled) {
          setError(reason instanceof Error ? reason.message : "A API não respondeu.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void bootstrap();
    return () => {
      cancelled = true;
    };
  }, [router]);

  const filteredProducts = useMemo(() => {
    const term = search.trim().toLocaleLowerCase("pt-BR");
    return term
      ? products.filter((product) => product.name.toLocaleLowerCase("pt-BR").includes(term))
      : products;
  }, [products, search]);

  const filteredOrders = useMemo(() => {
    const term = search.trim().toLocaleLowerCase("pt-BR");
    return term
      ? orders.filter(
          (order) => order.id.toLowerCase().includes(term) || order.status.includes(term),
        )
      : orders;
  }, [orders, search]);

  const activeConversations = conversations.filter(
    (conversation) => conversation.status === "active",
  );
  const canManageProducts = tenant?.role === "admin" || tenant?.role === "manager";
  const canCreateOrders =
    canManageProducts || tenant?.role === "attendant" || tenant?.role === "order_operator";
  const canRecordMessages = canManageProducts || tenant?.role === "attendant";
  const availableProducts = products.filter((product) => product.available);

  function logout() {
    sessionStorage.removeItem("nexora.access_token");
    sessionStorage.removeItem("nexora.tenant_id");
    router.replace("/login");
  }

  function selectTenant(id: string) {
    const selected = profile?.tenants.find((item) => item.id === id);
    if (!selected) return;
    setTenant(selected);
    sessionStorage.setItem("nexora.tenant_id", selected.id);
    setLoading(true);
    setSearch("");
    void loadTenantData(token, selected)
      .catch((reason: unknown) =>
        setError(reason instanceof Error ? reason.message : "Falha ao carregar estabelecimento."),
      )
      .finally(() => setLoading(false));
  }

  async function openConversation(item: ConversationSummary) {
    if (!tenant || !token) return;
    setSelectedConversation(null);
    try {
      const detail = await api<Conversation>(
        `/tenants/${tenant.id}/conversations/${item.id}`,
        token,
      );
      setSelectedConversation(detail);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível abrir a conversa.");
    }
  }

  async function appendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedConversation || !tenant || !token || !messageText.trim()) return;
    setSendingMessage(true);
    try {
      await api(`/tenants/${tenant.id}/conversations/${selectedConversation.id}/messages`, token, {
        method: "POST",
        body: JSON.stringify({
          body: messageText.trim(),
          provider_message_id: `panel-${crypto.randomUUID()}`,
        }),
      });
      setMessageText("");
      await openConversation({ ...selectedConversation });
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível salvar a mensagem.");
    } finally {
      setSendingMessage(false);
    }
  }

  const nav = (
    <>
      <div className="sidebar-brand">
        <span className="brand-mark" aria-hidden="true">
          <span />
          <span />
          <i />
        </span>
        <span className="brand-name">NEXORA</span>
        <span className="brand-caption">COMMERCE</span>
      </div>
      <div className="sidebar-workspace">
        <span className="workspace-avatar">{tenant?.name.slice(0, 1).toUpperCase() ?? "N"}</span>
        <span className="workspace-copy">
          <strong>{tenant?.name ?? "Carregando"}</strong>
          <small>Workspace comercial</small>
        </span>
        <ChevronDown size={15} />
      </div>
      <div className="nav-label">WORKSPACE</div>
      <nav className="main-nav" aria-label="Navegação principal">
        <NavItem
          active={section === "overview"}
          label="Visão geral"
          icon={<LayoutDashboard size={18} />}
          onClick={() => setSection("overview")}
        />
        <NavItem
          active={section === "orders"}
          label="Pedidos"
          icon={<ClipboardList size={18} />}
          count={orders.length || undefined}
          onClick={() => setSection("orders")}
        />
        <NavItem
          active={section === "catalog"}
          label="Cardápio"
          icon={<Package2 size={18} />}
          onClick={() => setSection("catalog")}
        />
        <NavItem
          active={section === "inbox"}
          label="Atendimentos"
          icon={<MessageSquareText size={18} />}
          count={activeConversations.length || undefined}
          onClick={() => setSection("inbox")}
        />
      </nav>
      <div className="nav-label nav-label-lower">CONFIGURAÇÃO</div>
      <nav className="main-nav" aria-label="Configurações">
        <NavItem label="Automações" icon={<Sparkles size={18} />} disabled />
        <NavItem label="Integrações" icon={<Activity size={18} />} disabled />
        <NavItem label="Configurações" icon={<Settings2 size={18} />} disabled />
      </nav>
      <div className="sidebar-bottom">
        <button
          className="support-link"
          type="button"
          onClick={() => setNotice("Central de ajuda estará disponível em uma próxima etapa.")}
        >
          <CircleHelp size={17} /> Ajuda e suporte
        </button>
        <div className="sidebar-user">
          <span className="user-avatar">{profile?.email.slice(0, 1).toUpperCase() ?? "U"}</span>
          <span className="workspace-copy">
            <strong>{profile?.email ?? "Usuário"}</strong>
            <small>{tenant?.role ?? ""}</small>
          </span>
          <button
            className="icon-button user-menu"
            type="button"
            onClick={logout}
            aria-label="Sair"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </>
  );

  return (
    <div className="app-frame min-h-screen">
      <aside className={`sidebar ${mobileNav ? "sidebar-open" : ""}`}>{nav}</aside>
      {mobileNav && (
        <button
          type="button"
          className="mobile-scrim"
          aria-label="Fechar navegação"
          onClick={() => setMobileNav(false)}
        />
      )}
      <main className="main-area">
        <header className="topbar">
          <button
            className="icon-button mobile-menu-button"
            type="button"
            onClick={() => setMobileNav(true)}
            aria-label="Abrir navegação"
          >
            <Menu size={19} />
          </button>
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-separator">/</span>
            <strong>{sectionLabels[section]}</strong>
          </div>
          <div className="topbar-actions">
            {profile && profile.tenants.length > 1 && (
              <label className="tenant-picker-label">
                <span className="sr-only">Estabelecimento</span>
                <select
                  value={tenant?.id ?? ""}
                  onChange={(event) => selectTenant(event.target.value)}
                >
                  {profile.tenants.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <span className="environment-pill">
              <span /> Ambiente local
            </span>
            <button
              className="icon-button notification-button"
              type="button"
              aria-label="Notificações"
              onClick={() => setNotice("Você está em dia. Não há notificações pendentes.")}
            >
              <Bell size={18} />
              <i />
            </button>
            <span className="topbar-divider" />
            <button className="avatar-button" type="button" onClick={logout} title="Sair">
              {profile?.email.slice(0, 1).toUpperCase() ?? "U"}
            </button>
          </div>
        </header>

        <div className="page-content">
          <section className="page-heading">
            <div>
              <div className="eyebrow">OPERAÇÃO COMERCIAL</div>
              <h1>{sectionLabels[section]}</h1>
              <p>{headingDescription(section)}</p>
            </div>
            <div className="heading-actions">
              <button
                className="secondary-button"
                type="button"
                onClick={() => void refresh()}
                disabled={refreshing || loading}
              >
                <RefreshCw size={15} className={refreshing ? "spin" : ""} /> Atualizar
              </button>
              {section === "catalog" && canManageProducts && (
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => setShowProductForm(true)}
                >
                  <Plus size={16} /> Novo produto
                </button>
              )}
              {section === "orders" && canCreateOrders && (
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => setShowOrderForm(true)}
                  disabled={!availableProducts.length}
                >
                  <Plus size={16} /> Novo pedido
                </button>
              )}
              {section === "inbox" && canRecordMessages && (
                <button
                  className="primary-button"
                  type="button"
                  onClick={() => setShowConversationForm(true)}
                >
                  <Plus size={16} /> Nova simulação
                </button>
              )}
            </div>
          </section>

          {error && (
            <div className="alert alert-error" role="alert">
              <span>{error}</span>
              <button
                type="button"
                className="icon-button"
                onClick={() => setError("")}
                aria-label="Fechar aviso"
              >
                <X size={16} />
              </button>
            </div>
          )}
          {notice && (
            <div className="alert alert-info" role="status">
              <span>{notice}</span>
              <button
                type="button"
                className="icon-button"
                onClick={() => setNotice("")}
                aria-label="Fechar aviso"
              >
                <X size={16} />
              </button>
            </div>
          )}

          {loading ? (
            <DashboardSkeleton />
          ) : (
            <>
              {section === "overview" && (
                <Overview
                  orders={orders}
                  products={products}
                  conversations={conversations}
                  onOpenConversation={openConversation}
                  onSelect={setSection}
                />
              )}
              {section === "orders" && (
                <OrdersSection orders={filteredOrders} search={search} onSearch={setSearch} />
              )}
              {section === "catalog" && (
                <CatalogSection
                  products={filteredProducts}
                  search={search}
                  onSearch={setSearch}
                  canAdd={canManageProducts}
                  onAdd={() => setShowProductForm(true)}
                />
              )}
              {section === "inbox" && (
                <InboxSection conversations={conversations} onOpen={openConversation} />
              )}
            </>
          )}

          <footer className="page-footer">
            <span>Dados sincronizados com o backend NEXORA</span>
            <span>
              <ShieldCheck size={14} /> Acesso protegido
            </span>
          </footer>
        </div>
      </main>

      {showProductForm && tenant && token && canManageProducts && (
        <ProductDialog
          token={token}
          tenant={tenant}
          onClose={() => setShowProductForm(false)}
          onCreated={(product) => {
            setProducts((current) =>
              [...current, product].sort((a, b) => a.name.localeCompare(b.name, "pt-BR")),
            );
            setShowProductForm(false);
            setNotice("Produto cadastrado no catálogo.");
          }}
        />
      )}
      {showOrderForm && tenant && token && canCreateOrders && (
        <OrderDialog
          token={token}
          tenant={tenant}
          products={availableProducts}
          onClose={() => setShowOrderForm(false)}
          onCreated={(order) => {
            setOrders((current) => [order, ...current].slice(0, 100));
            setShowOrderForm(false);
            setNotice("Pedido registrado no sistema.");
          }}
        />
      )}
      {showConversationForm && tenant && token && canRecordMessages && (
        <ConversationStartDialog
          token={token}
          tenant={tenant}
          onClose={() => setShowConversationForm(false)}
          onCreated={(conversation) => {
            setConversations((current) => [
              conversation,
              ...current.filter((item) => item.id !== conversation.id),
            ]);
            setShowConversationForm(false);
            setSelectedConversation(conversation);
            setNotice("Sessão do simulador pronta para receber mensagens.");
          }}
        />
      )}
      {selectedConversation && (
        <ConversationDrawer
          conversation={selectedConversation}
          message={messageText}
          sending={sendingMessage}
          canRecordMessages={canRecordMessages}
          onMessageChange={setMessageText}
          onSend={appendMessage}
          onClose={() => setSelectedConversation(null)}
        />
      )}
    </div>
  );
}

function headingDescription(section: Section) {
  switch (section) {
    case "overview":
      return "Acompanhe os dados reais do seu estabelecimento.";
    case "orders":
      return "Consulte os pedidos registrados no sistema.";
    case "catalog":
      return "Gerencie os produtos disponíveis para atendimento.";
    case "inbox":
      return "Retome conversas e acompanhe o estado de cada sessão.";
  }
}

function NavItem({
  active,
  label,
  icon,
  count,
  disabled,
  onClick,
}: {
  active?: boolean;
  label: string;
  icon: React.ReactNode;
  count?: number;
  disabled?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      className={`nav-item ${active ? "nav-item-active" : ""}`}
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-current={active ? "page" : undefined}
      title={disabled ? `${label} · etapa futura` : undefined}
    >
      {icon}
      <span>{label}</span>
      {count !== undefined && <small>{count}</small>}
    </button>
  );
}

function Overview({
  orders,
  products,
  conversations,
  onOpenConversation,
  onSelect,
}: {
  orders: Order[];
  products: Product[];
  conversations: ConversationSummary[];
  onOpenConversation: (item: ConversationSummary) => void;
  onSelect: (section: Section) => void;
}) {
  const active = conversations.filter((item) => item.status === "active").length;
  const human = conversations.filter((item) => item.human_mode).length;
  const totalListed = orders.reduce((sum, order) => sum + Number(order.total), 0);
  const maxTotal = Math.max(1, ...orders.slice(0, 6).map((order) => Number(order.total)));
  const chartOrders = [...orders].slice(0, 6).reverse();
  return (
    <>
      <div className="metric-grid">
        <MetricCard
          label="Pedidos registrados"
          value={String(orders.length)}
          detail="Até 100 pedidos mais recentes"
          icon={<ShoppingBag size={18} />}
          tone="teal"
          trend={<ArrowUpRight size={15} />}
        />
        <MetricCard
          label="Volume listado"
          value={money(totalListed)}
          detail="Soma nominal dos pedidos carregados"
          icon={<Activity size={18} />}
          tone="blue"
          trend={<ArrowUpRight size={15} />}
        />
        <MetricCard
          label="Produtos disponíveis"
          value={String(products.filter((item) => item.available).length)}
          detail={`${products.length} produtos no catálogo`}
          icon={<Package2 size={18} />}
          tone="violet"
          trend={<ArrowRight size={15} />}
        />
        <MetricCard
          label="Atendimentos ativos"
          value={String(active)}
          detail={`${human} em modo humano`}
          icon={<MessageSquareText size={18} />}
          tone="amber"
          trend={<ArrowDownRight size={15} />}
        />
      </div>

      <div className="overview-grid">
        <section className="panel performance-panel">
          <div className="panel-heading">
            <div>
              <h2>Pedidos recentes</h2>
              <p>Valores dos últimos pedidos registrados</p>
            </div>
            <button className="text-button" type="button" onClick={() => onSelect("orders")}>
              Ver pedidos <ArrowRight size={15} />
            </button>
          </div>
          {chartOrders.length === 0 ? (
            <EmptyState
              icon={<ShoppingBag size={21} />}
              title="Nenhum pedido registrado"
              text="Os pedidos do estabelecimento aparecerão aqui quando forem criados."
            />
          ) : (
            <div className="order-chart" role="img" aria-label="Valores dos pedidos recentes">
              {chartOrders.map((order) => {
                const height = Math.max(14, (Number(order.total) / maxTotal) * 100);
                return (
                  <div
                    className="chart-column"
                    key={order.id}
                    title={`${order.id.slice(0, 8)} · ${money(order.total)}`}
                  >
                    <span className="chart-value">{money(order.total)}</span>
                    <div className="chart-track">
                      <i style={{ height: `${height}%` }} />
                    </div>
                    <span className="chart-label">{order.id.slice(0, 5)}</span>
                  </div>
                );
              })}
            </div>
          )}
          <div className="chart-legend">
            <span>
              <i /> Valor nominal por pedido
            </span>
            <span>Sem ajuste por estado financeiro</span>
          </div>
        </section>

        <section className="panel inbox-preview-panel">
          <div className="panel-heading">
            <div>
              <h2>Atendimentos recentes</h2>
              <p>Sessões persistidas no backend</p>
            </div>
            <button
              className="icon-button"
              type="button"
              onClick={() => onSelect("inbox")}
              aria-label="Abrir atendimentos"
            >
              <MoreHorizontal size={19} />
            </button>
          </div>
          {conversations.length === 0 ? (
            <EmptyState
              icon={<MessageSquareText size={21} />}
              title="Caixa de entrada vazia"
              text="Conversas abertas pelo simulador ou canal integrado serão listadas aqui."
            />
          ) : (
            <div className="conversation-list compact-list">
              {conversations.slice(0, 4).map((conversation) => (
                <ConversationRow
                  key={conversation.id}
                  conversation={conversation}
                  onClick={() => onOpenConversation(conversation)}
                />
              ))}
            </div>
          )}
          <button className="inbox-link" type="button" onClick={() => onSelect("inbox")}>
            Abrir caixa de entrada <ArrowRight size={15} />
          </button>
        </section>
      </div>

      <section className="panel recent-orders-panel">
        <div className="panel-heading">
          <div>
            <h2>Pedidos recentes</h2>
            <p>Atualizado a partir do banco de dados</p>
          </div>
          <button className="text-button" type="button" onClick={() => onSelect("orders")}>
            Ver todos <ArrowRight size={15} />
          </button>
        </div>
        {orders.length === 0 ? (
          <EmptyState
            icon={<ClipboardList size={21} />}
            title="Seu histórico começa aqui"
            text="Quando o primeiro pedido for registrado, você poderá acompanhar o andamento nesta lista."
          />
        ) : (
          <OrdersTable orders={orders.slice(0, 5)} />
        )}
      </section>
    </>
  );
}

function MetricCard({
  label,
  value,
  detail,
  icon,
  tone,
  trend,
}: {
  label: string;
  value: string;
  detail: string;
  icon: React.ReactNode;
  tone: string;
  trend: React.ReactNode;
}) {
  return (
    <article className="metric-card">
      <div className={`metric-icon metric-${tone}`}>{icon}</div>
      <span className="metric-trend">{trend}</span>
      <p>{label}</p>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}

function OrdersSection({
  orders,
  search,
  onSearch,
}: {
  orders: Order[];
  search: string;
  onSearch: (value: string) => void;
}) {
  return (
    <section className="panel data-panel">
      <div className="panel-heading">
        <div>
          <h2>Todos os pedidos carregados</h2>
          <p>O backend retorna os 100 pedidos mais recentes.</p>
        </div>
        <SearchBox value={search} onChange={onSearch} placeholder="Buscar por ID ou estado" />
      </div>
      {orders.length ? (
        <OrdersTable orders={orders} />
      ) : (
        <EmptyState
          icon={<ClipboardList size={21} />}
          title="Nenhum pedido encontrado"
          text={
            search
              ? "Tente outro termo de busca."
              : "Ainda não há pedidos para este estabelecimento."
          }
        />
      )}
    </section>
  );
}

function OrdersTable({ orders }: { orders: Order[] }) {
  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            <th>Pedido</th>
            <th>Itens</th>
            <th>Estado operacional</th>
            <th>Data</th>
            <th className="align-right">Total</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.id}>
              <td>
                <span className="order-code">#{order.id.slice(0, 8).toUpperCase()}</span>
                <small>
                  {order.lines.length} linha{order.lines.length === 1 ? "" : "s"}
                </small>
              </td>
              <td className="item-summary">
                {order.lines.map((line) => `${line.quantity}× ${line.product_name}`).join(", ")}
              </td>
              <td>
                <StatusBadge status={order.status} />
              </td>
              <td className="muted-cell">
                {new Intl.DateTimeFormat("pt-BR", {
                  day: "2-digit",
                  month: "short",
                  hour: "2-digit",
                  minute: "2-digit",
                }).format(new Date(order.created_at))}
              </td>
              <td className="align-right amount-cell">{money(order.total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CatalogSection({
  products,
  search,
  onSearch,
  canAdd,
  onAdd,
}: {
  products: Product[];
  search: string;
  onSearch: (value: string) => void;
  canAdd: boolean;
  onAdd: () => void;
}) {
  return (
    <section className="panel data-panel">
      <div className="panel-heading">
        <div>
          <h2>Produtos do estabelecimento</h2>
          <p>Preços e disponibilidade registrados no catálogo.</p>
        </div>
        <div className="panel-controls">
          <SearchBox value={search} onChange={onSearch} placeholder="Buscar produto" />
          {canAdd && (
            <button className="primary-button" type="button" onClick={onAdd}>
              <Plus size={16} /> Novo produto
            </button>
          )}
        </div>
      </div>
      {products.length ? (
        <div className="table-scroll">
          <table className="data-table">
            <thead>
              <tr>
                <th>Produto</th>
                <th>Descrição</th>
                <th>Disponibilidade</th>
                <th className="align-right">Preço</th>
              </tr>
            </thead>
            <tbody>
              {products.map((product) => (
                <tr key={product.id}>
                  <td>
                    <span className="product-name">
                      <span className="product-symbol">
                        <Package2 size={17} />
                      </span>
                      {product.name}
                    </span>
                  </td>
                  <td className="item-summary">{product.description || "Sem descrição"}</td>
                  <td>
                    <span
                      className={`availability ${product.available ? "availability-on" : "availability-off"}`}
                    >
                      <i />
                      {product.available ? "Disponível" : "Indisponível"}
                    </span>
                  </td>
                  <td className="align-right amount-cell">{money(product.price)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState
          icon={<Package2 size={21} />}
          title="Catálogo ainda vazio"
          text={
            search
              ? "Nenhum produto corresponde à busca."
              : "Cadastre produtos para começar a receber pedidos."
          }
          action={
            canAdd ? (
              <button className="primary-button" type="button" onClick={onAdd}>
                <Plus size={16} /> Cadastrar produto
              </button>
            ) : undefined
          }
        />
      )}
    </section>
  );
}

function InboxSection({
  conversations,
  onOpen,
}: {
  conversations: ConversationSummary[];
  onOpen: (item: ConversationSummary) => void;
}) {
  const [filter, setFilter] = useState<"all" | "human" | "bot">("all");
  const visible = conversations.filter(
    (item) => filter === "all" || (filter === "human" ? item.human_mode : !item.human_mode),
  );
  return (
    <section className="panel data-panel">
      <div className="panel-heading inbox-heading">
        <div>
          <h2>Caixa de entrada</h2>
          <p>{conversations.length} conversas carregadas do backend.</p>
        </div>
        <fieldset className="segmented-tabs">
          <legend className="sr-only">Filtrar conversas</legend>
          <button
            className={filter === "all" ? "segment-active" : ""}
            type="button"
            onClick={() => setFilter("all")}
          >
            Todas
          </button>
          <button
            className={filter === "human" ? "segment-active" : ""}
            type="button"
            onClick={() => setFilter("human")}
          >
            Atendimento humano
          </button>
          <button
            className={filter === "bot" ? "segment-active" : ""}
            type="button"
            onClick={() => setFilter("bot")}
          >
            Automação
          </button>
        </fieldset>
      </div>
      {visible.length ? (
        <div className="conversation-list">
          {visible.map((conversation) => (
            <ConversationRow
              key={conversation.id}
              conversation={conversation}
              onClick={() => onOpen(conversation)}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={<MessageSquareText size={21} />}
          title="Nenhuma conversa neste filtro"
          text="As sessões aparecerão aqui quando forem iniciadas."
        />
      )}
    </section>
  );
}

function ConversationRow({
  conversation,
  onClick,
}: {
  conversation: ConversationSummary;
  onClick: () => void;
}) {
  return (
    <button className="conversation-row" type="button" onClick={onClick}>
      <span className="conversation-avatar">
        {conversation.consumer_ref.slice(0, 1).toUpperCase()}
      </span>
      <span className="conversation-copy">
        <strong>{conversation.consumer_ref}</strong>
        <small>
          {conversation.channel} · {conversation.state.replaceAll("_", " ")}
        </small>
      </span>
      <span className={`mode-chip ${conversation.human_mode ? "mode-human" : "mode-auto"}`}>
        {conversation.human_mode ? "Humano" : "Automação"}
      </span>
      <span className="conversation-time">
        {new Intl.DateTimeFormat("pt-BR", {
          day: "2-digit",
          month: "short",
          hour: "2-digit",
          minute: "2-digit",
        }).format(new Date(conversation.last_activity_at))}
      </span>
      <ArrowRight size={15} className="conversation-arrow" />
    </button>
  );
}

function StatusBadge({ status }: { status: string }) {
  const labels: Record<string, string> = {
    draft: "Rascunho",
    awaiting_confirmation: "Aguardando confirmação",
    awaiting_payment: "Aguardando pagamento",
    confirmed: "Confirmado",
    preparing: "Em preparo",
    ready: "Pronto",
    out_for_delivery: "Em entrega",
    delivered: "Entregue",
    completed: "Concluído",
    cancelled: "Cancelado",
  };
  return (
    <span className={`status-badge status-${status}`}>
      <i />
      {labels[status] ?? status.replaceAll("_", " ")}
    </span>
  );
}

function EmptyState({
  icon,
  title,
  text,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  text: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="empty-state">
      <span className="empty-icon">{icon}</span>
      <strong>{title}</strong>
      <p>{text}</p>
      {action}
    </div>
  );
}

function SearchBox({
  value,
  onChange,
  placeholder,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
}) {
  return (
    <label className="search-box">
      <Search size={16} />
      <input
        aria-label={placeholder}
        placeholder={placeholder}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </label>
  );
}

function DashboardSkeleton() {
  return (
    <div className="dashboard-skeleton" role="status" aria-label="Carregando dados">
      <div className="skeleton-metrics">
        {[1, 2, 3, 4].map((item) => (
          <span key={item} />
        ))}
      </div>
      <div className="skeleton-panels">
        <span />
        <span />
      </div>
      <span className="skeleton-table" />
    </div>
  );
}

function ProductDialog({
  token,
  tenant,
  onClose,
  onCreated,
}: {
  token: string;
  tenant: Tenant;
  onClose: () => void;
  onCreated: (product: Product) => void;
}) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [price, setPrice] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const product = await api<Product>(`/tenants/${tenant.id}/products`, token, {
        method: "POST",
        body: JSON.stringify({
          name,
          description: description || null,
          price: Number(price).toFixed(2),
          available: true,
        }),
      });
      onCreated(product);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível cadastrar o produto.");
    } finally {
      setPending(false);
    }
  }
  return (
    <div className="dialog-backdrop">
      <section
        className="product-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="product-dialog-title"
      >
        <div className="dialog-heading">
          <div>
            <span className="eyebrow">CATÁLOGO</span>
            <h2 id="product-dialog-title">Novo produto</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Fechar">
            <X size={18} />
          </button>
        </div>
        <form onSubmit={submit}>
          <label htmlFor="product-name">Nome do produto</label>
          <input
            id="product-name"
            className="form-input"
            maxLength={160}
            value={name}
            onChange={(event) => setName(event.target.value)}
            required
          />
          <label htmlFor="product-description">
            Descrição <span>opcional</span>
          </label>
          <textarea
            id="product-description"
            className="form-input form-textarea"
            maxLength={1000}
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            rows={3}
          />
          <label htmlFor="product-price">Preço (R$)</label>
          <input
            id="product-price"
            className="form-input"
            inputMode="decimal"
            type="number"
            min="0"
            step="0.01"
            value={price}
            onChange={(event) => setPrice(event.target.value)}
            required
          />
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <div className="dialog-actions">
            <button className="secondary-button" type="button" onClick={onClose}>
              Cancelar
            </button>
            <button className="primary-button" type="submit" disabled={pending}>
              {pending ? "Salvando…" : "Salvar produto"}
              <Check size={16} />
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function ConversationStartDialog({
  token,
  tenant,
  onClose,
  onCreated,
}: {
  token: string;
  tenant: Tenant;
  onClose: () => void;
  onCreated: (conversation: Conversation) => void;
}) {
  const [consumerRef, setConsumerRef] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      const conversation = await api<Conversation>(`/tenants/${tenant.id}/conversations`, token, {
        method: "POST",
        body: JSON.stringify({ channel: "simulator", consumer_ref: consumerRef.trim() }),
      });
      onCreated(conversation);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível iniciar a simulação.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="dialog-backdrop">
      <section
        className="product-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="conversation-start-title"
      >
        <div className="dialog-heading">
          <div>
            <span className="eyebrow">SIMULADOR LOCAL</span>
            <h2 id="conversation-start-title">Nova conversa</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Fechar">
            <X size={18} />
          </button>
        </div>
        <form onSubmit={submit}>
          <label htmlFor="consumer-ref">Referência do consumidor</label>
          <input
            id="consumer-ref"
            className="form-input"
            minLength={1}
            maxLength={160}
            value={consumerRef}
            onChange={(event) => setConsumerRef(event.target.value)}
            placeholder="Ex.: cliente-teste-01"
            required
          />
          <small className="form-help">
            Cria uma sessão local. Nenhuma mensagem é enviada a um canal externo.
          </small>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <div className="dialog-actions">
            <button className="secondary-button" type="button" onClick={onClose}>
              Cancelar
            </button>
            <button className="primary-button" type="submit" disabled={pending || !consumerRef.trim()}>
              {pending ? "Iniciando…" : "Iniciar conversa"}
              <ArrowRight size={16} />
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function OrderDialog({
  token,
  tenant,
  products,
  onClose,
  onCreated,
}: {
  token: string;
  tenant: Tenant;
  products: Product[];
  onClose: () => void;
  onCreated: (order: Order) => void;
}) {
  const [quantities, setQuantities] = useState<Record<string, number>>({});
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const lines = products.flatMap((product) => {
    const quantity = quantities[product.id] ?? 0;
    return quantity > 0 ? [{ product, quantity }] : [];
  });
  const totalCents = lines.reduce(
    (sum, line) => sum + Math.round(Number(line.product.price) * 100) * line.quantity,
    0,
  );

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!lines.length) return;
    setPending(true);
    setError("");
    try {
      const order = await api<Order>(`/tenants/${tenant.id}/orders`, token, {
        method: "POST",
        headers: { "Idempotency-Key": crypto.randomUUID() },
        body: JSON.stringify({
          lines: lines.map(({ product, quantity }) => ({ product_id: product.id, quantity })),
        }),
      });
      onCreated(order);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Não foi possível registrar o pedido.");
    } finally {
      setPending(false);
    }
  }

  return (
    <div className="dialog-backdrop">
      <section
        className="product-dialog order-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="order-dialog-title"
      >
        <div className="dialog-heading">
          <div>
            <span className="eyebrow">OPERAÇÃO</span>
            <h2 id="order-dialog-title">Novo pedido</h2>
          </div>
          <button className="icon-button" type="button" onClick={onClose} aria-label="Fechar">
            <X size={18} />
          </button>
        </div>
        <form onSubmit={submit}>
          <div className="order-line-list">
            {products.map((product) => (
              <label className="order-line-option" key={product.id}>
                <span>
                  <strong>{product.name}</strong>
                  <small>{money(product.price)}</small>
                </span>
                <input
                  aria-label={`Quantidade de ${product.name}`}
                  type="number"
                  min="0"
                  max="1000"
                  step="1"
                  value={quantities[product.id] ?? 0}
                  onChange={(event) => {
                    const value = Math.max(0, Math.min(1000, Number(event.target.value) || 0));
                    setQuantities((current) => ({ ...current, [product.id]: value }));
                  }}
                />
              </label>
            ))}
          </div>
          <div className="order-total-row">
            <span>{lines.reduce((sum, line) => sum + line.quantity, 0)} itens</span>
            <strong>{money(totalCents / 100)}</strong>
          </div>
          {error && (
            <p className="form-error" role="alert">
              {error}
            </p>
          )}
          <div className="dialog-actions">
            <button className="secondary-button" type="button" onClick={onClose}>
              Cancelar
            </button>
            <button className="primary-button" type="submit" disabled={pending || !lines.length}>
              {pending ? "Registrando…" : "Registrar pedido"}
              <Check size={16} />
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}

function ConversationDrawer({
  conversation,
  message,
  sending,
  canRecordMessages,
  onMessageChange,
  onSend,
  onClose,
}: {
  conversation: Conversation;
  message: string;
  sending: boolean;
  canRecordMessages: boolean;
  onMessageChange: (value: string) => void;
  onSend: (event: FormEvent<HTMLFormElement>) => void;
  onClose: () => void;
}) {
  return (
    <div className="drawer-backdrop">
      <aside
        className="conversation-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="conversation-title"
      >
        <header className="drawer-header">
          <div className="drawer-person">
            <span className="conversation-avatar">
              {conversation.consumer_ref.slice(0, 1).toUpperCase()}
            </span>
            <span>
              <strong id="conversation-title">{conversation.consumer_ref}</strong>
              <small>
                {conversation.channel} · {conversation.state.replaceAll("_", " ")}
              </small>
            </span>
          </div>
          <button
            className="icon-button"
            type="button"
            onClick={onClose}
            aria-label="Fechar conversa"
          >
            <X size={18} />
          </button>
        </header>
        <div className="drawer-context">
          <span className="mode-chip mode-auto">
            {conversation.human_mode ? "Atendimento humano" : "Automação"}
          </span>
          <span>Versão {conversation.version}</span>
          {conversation.cart && <span>{money(conversation.cart.subtotal)} no carrinho</span>}
        </div>
        <div className="message-thread">
          {conversation.messages.length ? (
            conversation.messages.map((item) => (
              <div className={`message-bubble message-${item.direction}`} key={item.id}>
                <p>{item.body}</p>
                <small>{shortDate(item.created_at)}</small>
              </div>
            ))
          ) : (
            <EmptyState
              icon={<MessageSquareText size={20} />}
              title="Sem mensagens"
              text="A conversa ainda não tem mensagens registradas."
            />
          )}
        </div>
        {canRecordMessages ? (
          <form className="message-composer" onSubmit={onSend}>
            <label htmlFor="sim-message">Registrar mensagem simulada</label>
            <div>
              <input
                id="sim-message"
                value={message}
                onChange={(event) => onMessageChange(event.target.value)}
                placeholder="Escreva uma mensagem…"
                maxLength={4096}
              />
              <button
                className="primary-button"
                type="submit"
                disabled={sending || !message.trim()}
                aria-label="Enviar mensagem"
              >
                <Send size={16} />
              </button>
            </div>
            <small>Este registro usa o backend local; não envia mensagem ao WhatsApp.</small>
          </form>
        ) : (
          <p className="message-readonly">Seu perfil pode consultar esta conversa.</p>
        )}
      </aside>
    </div>
  );
}
