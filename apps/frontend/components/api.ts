export type Tenant = {
  id: string;
  name: string;
  slug: string;
  role: string;
};

export type UserProfile = {
  id: string;
  email: string;
  is_platform_admin: boolean;
  tenants: Tenant[];
};

export type Product = {
  id: string;
  tenant_id: string;
  name: string;
  description: string | null;
  price: string;
  available: boolean;
};

export type OrderLine = {
  product_id: string;
  product_name: string;
  quantity: number;
  unit_price: string;
  line_total: string;
};

export type Order = {
  id: string;
  tenant_id: string;
  status: string;
  subtotal: string;
  delivery_fee: string;
  discount: string;
  total: string;
  created_at: string;
  lines: OrderLine[];
};

export type ConversationSummary = {
  id: string;
  channel: string;
  consumer_ref: string;
  status: string;
  state: string;
  human_mode: boolean;
  version: number;
  last_activity_at: string;
};

export type Conversation = ConversationSummary & {
  messages: {
    id: string;
    direction: string;
    body: string;
    created_at: string;
  }[];
  cart: {
    id: string;
    version: number;
    subtotal: string;
    items: {
      id: string;
      product_name: string;
      quantity: number;
      unit_price: string;
    }[];
  } | null;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export async function api<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Accept", "application/json");
  headers.set("Authorization", `Bearer ${token}`);
  if (init?.body) headers.set("Content-Type", "application/json");
  const response = await fetch(`/api/backend${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (response.status === 401) throw new ApiError("Sua sessão expirou. Entre novamente.", 401);
  if (!response.ok) {
    let message = `Falha na operação (${response.status}).`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) message = body.detail;
    } catch {
      // The API can return an empty body for gateway errors.
    }
    throw new ApiError(message, response.status);
  }
  return (await response.json()) as T;
}

export function money(value: string | number): string {
  return new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" }).format(
    Number(value),
  );
}

export function shortDate(value: string): string {
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  })
    .format(new Date(value))
    .replace(" de ", " ");
}
