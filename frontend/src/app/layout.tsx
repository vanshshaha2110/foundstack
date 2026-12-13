import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FoundStack — Build a Company Before You Build a Team",
  description:
    "Multi-Agent AI SaaS Platform for Solopreneurs and Early-Stage Startup Founders.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-[#070A12] text-gray-100 antialiased">
        {children}
      </body>
    </html>
  );
}
