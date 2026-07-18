"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Sprout } from "lucide-react";
import toast from "react-hot-toast";
import { useAuthStore } from "@/lib/store";
import { Spinner } from "@/components/ui/shared";

export default function RegisterPage() {
  const [form, setForm] = useState({ email: "", full_name: "", password: "", confirm: "" });
  const { register, isLoading } = useAuthStore();
  const router = useRouter();

  const set = (k: string) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((p) => ({ ...p, [k]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (form.password !== form.confirm) { toast.error("Passwords do not match"); return; }
    if (form.password.length < 8)       { toast.error("Password must be at least 8 characters"); return; }
    try {
      await register(form.email, form.full_name, form.password);
      toast.success("Account created! Please sign in.");
      router.push("/auth/login");
    } catch (err: any) {
      toast.error(err?.response?.data?.detail ?? "Registration failed.");
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <div className="flex justify-center mb-3">
            <Sprout size={36} className="text-agri-green" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900">Create your account</h1>
          <p className="text-sm text-gray-500 mt-1">Free access to AI-powered farming advice</p>
        </div>

        <form onSubmit={handleSubmit} className="card space-y-4">
          <div>
            <label className="label">Full name</label>
            <input type="text" required className="input" placeholder="Emeka Obi"
              value={form.full_name} onChange={set("full_name")} />
          </div>
          <div>
            <label className="label">Email address</label>
            <input type="email" required className="input" placeholder="farmer@example.com"
              value={form.email} onChange={set("email")} />
          </div>
          <div>
            <label className="label">Password</label>
            <input type="password" required className="input" placeholder="Min. 8 characters"
              value={form.password} onChange={set("password")} />
          </div>
          <div>
            <label className="label">Confirm password</label>
            <input type="password" required className="input" placeholder="Repeat password"
              value={form.confirm} onChange={set("confirm")} />
          </div>
          <button type="submit" disabled={isLoading} className="btn-primary w-full flex justify-center">
            {isLoading ? <Spinner size={18} /> : "Create account"}
          </button>
        </form>

        <p className="text-center text-sm text-gray-500 mt-5">
          Already have an account?{" "}
          <Link href="/auth/login" className="text-agri-green font-medium hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
