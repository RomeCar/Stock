"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Overview" },
  { href: "/accounts", label: "Accounts" },
  { href: "/positions", label: "Positions" },
  { href: "/exposure", label: "Exposure" },
  { href: "/connections", label: "Connections" },
  { href: "/settings", label: "Settings" },
];

export function Sidebar() {
  const pathname = usePathname();
  return (
    <aside className="w-56 shrink-0 border-r border-border-subtle bg-bg-raised flex flex-col">
      <div className="px-4 py-5 border-b border-border-subtle">
        <div className="text-[11px] uppercase tracking-widest text-text-faint">Portfolio</div>
        <div className="text-lg font-semibold">Hub</div>
      </div>
      <nav className="flex-1 px-2 py-3 space-y-0.5">
        {NAV.map((item) => {
          const active = pathname === item.href || (item.href !== "/" && pathname?.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`block px-3 py-2 text-sm rounded-md ${
                active
                  ? "bg-bg-subtle text-text-primary border border-border-subtle"
                  : "text-text-muted hover:text-text-primary hover:bg-bg-subtle"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="px-4 py-3 border-t border-border-subtle text-[11px] text-text-faint">
        v0.1.0 · read-only
      </div>
    </aside>
  );
}
