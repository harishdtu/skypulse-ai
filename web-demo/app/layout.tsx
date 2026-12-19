import "./style.css";
import "./premium.css";
export const metadata = {
  title: "SkyPulse AI — Interactive Agent Studio",
  description: "Interrupt an agent mid-command in an isolated virtual desktop.",
};
export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
