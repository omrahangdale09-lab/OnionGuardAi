"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3,
  Brain,
  Calculator,
  Database,
  Home,
  ImageIcon,
  Layers3,
  Leaf,
  LineChart,
  Scale,
  Timer,
} from "lucide-react";

const NAV = [
  { href: "/", label: "Overview", icon: Home },
  { href: "/predictor", label: "Image predictor", icon: ImageIcon },
  { href: "/batch", label: "Batch analysis", icon: Layers3 },
  { href: "/market", label: "Market prices", icon: LineChart },
  { href: "/shelf-life", label: "Shelf-life", icon: Timer },
  { href: "/financial", label: "Financial loss", icon: Calculator },
  { href: "/decision", label: "Sell or store", icon: Scale },
  { href: "/models", label: "Model performance", icon: Brain },
  { href: "/datasets", label: "Dataset explorer", icon: Database },
];

export default function Shell({ children }: { children: React.ReactNode }) {
  const path = usePathname() || "/";
  const normalizedPath = path === "/" ? "/" : path.replace(/\/+$/, "");
  return (
    <div className="min-h-screen flex">
      <aside className="hidden md:flex w-72 flex-col bg-forest-950 text-white">
        <div className="px-6 py-7 border-b border-white/10">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-emerald-400/20 grid place-items-center">
              <Leaf className="text-emerald-300" size={22} />
            </div>
            <div>
              <p className="text-xs uppercase tracking-[0.2em] text-emerald-200/80">SIH26031</p>
              <h1 className="text-lg font-semibold">OnionGuard AI</h1>
            </div>
          </div>
          <p className="mt-3 text-xs text-white/60 leading-relaxed">
            Quality, mandi prices and economic decisions — software only, no sensors.
          </p>
        </div>
        <nav className="flex-1 p-3 space-y-1">
          {NAV.map((item) => {
            const active = normalizedPath === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition ${
                  active ? "bg-white text-forest-900" : "text-white/75 hover:bg-white/10"
                }`}
              >
                <Icon size={18} />
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="p-5 text-xs text-white/40">Agricultural intelligence dashboard</div>
      </aside>
      <div className="flex-1 min-w-0">
        <header className="md:hidden sticky top-0 z-20 bg-forest-950 text-white px-4 py-3 flex items-center gap-2">
          <BarChart3 size={18} />
          <span className="font-medium">OnionGuard AI</span>
        </header>
        <div className="md:hidden overflow-x-auto bg-white border-b">
          <div className="flex min-w-max p-2 gap-2">
            {NAV.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-full text-xs ${
                  normalizedPath === item.href ? "bg-forest-800 text-white" : "bg-cream text-forest-800"
                }`}
              >
                {item.label}
              </Link>
            ))}
          </div>
        </div>
        <main className="p-4 md:p-8 max-w-7xl mx-auto">{children}</main>
      </div>
    </div>
  );
}
