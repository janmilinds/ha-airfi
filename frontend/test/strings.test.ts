import { describe, expect, it } from "vitest";

import { strings } from "../src/strings";

/** The languages the integration ships, which the card's text must match. */
const LANGUAGES = ["en", "fi", "sv", "pl"];

/** Keys a language may leave out, falling back to the visible name. */
const OPTIONAL = new Set(["fasterSpoken", "slowerSpoken"]);

/** Every text of a language block, each function called with sample values, by dotted key. */
function texts(block: object, prefix = ""): [string, string][] {
  return Object.entries(block).flatMap(([key, value]): [string, string][] => {
    const path = `${prefix}${key}`;
    if (typeof value === "function") return [1, 2, 5].map((n) => [`${path}(${n})`, String(value(n))]);
    if (typeof value === "object" && value !== null) return texts(value, `${path}.`);
    return [[path, String(value)]];
  });
}

describe("strings", () => {
  it.each(LANGUAGES)("has a block of its own for %s", (language) => {
    expect(language === "en" || strings(language) !== strings("en")).toBe(true);
  });

  it.each(LANGUAGES)("has every key of English, none of them empty, in %s", (language) => {
    const keys = (lang: string) =>
      texts(strings(lang))
        .map(([key]) => key)
        .filter((key) => !OPTIONAL.has(key));
    expect(keys(language)).toEqual(keys("en"));
    for (const [key, value] of texts(strings(language))) expect(value.trim(), key).not.toBe("");
  });

  it.each(LANGUAGES)("puts the number or code into every text made from one, in %s", (language) => {
    const t = strings(language);
    expect(t.fault("E3")).toContain("E3");
    for (const n of [1, 2, 5]) {
      expect(t.speed(n)).toContain(String(n));
      expect(t.boostLeft(n)).toContain(String(n));
      expect(t.boostMinutes(n)).toContain(String(n));
      expect(t.moreWith(n)).toContain(String(n));
    }
  });

  it("falls back to English for a language it lacks and for none", () => {
    expect(strings("de")).toBe(strings("en"));
    expect(strings(undefined)).toBe(strings("en"));
  });

  it("matches a regional language by its base", () => {
    expect(strings("fi-FI")).toBe(strings("fi"));
    expect(strings("sv-SE")).toBe(strings("sv"));
  });
});
