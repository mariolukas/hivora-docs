import { describe, expect, it } from "vitest";
import { expandiere } from "../src/neo";

describe("Neo model loading", () => {
  it("expands sparse perceptrons to dense arrays (contract of trainer-neo/train.mjs compact)", () => {
    const m = { nluManager: { domainManagers: { de: { domains: { m: { neuralNetwork: {
      perceptrons: [{ n: 4, i: [1, 3], v: [2, -3.3] }, [1, 0]] } } } } } } };
    const out = JSON.parse(expandiere(JSON.stringify(m)));
    expect(out.nluManager.domainManagers.de.domains.m.neuralNetwork.perceptrons).toEqual([[0, 2, 0, -3.3], [1, 0]]);
  });
});
