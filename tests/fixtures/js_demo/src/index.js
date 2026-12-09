import { greet, Greeter } from "./greet.js";

const greeter = new Greeter("RepoPilot");
console.log(greeter.hello());
console.log(greet("world"));
