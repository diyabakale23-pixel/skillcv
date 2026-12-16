import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError, errorMessage, errText, setUnauthorizedHandler } from "@/lib/api";
import { emptyDetails } from "@/lib/documents";

function mockFetch(status: number, body?: unknown) {
  const fn = vi.fn(async () => new Response(body === undefined ? null : JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));
  vi.stubGlobal("fetch", fn);
  return fn;
}
afterEach(() => { vi.unstubAllGlobals(); setUnauthorizedHandler(null); });

describe("API error messages", () => {
  it("uses FastAPI's plain detail strings", () => {
    expect(errorMessage({ detail: "Incorrect email or password." }, "x")).toBe("Incorrect email or password.");
  });
  it("names the field for schema validation errors", () => {
    expect(errorMessage({ detail: [{ loc: ["body", "target_role"], msg: "String should have at most 120 characters" }] }, "x")).toBe("target role: String should have at most 120 characters");
  });
  it("falls back when there is no usable detail", () => {
    expect(errorMessage(null, "fallback")).toBe("fallback");
    expect(errorMessage({ detail: [] }, "fallback")).toBe("fallback");
  });
});

describe("API client", () => {
  it("sends credentials with JSON bodies to /api", async () => {
    const fetchMock = mockFetch(200, { id: "1" });
    await api.login("a@example.com", "secret-pass");
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/auth/login");
    expect(init.credentials).toBe("same-origin");
    expect(JSON.parse(init.body as string)).toEqual({ email: "a@example.com", password: "secret-pass" });
  });
  it("turns error responses into ApiError with the server's message", async () => {
    mockFetch(409, { detail: "An account with this email already exists." });
    await expect(api.register("A", "a@example.com", "password1")).rejects.toMatchObject({ status: 409, message: "An account with this email already exists." });
  });
  it("reports an unreachable server in plain language", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => { throw new TypeError("Failed to fetch"); }));
    await expect(api.me()).rejects.toThrow(/Can't reach the server/);
    await expect(api.me()).rejects.toBeInstanceOf(ApiError);
  });
  it("signals session expiry on 401 for normal calls but not for login/me", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    mockFetch(401, { detail: "Not signed in." });
    await expect(api.documents.list()).rejects.toThrow();
    expect(handler).toHaveBeenCalledTimes(1);
    await expect(api.me()).rejects.toThrow();
    await expect(api.login("a@example.com", "wrong-pass")).rejects.toThrow();
    expect(handler).toHaveBeenCalledTimes(1);
  });
  it("uploads documents as multipart form data without forcing a content type", async () => {
    const fetchMock = mockFetch(201, { id: "d1", academicType: "" , name: "n"});
    const file = new File(["%PDF-1.4"], "c.pdf", { type: "application/pdf" });
    await api.documents.upload({ ...emptyDetails("Cert"), organization: "Org", issueDate: "2026-01-01" }, file);
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/documents");
    expect(init.body).toBeInstanceOf(FormData);
    const form = init.body as FormData;
    expect(form.get("name")).toBe("Cert");
    expect(form.get("issueDate")).toBe("2026-01-01");
    expect((form.get("file") as File).name).toBe("c.pdf");
    expect(init.headers).toBeUndefined();
  });
  it("handles 204 responses", async () => {
    mockFetch(204);
    await expect(api.documents.remove("d1")).resolves.toBeUndefined();
  });
});

describe("errText", () => {
  it("shows the server's explanation from an ApiError instead of a generic fallback", () => {
    expect(errText(new ApiError(422, "The resume has too little text to analyse (12 words)."), "The analysis failed.")).toBe("The resume has too little text to analyse (12 words).");
  });
  it("falls back for unknown or empty errors", () => {
    expect(errText("boom", "Fallback")).toBe("Fallback");
    expect(errText(new Error(""), "Fallback")).toBe("Fallback");
  });
});
