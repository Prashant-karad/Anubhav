import { describe, expect, it } from "vitest";
import { machineIdFromQr } from "../pages/Scan";
import { initials, shortName } from "../components/ui";

const machines = [
  { id: "CNC-03", name: "CNC Lathe 03", model: "", location: "", card_count: 0 },
  { id: "HYD-02", name: "Press", model: "", location: "", card_count: 0 },
];

describe("machineIdFromQr", () => {
  it("reads a machine link from a printed sticker", () => {
    expect(machineIdFromQr("https://anubhav.example/m/CNC-03", machines)).toBe("CNC-03");
    expect(machineIdFromQr("http://localhost:5173/m/hyd-02?x=1", machines)).toBe("HYD-02");
  });
  it("accepts a bare machine id", () => {
    expect(machineIdFromQr("cnc-03", machines)).toBe("CNC-03");
  });
  it("rejects codes that are not our machines", () => {
    expect(machineIdFromQr("https://example.com/pay/123", machines)).toBeNull();
    expect(machineIdFromQr("CNC-99", machines)).toBeNull();
  });
});

describe("names", () => {
  it("builds initials and short names", () => {
    expect(initials("Ramesh Patil")).toBe("RP");
    expect(shortName("Ramesh Patil")).toBe("Ramesh");
    expect(shortName("Mr. Deshmukh")).toBe("Mr. Deshmukh");
  });
});
