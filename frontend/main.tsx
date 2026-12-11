import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import { Hero } from "./Hero";
import { Catalog, Tickets } from "./Catalog";
import { Dialog, type Action } from "./Dialog";
import { api, session, type Show, type Booking } from "./api";
import "./style.css";
function App() {
  const [page, setPage] = useState("Home");
  const [next, remember] = useState("Discover");
  const [action, open] = useState<Action | null>(null);
  const [events, setEvents] = useState<Show[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [query, search] = useState("");
  const [revision, refresh] = useState(0);
  const [status, report] = useState("");
  const user = session();
  const home = page === "Home";
  const tickets = page === "My bookings";
  function go(link: string) {
    if (link === "account" && user) {
      sessionStorage.removeItem("session");
      setEvents([]);
      setBookings([]);
      link = "Home";
    }
    if (link === "account") link = "Discover";
    if (link !== "Home" && !session()) {
      remember(link);
      open({ name: "Sign in" });
      return;
    }
    search("");
    setPage(link);
    window.scrollTo(0, 0);
  }
  useEffect(() => {
    if (home) return;
    let active = true;
    report("Loading…");
    async function load() {
      try {
        if (tickets) {
          const result = await api<Booking[]>("bookings/me");
          if (active) setBookings(result);
        } else {
          const result = await api<Show[]>("events/search?" + query);
          if (active) setEvents(result);
        }
        if (active) report("");
      } catch (e) {
        if (active) report((e as Error).message);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [page, query, revision]);
  return (
    <>
      <Hero go={go} signed={!!user} admin={!!user?.admin} home={home} />
      {!home && (
        <main className="max-w-7xl mx-auto px-6 md:px-8 py-12">
          {status && (
            <p role="status" className="mb-4">
              {status}
            </p>
          )}
          {tickets ? (
            <Tickets
              items={bookings}
              cancel={(booking) => open({ name: "Cancel booking", booking })}
            />
          ) : (
            <Catalog
              key={page}
              manage={page === "Manage"}
              events={events}
              search={search}
              open={(name, event) => open({ name, event })}
            />
          )}
        </main>
      )}
      {action && (
        <Dialog
          action={action}
          close={() => open(null)}
          done={(target) => {
            open(null);
            if (action.name === "Sign in") go(next);
            else if (target) go(target);
            else refresh((n) => n + 1);
          }}
        />
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
