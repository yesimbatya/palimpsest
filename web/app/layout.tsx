import "./style.css";
import "./workbench.css";
import "./annual.css";
export const metadata = {
  title: "Palimpsest · Research desk",
  description: "Reconcile a changing financial history from primary sources.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
