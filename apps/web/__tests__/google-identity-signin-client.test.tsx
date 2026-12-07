/**
 * @vitest-environment jsdom
 */
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import React from "react";
import { render, renderHook, waitFor, act } from "@testing-library/react";
import {
  GSI_CLIENT_SRC,
  signOutWithGoogleCleanup,
  useGoogleIdentityScript,
} from "@/lib/auth/google-gsi-client";
import { GoogleIdentitySignIn } from "@/components/auth/google-identity-signin";

describe("Google Identity Services (GIS) client lifecycle", () => {
  beforeEach(() => {
    document.head.querySelectorAll(`script[src="${GSI_CLIENT_SRC}"]`).forEach((el) => el.remove());
    delete (window as { google?: unknown }).google;
    window.localStorage.clear();
    window.sessionStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
  });

  it("loads GIS script deterministically via load event without setInterval or gapi.auth2", async () => {
    const setIntervalSpy = vi.spyOn(window, "setInterval");
    const { result } = renderHook(() => useGoogleIdentityScript());
    expect(result.current).toBe(false);

    const script = document.querySelector<HTMLScriptElement>(
      `script[src="${GSI_CLIENT_SRC}"]`,
    );
    expect(script).not.toBeNull();
    expect(script?.async).toBe(true);
    expect(script?.defer).toBe(true);
    expect(setIntervalSpy).not.toHaveBeenCalled();

    act(() => {
      script?.dispatchEvent(new Event("load"));
    });

    await waitFor(() => {
      expect(result.current).toBe(true);
    });
  });

  it("executes Pattern A BFF flow with server nonce, never writes tokens to storage, and renders without use_fedcm_for_prompt", async () => {
    const initializeMock = vi.fn();
    const renderButtonMock = vi.fn();
    const promptMock = vi.fn();
    (window as { google?: unknown }).google = {
      accounts: {
        id: {
          initialize: initializeMock,
          renderButton: renderButtonMock,
          prompt: promptMock,
          cancel: vi.fn(),
          disableAutoSelect: vi.fn(),
          revoke: vi.fn(),
        },
      },
    };

    const assignMock = vi.fn();
    Object.defineProperty(window, "location", {
      value: { ...window.location, assign: assignMock },
      writable: true,
    });

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ enabled: true, nonce: "server-nonce-abc" }),
      })
      .mockResolvedValueOnce({
        ok: true,
        json: async () => ({ ok: true, redirectTo: "/cockpit" }),
      });
    vi.stubGlobal("fetch", fetchMock);

    render(
      <GoogleIdentitySignIn
        clientId="96558622288-test.apps.googleusercontent.com"
        callbackUrl="/cockpit"
        autoSelect={false}
      />,
    );

    await waitFor(() => {
      expect(initializeMock).toHaveBeenCalledTimes(1);
    });

    const initArgs = initializeMock.mock.calls[0]?.[0] as Record<string, unknown>;
    expect(initArgs["client_id"]).toBe("96558622288-test.apps.googleusercontent.com");
    expect(initArgs["nonce"]).toBe("server-nonce-abc");
    expect(initArgs).not.toHaveProperty("use_fedcm_for_prompt");
    expect(renderButtonMock).toHaveBeenCalledTimes(1);
    expect(promptMock).toHaveBeenCalledTimes(1);

    const callback = initArgs["callback"] as (res: { credential: string }) => Promise<void>;
    await act(async () => {
      await callback({ credential: "header.payload.signature" });
    });

    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/auth/google",
      expect.objectContaining({
        method: "POST",
        credentials: "same-origin",
      }),
    );
    expect(assignMock).toHaveBeenCalledWith("/cockpit");
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it("calls google.accounts.id.disableAutoSelect() before POST /api/auth/logout on sign-out", async () => {
    const callOrder: string[] = [];
    const disableAutoSelectMock = vi.fn(() => {
      callOrder.push("disableAutoSelect");
    });
    (window as { google?: unknown }).google = {
      accounts: {
        id: {
          initialize: vi.fn(),
          renderButton: vi.fn(),
          prompt: vi.fn(),
          cancel: vi.fn(),
          disableAutoSelect: disableAutoSelectMock,
          revoke: vi.fn(),
        },
      },
    };
    const assignMock = vi.fn(() => {
      callOrder.push("redirect");
    });
    Object.defineProperty(window, "location", {
      value: { ...window.location, assign: assignMock },
      writable: true,
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        callOrder.push("logoutFetch");
        return { ok: true, json: async () => ({ ok: true }) };
      }),
    );

    await signOutWithGoogleCleanup();

    expect(disableAutoSelectMock).toHaveBeenCalledTimes(1);
    expect(callOrder).toEqual(["disableAutoSelect", "logoutFetch", "redirect"]);
    expect(assignMock).toHaveBeenCalledWith("/auth/signin?signedOut=1");
  });
});
