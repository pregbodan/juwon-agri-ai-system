import type { Metadata } from "next";
import "./globals.css";
import { Toaster } from "react-hot-toast";

export const metadata: Metadata = {
  title: "AgriAI — Smart Farming Recommendations",
  description:
    "AI-powered fertilizer and pesticide recommendations with NAFDAC/FMARD regulatory compliance for Nigerian farmers.",
  manifest: "/manifest.json",
  themeColor: "#1D9E75",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        <Toaster position="top-right" toastOptions={{ duration: 4000 }} />
      </body>
    </html>
  );
}
