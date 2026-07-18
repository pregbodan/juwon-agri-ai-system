"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard, Leaf, Bug, ShieldCheck, History, LogOut, Sprout, Wifi,
} from "lucide-react";
import { clsx } from "clsx";
import { useAuthStore } from "@/lib/store";

const links = [
  { href: "/dashboard",            label: "Dashboard",      icon: LayoutDashboard },
  { href: "/dashboard/sensors",    label: "Live Sensors",   icon: Wifi },
  { href: "/dashboard/fertilizer", label: "Fertilizer",  icon: Leaf },
  { href: "/dashboard/pest",    label: "Pest Detection", icon: Bug },
  { href: "/dashboard/compliance", label: "Compliance",  icon: ShieldCheck },
  { href: "/dashboard/history", label: "History",     icon: History },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { user, logout } = useAuthStore();

  return (
    <aside className="w-60 shrink-0 h-screen sticky top-0 bg-white border-r border-gray-100
                      flex flex-col justify-between py-6 px-4">
      {/* Logo */}
      <div>
        <div className="flex items-center gap-2 px-2 mb-8">
          <Sprout size={26} className="text-agri-green" />
          <span className="text-lg font-semibold text-gray-900">AgriAI</span>
        </div>

        <nav className="space-y-1">
          {links.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href} href={href}
                className={clsx(
                  "flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors",
                  active
                    ? "bg-green-50 text-agri-green"
                    : "text-gray-600 hover:bg-gray-50 hover:text-gray-900"
                )}
              >
                <Icon size={18} />
                {label}
              </Link>
            );
          })}
        </nav>
      </div>

      {/* User + logout */}
      <div className="border-t border-gray-100 pt-4 space-y-2">
        {user && (
          <div className="px-3 py-2">
            <p className="text-sm font-medium text-gray-900 truncate">{user.full_name}</p>
            <p className="text-xs text-gray-400 truncate">{user.email}</p>
          </div>
        )}
        <button
          onClick={logout}
          className="flex w-full items-center gap-3 px-3 py-2.5 rounded-lg text-sm
                     font-medium text-gray-600 hover:bg-red-50 hover:text-red-600 transition-colors"
        >
          <LogOut size={18} />
          Sign out
        </button>
      </div>
    </aside>
  );
}
