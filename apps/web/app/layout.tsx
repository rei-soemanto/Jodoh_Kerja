import type { Metadata, Viewport } from "next";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import { MatchProvider } from "@/components/match/match-provider";
import "./globals.css";

const jakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  weight: ["400", "700"],
  variable: "--font-jakarta",
});
const jetbrains = JetBrains_Mono({
  subsets: ["latin"],
  weight: "400",
  variable: "--font-jetbrains",
});

export const metadata: Metadata = {
  title: { default: "Jodoh Kerja", template: "%s, Jodoh Kerja" },
  description:
    "Compare your CV with a job post, see the reasons and get learning suggestions.",
};

export const viewport: Viewport = { colorScheme: "light" };

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${jakarta.variable} ${jetbrains.variable}`}>
      <body>
        <MatchProvider>{children}</MatchProvider>
      </body>
    </html>
  );
}
