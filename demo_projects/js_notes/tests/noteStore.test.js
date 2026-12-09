import test from "node:test";
import assert from "node:assert/strict";

import { NoteStore, summarize } from "../src/noteStore.js";

class MemoryStorage {
  constructor() {
    this.notes = [];
  }
  load() {
    return this.notes;
  }
  save(notes) {
    this.notes = notes;
  }
}

test("add and list notes", () => {
  const store = new NoteStore(new MemoryStorage());
  store.add("购物清单", "牛奶");
  assert.equal(store.list().length, 1);
});

test("summarize truncates content", () => {
  const text = summarize({ title: "标题", content: "a".repeat(100) });
  assert.ok(text.length < 60);
});
