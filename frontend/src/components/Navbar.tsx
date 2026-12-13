import { Link, useLocation } from "react-router-dom";

export function Navbar({ darkHero = false }: { darkHero?: boolean }) {
  const { pathname } = useLocation();

  const linkClass = (active: boolean) =>
    `relative pb-1 text-sm font-medium no-underline transition ${
      darkHero ? "text-white/90 hover:text-white" : "text-desk-text dark:text-slate-100"
    } ${
      active
        ? "after:absolute after:bottom-0 after:left-0 after:h-[2px] after:w-full after:bg-[#FFA62B]"
        : ""
    }`;

  return (
    <header className="w-full">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">
        <Link
          to="/"
          className={`flex items-center gap-2.5 text-base font-bold tracking-tight no-underline ${
            darkHero ? "text-white" : "text-desk-text dark:text-white"
          }`}
        >
          <span className="flex h-6 w-6 items-center justify-center rounded bg-[#FFA62B] text-xs font-extrabold text-[#16213A]">
            G
          </span>
          <span>Grounded Q&amp;A</span>
        </Link>
        <nav className="flex items-center gap-7">
          <a href="/#how-it-works" className={linkClass(pathname === "/")}>
            How it works
          </a>
          <Link to="/eval" className={linkClass(pathname === "/eval")}>
            Evaluation
          </Link>
          <Link to="/login" className={linkClass(pathname === "/login")}>
            Log in
          </Link>
        </nav>
      </div>
    </header>
  );
}
