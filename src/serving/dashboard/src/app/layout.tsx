import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-sans",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin", "vietnamese"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "Stock Discovery | Phân tích Doanh nghiệp & Chỉ báo Kỹ thuật",
  description: "Nền tảng phân tích báo cáo tài chính, tin tức thị trường và kiểm thử chiến lược chỉ báo kỹ thuật cho thị trường chứng khoán Việt Nam.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi" className={`${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="font-sans bg-[#f6f7f9] text-[#111827] min-h-screen antialiased">
        {children}
      </body>
    </html>
  );
}
