export type Session = { admin: boolean; email: string; token: string };
export type Show = {
  id: number;
  name: string;
  venue: string;
  category: string;
  code: string;
  starts_at: string;
  price: number;
  seats: number;
};
export type Booking = Omit<Show, "price" | "seats"> & {
  status: string;
  tickets: number;
  total: number;
  booked_at: string;
};
export function session(): Session | null {
  return JSON.parse(sessionStorage.getItem("session") || "null");
}
export async function api<T>(
  path: string,
  method = "GET",
  payload?: object,
  headers: Record<string, string> = {},
): Promise<T> {
  const response = await fetch("/api/" + path, {
    method,
    headers: {
      ...headers,
      "Content-Type": "application/json",
      Authorization: "Bearer " + (session()?.token || ""),
    },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    if (response.status === 401 && session()) {
      sessionStorage.clear();
      location.reload();
    }
    throw Error(
      Array.isArray(data.detail)
        ? data.detail
            .map(
              (d: { loc: string[]; msg: string }) => d.loc.at(-1) + " " + d.msg,
            )
            .join(", ")
        : data.detail,
    );
  }
  return data;
}
export const money = (n: number) =>
  "₹" + n.toLocaleString("en-IN", { maximumFractionDigits: 2 });
export const date = (s: string) =>
  new Date(s).toLocaleString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
export const started = (s: string) => Date.parse(s) <= Date.now();
