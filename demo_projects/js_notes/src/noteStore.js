/**
 * 笔记数据仓库。
 */
export class NoteStore {
  constructor(storage) {
    this.storage = storage;
    this.notes = storage.load();
  }

  add(title, content = "") {
    const note = {
      id: String(Date.now()),
      title,
      content,
      createdAt: new Date().toISOString(),
    };
    this.notes.push(note);
    this.storage.save(this.notes);
    return note;
  }

  list() {
    return [...this.notes];
  }

  remove(id) {
    this.notes = this.notes.filter((note) => note.id !== id);
    this.storage.save(this.notes);
  }
}

export function summarize(note) {
  return `${note.title}: ${note.content.slice(0, 24)}`;
}
