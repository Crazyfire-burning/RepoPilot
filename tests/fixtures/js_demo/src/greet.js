/**
 * 问候模块。
 */
export function greet(name) {
  return `Hello, ${name}!`;
}

export class Greeter {
  constructor(name) {
    this.name = name;
  }

  hello() {
    return greet(this.name);
  }
}
