import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import { AppleNavbar } from "@/components/ui/AppleNavbar";
import { AuthProvider } from "@/context/AuthContext";
import { LanguageProvider } from "@/context/LanguageContext";

const inter = Inter({
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "Magic Learning - AI讲解你的PPT/PDF课件",
  description: "上传PPT或PDF课件，AI自动生成详细中英双语讲解，帮你高效复习。支持智能问答，像有个24小时私人教师。",
  keywords: "AI学习,PPT讲解,PDF讲解,大学课件,考试复习,AI教师,魔法学习,双语学习",
  openGraph: {
    title: "Magic Learning - AI讲解你的PPT/PDF课件",
    description: "上传课件，AI自动生成详细讲解。支持智能问答，像有个24小时私人教师。",
    type: "website",
    url: "https://magic-study.cn",
    siteName: "Magic Learning",
    locale: "zh_CN",
  },
  twitter: {
    card: "summary_large_image",
    title: "Magic Learning - AI讲解你的PPT/PDF课件",
    description: "上传课件，AI自动生成详细讲解。支持智能问答。",
  },
  other: {
    "apple-mobile-web-app-capable": "yes",
    "apple-mobile-web-app-status-bar-style": "black-translucent",
  },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh">
      <head>
        <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1, user-scalable=no" />
      </head>
      <body className={`${inter.className} antialiased min-h-screen bg-white`}>
        <LanguageProvider>
          <AuthProvider>
            <AppleNavbar />
            <main className="pt-16">
              {children}
            </main>
          </AuthProvider>
        </LanguageProvider>
      </body>
    </html>
  );
}
