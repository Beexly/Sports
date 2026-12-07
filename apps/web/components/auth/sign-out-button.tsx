"use client";

import { useState } from "react";
import { signOutWithGoogleCleanup } from "@/lib/auth/google-gsi-client";

interface SignOutButtonProps {
  readonly className?: string;
  readonly label?: string;
}

export function SignOutButton({
  className = "rounded-lg border border-mineral px-3 py-1.5 text-xs font-medium text-ion-1 transition-colors hover:border-ion-2 hover:text-ion-white",
  label = "Sign out",
}: SignOutButtonProps) {
  const [signingOut, setSigningOut] = useState(false);

  const handleClick = async () => {
    if (signingOut) return;
    setSigningOut(true);
    await signOutWithGoogleCleanup();
  };

  return (
    <button
      type="button"
      onClick={() => void handleClick()}
      disabled={signingOut}
      data-testid="sign-out-button"
      className={className}
    >
      {signingOut ? "Signing out..." : label}
    </button>
  );
}
