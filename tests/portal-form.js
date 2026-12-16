const assert = require("node:assert/strict");
const vm = require("node:vm");
const source = require("node:fs").readFileSync(require("node:path").join(__dirname, "../portable/portal.py"), "utf8");
const form = source.match(/FORM = """([\s\S]*?)"""/)[1];
const origin = "http://172.30.21.100";
const pathname = "/tpl/whut/login.html";
for (const variant of ["ok", "origin", "code", "path", "password", "disabled", "form"]) {
  let clicks = 0;
  const elements = {};
  for (const id of ["username", "password", "login-account", "codeNumber"]) {
    elements[id] = {
      type: variant === "password" ? "text" : id,
      disabled: variant === "disabled",
      dispatchEvent() {}, click() { clicks++; },
      getClientRects: () => id === "codeNumber" && variant !== "code" ? [] : [{}]
    };
  }
  const env = {
    window: variant === "form" ? {} : { checkForm() {} },
    location: { origin: variant === "origin" ? "https://example.invalid" : origin,
                pathname: variant === "path" ? "/other" : pathname },
    document: { getElementById: id => elements[id] },
    getComputedStyle: () => ({ visibility:"visible" }), Event: class {}
  };
  const submit = vm.runInNewContext(form, env);
  assert.equal(submit(origin + pathname, null), variant === "ok");
  assert.equal(clicks, 0);
  assert.equal(submit(origin + pathname, ["test", "dummy"]), variant === "ok");
  assert.equal(clicks, variant === "ok" ? 1 : 0);
  assert.equal(elements.password.value, variant === "ok" ? "dummy" : undefined);
}
console.log("PASS isolated form checks");
