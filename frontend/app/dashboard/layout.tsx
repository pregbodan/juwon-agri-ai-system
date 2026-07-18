"use client";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { useAuthStore } from "@/lib/store";
import { Spinner } from "@/components/ui/shared";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const { token, user, fetchMe, hydrate, hasHydrated } = useAuthStore();
  const router = useRouter();

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  useEffect(() => {
    if (!hasHydrated) {
      return;
    }

    if (!token) {
      router.replace("/auth/login");
      return;
    }

    if (!user) {
      fetchMe();
    }
  }, [hasHydrated, token, user, fetchMe, router]);

  if (!hasHydrated || !token) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Spinner size={32} />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />
      <main className="flex-1 p-8 overflow-y-auto">{children}</main>
    </div>
  );
}
