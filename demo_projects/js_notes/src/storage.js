import { readFileSync, writeFileSync } from "node:fs";

/**
 * 基于 JSON 文件的简易存储。
 */
export class JsonStorage {
  constructor(filePath = "notes.json") {
    this.filePath = filePath;
  }

  load() {
    try {
      const raw = readFileSync(this.filePath, "utf8");
      const data = JSON.parse(raw);
      return Array.isArray(data) ? data : [];
    } catch {
      return [];
    }
  }

  save(notes) {
    writeFileSync(this.filePath, JSON.stringify(notes, null, 2), "utf8");
  }
}
