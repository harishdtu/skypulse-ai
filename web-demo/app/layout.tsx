import "./style.css";
export const metadata = {
  title: "SkyPulse AI • Agent playground",
  description: "Interrupt an agent mid-command in an isolated virtual desktop.",
};
export default function Root({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
