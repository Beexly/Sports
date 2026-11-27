import type { Metadata } from "next";
import { SgpHiddenVigCalculatorClient } from "./sgp-hidden-vig-calculator-client";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "SGP Hidden-Vig & Correlation Bounds Calculator",
  description:
    "Free same-game parlay hidden-vig calculator using Frechet-Hoeffding correlation bounds. Enter individual leg odds and the book's quoted SGP price to compute implied correlation bounds and hidden vig.",
  alternates: { canonical: "/tools/sgp-hidden-vig-calculator" },
};

export default function SgpHiddenVigCalculatorPage(): JSX.Element {
  return <SgpHiddenVigCalculatorClient />;
}
