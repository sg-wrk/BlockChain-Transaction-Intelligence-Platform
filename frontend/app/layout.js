import { IBM_Plex_Sans, JetBrains_Mono } from "next/font/google";

import ThemeProviderClient from "./ThemeProviderClient";

export const metadata = {
  title: "BlockVision",
  description: "Decode, enrich, detect, and narrate blockchain transactions",
};

const ibmPlexSans = IBM_Plex_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-ibm-plex-sans",
});

const jetBrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  weight: ["400", "500"],
  variable: "--font-jetbrains-mono",
});

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body className={`${ibmPlexSans.variable} ${jetBrainsMono.variable}`}>
        <ThemeProviderClient>{children}</ThemeProviderClient>
      </body>
    </html>
  );
}
