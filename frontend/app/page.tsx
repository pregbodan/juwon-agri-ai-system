import Link from "next/link";
import { Sprout, Leaf, Bug, ShieldCheck, BarChart2 } from "lucide-react";

const features = [
  { icon: Leaf,        title: "Fertilizer AI",        desc: "Random Forest model recommends the right fertilizer type, dosage, and schedule based on your soil data." },
  { icon: Bug,         title: "Pest Detection",        desc: "Upload a crop photo — our CNN identifies the pest and recommends a NAFDAC-approved pesticide instantly." },
  { icon: ShieldCheck, title: "Regulatory Compliance", desc: "Every recommendation is automatically validated against the NAFDAC & FMARD database before reaching you." },
  { icon: BarChart2,   title: "Explainable AI",        desc: "Understand exactly why each recommendation was made with SHAP-powered feature importance charts." },
];

export default function Home() {
  return (
    <main className="min-h-screen bg-gradient-to-br from-green-50 via-white to-emerald-50">
      {/* Nav */}
      <nav className="max-w-6xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sprout size={28} className="text-agri-green" />
          <span className="text-xl font-semibold text-gray-900">AgriAI</span>
        </div>
        <div className="flex gap-3">
          <Link href="/auth/login"    className="btn-secondary text-sm">Sign in</Link>
          <Link href="/auth/register" className="btn-primary  text-sm">Get started</Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-4xl mx-auto px-6 pt-20 pb-16 text-center">
        <span className="inline-block bg-green-100 text-agri-green text-xs font-semibold
                         px-3 py-1 rounded-full mb-6 uppercase tracking-wide">
          NAFDAC &amp; FMARD Compliant
        </span>
        <h1 className="text-5xl font-bold text-gray-900 leading-tight mb-6">
          Smarter farming with<br />
          <span className="text-agri-green">AI recommendations</span>
        </h1>
        <p className="text-lg text-gray-500 max-w-2xl mx-auto mb-10">
          Get instant, accurate fertilizer and pesticide recommendations powered by machine learning —
          every suggestion validated against Nigerian regulatory standards.
        </p>
        <div className="flex justify-center gap-4">
          <Link href="/auth/register" className="btn-primary px-8 py-3 text-base">
            Start for free
          </Link>
          <Link href="/auth/login" className="btn-secondary px-8 py-3 text-base">
            Sign in
          </Link>
        </div>
      </section>

      {/* Features */}
      <section className="max-w-6xl mx-auto px-6 pb-24 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {features.map(({ icon: Icon, title, desc }) => (
          <div key={title} className="card hover:shadow-md transition-shadow">
            <div className="w-10 h-10 bg-green-50 rounded-lg flex items-center justify-center mb-4">
              <Icon size={20} className="text-agri-green" />
            </div>
            <h3 className="font-semibold text-gray-900 mb-2">{title}</h3>
            <p className="text-sm text-gray-500 leading-relaxed">{desc}</p>
          </div>
        ))}
      </section>

      <footer className="text-center pb-8 text-xs text-gray-400">
        AgriAI — Regulatory compliance powered by NAFDAC &amp; FMARD Nigeria
      </footer>
    </main>
  );
}
