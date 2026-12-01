import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import Shell from "@/components/Shell";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-plus-jakarta",
});

export const metadata: Metadata = {
  title: "OnionGuard AI",
  description: "AI-powered onion quality, shelf-life and economic loss decision support",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${jakarta.variable} font-sans`}>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
