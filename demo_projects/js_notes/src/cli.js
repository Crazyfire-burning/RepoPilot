import { NoteStore } from "./noteStore.js";
import { JsonStorage } from "./storage.js";

/**
 * 命令行帮助（示例）。
 */
export function runCli(argv) {
  const store = new NoteStore(new JsonStorage());
  const command = argv[2] || "list";
  if (command === "add") {
    store.add(argv[3] || "未命名", argv.slice(4).join(" "));
    return "已添加";
  }
  return store.list().map((note) => note.title).join("\n");
}
