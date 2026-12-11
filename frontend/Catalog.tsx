import type { Show, Booking } from "./api";
import { date, money, started } from "./api";
import { MapPin, CalendarDays, Search } from "lucide-react";
export function Catalog({
  events,
  manage,
  open,
  search,
}: {
  events: Show[];
  manage: boolean;
  open: (action: string, item?: Show) => void;
  search: (q: string) => void;
}) {
  return (
    <>
      <div className="flex items-center justify-between mb-6">
        <h2>{manage ? "Manage events" : "Upcoming events"}</h2>
        {manage && (
          <button className="pill dark" onClick={() => open("Add event")}>
            Add event
          </button>
        )}
      </div>
      <form
        className="mb-8 grid md:grid-cols-4 items-end"
        onSubmit={(e) => {
          e.preventDefault();
          const params = new URLSearchParams();
          new FormData(e.currentTarget).forEach((v, k) => {
            if (v) params.set(k, String(v));
          });
          search(params.toString());
        }}
        onReset={() => search("")}
      >
        <label>
          Event
          <input name="name" placeholder="Search by name" />
        </label>
        <label>
          Venue
          <input name="venue" placeholder="Venue or city" />
        </label>
        <label>
          Category
          <input name="category" placeholder="Music, sports…" />
        </label>
        <div className="flex gap-3">
          <button className="pill dark">
            <Search size={15} />
            Search
          </button>
          <button type="reset">Clear</button>
        </div>
        <details className="md:col-span-4">
          <summary className="cursor-pointer text-sm">
            Date and price filters
          </summary>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-4">
            <label>
              From (UTC)
              <input type="date" name="date_from" />
            </label>
            <label>
              Until (UTC)
              <input type="date" name="date_to" />
            </label>
            <label>
              Min ₹<input type="number" step=".01" min="0" name="min_price" />
            </label>
            <label>
              Max ₹<input type="number" min="0" step=".01" name="max_price" />
            </label>
          </div>
        </details>
      </form>
      {!events.length && <p>No upcoming events match your search.</p>}
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {events.map((item) => {
          const unavailable = !item.seats || started(item.starts_at);
          const category = item.category.toLowerCase();
          return (
            <article
              key={item.id}
              className="rounded-3xl overflow-hidden bg-white border border-black/5"
            >
              <img
                alt=""
                className="w-full object-cover aspect-[1.9]"
                src={
                  "/" +
                  ([
                    "music",
                    "sports",
                    "food",
                    "community",
                    "festival",
                    "theatre",
                  ].includes(category)
                    ? category
                    : "festival") +
                  ".webp"
                }
              />
              <div className="p-5 grid gap-2 text-sm break-words">
                <span className="text-gray-500">
                  {item.category} · {item.seats} left
                </span>
                <h3 className="text-xl font-semibold">{item.name}</h3>
                <p className="flex gap-2">
                  <CalendarDays size={17} />
                  {date(item.starts_at)}
                </p>
                <p className="flex gap-2">
                  <MapPin size={17} />
                  {item.venue}
                </p>
                <div className="flex flex-wrap items-center justify-between gap-2 mt-3">
                  {manage ? (
                    ["Edit", "Add seats", "Delete"].map((a) => (
                      <button
                        className="pill bg-gray-100 hover:bg-gray-200"
                        key={a}
                        onClick={() => open(a, item)}
                      >
                        {a}
                      </button>
                    ))
                  ) : (
                    <>
                      <strong className="text-lg">{money(item.price)}</strong>
                      <button
                        className="pill dark"
                        disabled={unavailable}
                        onClick={() => open("Book", item)}
                      >
                        {started(item.starts_at)
                          ? "Started"
                          : !item.seats
                            ? "Sold out"
                            : "Book"}
                      </button>
                    </>
                  )}
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </>
  );
}
export function Tickets({
  items,
  cancel,
}: {
  items: Booking[];
  cancel: (b: Booking) => void;
}) {
  return (
    <div className="grid gap-5">
      <h2>My bookings</h2>
      {!items.length && <p>You have no bookings yet.</p>}
      {items.map((b) => (
        <article
          key={b.id}
          className="bg-white rounded-2xl p-6 flex flex-wrap justify-between items-center gap-5"
        >
          <div>
            <p className="text-sm">
              #{b.id} · {b.code}
            </p>
            <h3 className="text-xl font-semibold my-2">{b.name}</h3>
            <p>
              {date(b.starts_at)} · {b.venue}
            </p>
            <p>
              {b.tickets} × tickets · {money(b.total)}
            </p>
          </div>
          <div className="grid gap-3">
            <strong>
              {b.status === "cancelled"
                ? "Cancelled"
                : started(b.starts_at)
                  ? "Completed"
                  : "Confirmed"}
            </strong>
            {b.status === "confirmed" && !started(b.starts_at) && (
              <button className="pill border" onClick={() => cancel(b)}>
                Cancel booking
              </button>
            )}
          </div>
        </article>
      ))}
    </div>
  );
}
