import { useRef, useState } from "react";
import {
  Menu,
  X,
  ArrowUpRight,
  Pause,
  Play,
  ArrowDown,
  AudioLines,
} from "lucide-react";
export function Hero({
  go,
  signed,
  admin,
  home,
}: {
  go: (link: string) => void;
  signed: boolean;
  admin: boolean;
  home: boolean;
}) {
  const [menu, toggle] = useState(false);
  const [paused, setPaused] = useState(
    matchMedia("(prefers-reduced-motion: reduce)").matches,
  );
  const film = useRef<HTMLVideoElement>(null);
  const links = [
    "Home",
    "Discover",
    "My bookings",
    ...(admin ? ["Manage"] : []),
  ];
  function visit(link: string) {
    toggle(false);
    go(link);
  }
  const nav = links.map((link) => (
    <button
      key={link}
      className="transition-colors hover:text-gray-500"
      onClick={() => visit(link)}
    >
      {link}
    </button>
  ));
  const account = (
    <button
      className="pill border border-black/25 hover:bg-white/60"
      onClick={() => visit("account")}
    >
      {signed ? "Sign out" : "Sign in"} <ArrowUpRight size={16} />
    </button>
  );
  return (
    <header
      className={
        home
          ? "hero relative overflow-hidden h-screen"
          : "relative bg-white border-b border-gray-200"
      }
    >
      {home && (
        <>
          <video
            ref={film}
            className="absolute inset-0 size-full object-cover"
            src="/stage.mp4"
            poster="/music.webp"
            autoPlay={!paused}
            playsInline
            muted
            loop
            onPlay={() => setPaused(false)}
            onPause={() => setPaused(true)}
            aria-hidden="true"
          />
          <div className="wash absolute inset-0" />
        </>
      )}
      <div className="relative h-full flex flex-col">
        <nav className="max-w-7xl mx-auto w-full flex justify-between items-center px-6 md:px-8 py-6 text-sm font-medium z-10">
          <button
            className="flex items-center gap-2 text-2xl tracking-tight font-semibold"
            onClick={() => visit("Home")}
          >
            <AudioLines size={30} strokeWidth={2.6} />
            Eventra
          </button>
          <div className="hidden md:flex items-center gap-10">{nav}</div>
          <div className="hidden md:block">{account}</div>
          <button
            className="md:hidden"
            aria-label={menu ? "Close menu" : "Open menu"}
            aria-expanded={menu}
            onClick={() => toggle(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </button>
          {menu && (
            <div className="absolute top-18 inset-x-5 bg-white/95 backdrop-blur shadow-xl rounded-2xl p-6 flex flex-col gap-5 items-start md:hidden">
              {nav}
              {account}
            </div>
          )}
        </nav>
        {home && (
          <>
            <div className="flex-1 flex justify-center items-center text-center">
              <div className="intro">
                <p className="uppercase text-xs tracking-[.22em] font-semibold mb-5">
                  Live experiences
                </p>
                <h1 className="leading-none tracking-tighter font-normal">
                  <span className="block text-[#786e67]">Unforgettable.</span>
                  <span className="block -mt-[.09em]">Experiences.</span>
                </h1>
                <p className="mt-5 mb-6 text-base md:text-xl text-gray-700">
                  Discover events worth remembering.
                </p>
                <div className="flex gap-3 justify-center">
                  <button
                    className="pill bg-white/70 hover:bg-white"
                    onClick={() => visit("My bookings")}
                  >
                    My bookings
                  </button>
                  <button
                    className="pill dark"
                    onClick={() => visit("Discover")}
                  >
                    Explore events <ArrowUpRight size={17} />
                  </button>
                </div>
              </div>
            </div>
            <div className="absolute bottom-7 inset-x-0 max-w-7xl mx-auto px-6 md:px-8 flex items-center justify-between text-white">
              <button
                className="flex items-center gap-3 text-xs tracking-[.14em] uppercase"
                onClick={() => visit("Discover")}
              >
                <ArrowDown size={17} />
                Discover
              </button>
              <button
                className="p-3 rounded-full border border-white/60 hover:bg-white/20"
                aria-label={paused ? "Play video" : "Pause video"}
                onClick={() =>
                  paused ? film.current?.play() : film.current?.pause()
                }
              >
                {paused ? <Play size={15} /> : <Pause size={15} />}
              </button>
            </div>
          </>
        )}
      </div>
    </header>
  );
}
