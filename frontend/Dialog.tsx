import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { api, date, money, type Show, type Session, type Booking } from "./api";
export type Action = { name: string; event?: Show; booking?: Booking };
function EventFields({ item }: { item?: Show }) {
  const start = item ? new Date(item.starts_at) : null;
  const local = start
    ? new Date(+start - start.getTimezoneOffset() * 60000)
        .toISOString()
        .slice(0, 16)
    : "";
  return (
    <>
      {(["name", "code", "venue", "category"] as const).map((key) => (
        <label key={key}>
          {key[0].toUpperCase() + key.slice(1)}
          <input name={key} defaultValue={item?.[key]} required />
        </label>
      ))}
      <label>
        Start (local time)
        <input
          type="datetime-local"
          name="starts_at"
          defaultValue={local}
          required
        />
      </label>
      <div className="grid grid-cols-2 gap-3">
        <label>
          Price (₹)
          <input
            type="number"
            name="price"
            min="0"
            step=".01"
            defaultValue={item?.price}
            required
          />
        </label>
        <label>
          Available seats
          <input
            type="number"
            name="seats"
            min="0"
            defaultValue={item?.seats}
            required
          />
        </label>
      </div>
    </>
  );
}
export function Dialog({
  action,
  close,
  done,
}: {
  action: Action;
  close: () => void;
  done: (target?: string) => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [error, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const [quantity, count] = useState(1);
  const [signup, toggle] = useState(false);
  const { name, event, booking } = action;
  const auth = name === "Sign in";
  const title = signup ? "Create account" : name;
  const labels: Record<string, string> = {
    Book: "Confirm booking",
    "Cancel booking": "Yes, cancel",
    Delete: "Yes, delete",
    "Add seats": "Confirm seats",
    Edit: "Save event",
    "Add event": "Save event",
  };
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  async function submit(form: HTMLFormElement) {
    setBusy(true);
    fail("");
    const data = Object.fromEntries(new FormData(form));
    const url = "events/" + event?.id;
    try {
      if (auth) {
        if (signup) await api("auth/register", "POST", data);
        const user = await api<Session>("auth/login", "POST", data);
        sessionStorage.setItem("session", JSON.stringify(user));
        done();
        return;
      }
      switch (name) {
        case "Book":
          await api(url + "/book", "POST", { tickets: quantity });
          done("My bookings");
          return;
        case "Cancel booking":
          await api("bookings/" + booking?.id + "/cancel", "POST");
          break;
        case "Delete":
          await api(url, "DELETE");
          break;
        case "Add seats":
          await api(url + "/add-seats", "POST", { seats: Number(data.seats) });
          break;
        default:
          await api(
            event ? url : "events",
            event ? "PUT" : "POST",
            {
              ...data,
              starts_at: new Date(String(data.starts_at)).toISOString(),
              price: Number(data.price),
              seats: Number(data.seats),
            },
            event ? { "If-Match": JSON.stringify(String(event.seats)) } : {},
          );
      }
      done();
    } catch (e) {
      fail((e as Error).message);
      setBusy(false);
    }
  }
  const show = event || booking;
  return (
    <dialog
      ref={ref}
      aria-labelledby="dialog-title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <div className="flex justify-between items-center mb-5">
        <h2 id="dialog-title">{title}</h2>
        <button aria-label="Close" disabled={busy} onClick={close}>
          <X />
        </button>
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(e.currentTarget);
        }}
      >
        {auth && (
          <>
            <label>
              Email
              <input name="email" type="email" required autoComplete="email" />
            </label>
            <label>
              Password
              <input
                name="password"
                type="password"
                minLength={8}
                placeholder="At least 8 characters"
                autoComplete={signup ? "new-password" : "current-password"}
                required
              />
            </label>
          </>
        )}
        {show && name !== "Edit" && (
          <div>
            <strong>{show.name}</strong>
            <p>
              {show.venue} · {date(show.starts_at)}
            </p>
          </div>
        )}
        {name === "Book" && event && (
          <>
            <label>
              Tickets
              <input
                type="number"
                min={1}
                max={event.seats}
                value={quantity || ""}
                onChange={(e) => count(+e.target.value)}
                required
              />
            </label>
            <p>Total · {money(event.price * quantity)}</p>
          </>
        )}
        {name === "Add seats" && (
          <label>
            Extra seats
            <input name="seats" type="number" min={1} required />
          </label>
        )}
        {(name === "Edit" || name === "Add event") && (
          <EventFields item={event} />
        )}
        {name === "Delete" && <p>This removes the event from discovery.</p>}
        {error && (
          <p role="alert" className="text-red-800">
            {error}
          </p>
        )}
        <button type="submit" className="pill dark" disabled={busy}>
          {busy ? "Working…" : labels[name] || title}
        </button>
        {auth && (
          <button
            type="button"
            disabled={busy}
            onClick={() => {
              toggle(!signup);
              fail("");
            }}
          >
            {signup ? "Sign in" : "Create account"}
          </button>
        )}
      </form>
    </dialog>
  );
}
