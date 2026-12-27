import assert from "node:assert/strict";
import test from "node:test";
import { chatSession, pauseSession } from "./api.js";

test("duplicate submissions share a request until settlement, pause remains available", async t => {
  const fetch = t.mock.method(globalThis, "fetch", async () => Response.json({}));
  const first = chatSession("a", "hello");
  assert.equal(first, chatSession("a", "hello"));
  await Promise.all([first, pauseSession("a"), chatSession("b", "hello")]);
  assert.equal(fetch.mock.callCount(), 3);
  await chatSession("a", "hello");
  assert.equal(fetch.mock.callCount(), 4);
});

test("failure releases the request", async t => {
  const fetch = t.mock.method(globalThis, "fetch", async () => Response.json({}, { status: 500 }));
  await assert.rejects(chatSession("a", "hello"));
  await assert.rejects(chatSession("a", "hello"));
  assert.equal(fetch.mock.callCount(), 2);
});
