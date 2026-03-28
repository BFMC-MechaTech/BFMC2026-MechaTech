import { Metadata } from "next";
import { StompClientProvider } from "@/context/stompClientContext";
import './globals.css'
import { MapProvider } from "@/context/mapContext";
import { TimerProvider } from "@/context/timerContext";
import { ButtonsDisplayProvider } from "@/context/buttonsDisplayContext";
import { inter } from "@/fonts";
import BangMessagePopup from "@/components/BangMessagePopup";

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
        className={`${inter.className} bg-no-repeat bg-center bg-[length:auto_100%] w-full h-full flex items-center justify-center`}
        style={{
          backgroundImage: "url('/background.png')",
          backgroundColor: "#0d316b",
        }}
      >
        <div className="aspect-[16/9] h-full w-auto max-w-full max-h-full">
          <div className="w-full h-full">
            <StompClientProvider>
              <MapProvider>
                <TimerProvider>
                  <ButtonsDisplayProvider>
                    {children}
                    <BangMessagePopup />
                  </ButtonsDisplayProvider>
                </TimerProvider>
              </MapProvider>
            </StompClientProvider>
          </div>
        </div>
      </body>
    </html>
  );
}
