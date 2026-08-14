"use strict";

const { describe, it } = require("node:test");
const assert = require("node:assert");
const { validateLocalHttpRequest } = require("../src/server").__test;

describe("local HTTP request origin checks", () => {
  it("rejects browser-originated requests", () => {
    const result = validateLocalHttpRequest({
      method: "POST",
      headers: {
        host: "127.0.0.1:23333",
        origin: "https://attacker.example",
        "content-type": "text/plain",
        "sec-fetch-site": "cross-site",
      },
    }, 23333);
    assert.deepStrictEqual(result, { ok: false, status: 403 });
  });

  it("rejects a forged Host and non-JSON POST", () => {
    assert.strictEqual(validateLocalHttpRequest({
      method: "GET",
      headers: { host: "attacker.example" },
    }, 23333).status, 403);
    assert.strictEqual(validateLocalHttpRequest({
      method: "POST",
      headers: { host: "127.0.0.1:23333", "content-type": "text/plain" },
    }, 23333).status, 415);
  });

  it("allows the normal local hook shape", () => {
    const result = validateLocalHttpRequest({
      method: "POST",
      headers: {
        host: "127.0.0.1:23333",
        "content-type": "application/json; charset=utf-8",
      },
    }, 23333);
    assert.deepStrictEqual(result, { ok: true, status: 200 });
  });
});
