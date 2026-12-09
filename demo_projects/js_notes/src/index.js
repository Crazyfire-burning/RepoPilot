import { NoteStore, summarize } from "./noteStore.js";
import { JsonStorage } from "./storage.js";

/**
 * 应用入口。
 */
function main() {
  const store = new NoteStore(new JsonStorage());
  store.add("第一条笔记", "RepoPilot 项目理解示例");
  const notes = store.list();
  console.log(`共有 ${notes.length} 条笔记`);
  for (const note of notes) {
    console.log(summarize(note));
  }
}

main();
