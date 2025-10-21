import { Metadata } from "next";
import { Inter } from "next/font/google";
import { StompClientProvider } from "@/context/stompClientContext";
import Header from "@/components/nav/Header";
import './globals.css'
import { MapProvider } from "@/context/mapContext";
import { TimerProvider } from "@/context/timerContext";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Mechatech Dashboard",
  description: "Robot car control and monitoring application",
  icons: {
    icon: "/icon.ico",
  },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className="h-full">
      <body
        className={`${inter.className} h-screen overflow-hidden bg-cover bg-center`}
        style={{ backgroundImage: "url('/background.png')" }}
      >
        <StompClientProvider>
          <MapProvider>
            <TimerProvider>
              <Header />
              <div className="container min-h-screen  justify-center">
                <main role="main" className="h-full">
                  {children}
                </main>
              </div>
            </TimerProvider>
          </MapProvider>
        </StompClientProvider>
      </body>
    </html>
  );
}
