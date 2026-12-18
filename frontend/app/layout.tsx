import type { Metadata } from "next";
import "@fontsource-variable/manrope";
import "@fontsource-variable/inter";
import "./style.css";
import "./workspace.css";
export const metadata: Metadata = {
  metadataBase: new URL("https://tendertrace.uditagarwal.tech"),
  title: "TenderTrace — Evidence-backed tender review",
  description:
    "Review tender requirements, check company documents and prepare your bid.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
