// Exercise the exact page code shipped in the WHUT adapter without a browser or network.
const assert = require("assert").strict;
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const source = fs.readFileSync(process.argv[2] || path.join(__dirname, "..", "Whut-Portal.ps1"), "utf8");
function snippet(name) {
    const match = source.match(new RegExp("\\$" + name + " = @'\\r?\\n([\\s\\S]*?)\\r?\\n'@"));
    assert.ok(match, "missing " + name);
    return match[1];
}
const formCode = snippet("findForm");
const submitCode = snippet("click");
const origin = "http://172.30.21.100";
const pathname = "/tpl/whut/login.html";
const expected = origin + pathname;
const values = { account: "fixture-user", password: 'local "dummy" 密码' };

function check(options, shouldSubmit) {
    const events = [];
    const controls = {};
    for (const key of ["username", "password", "login-account", "codeNumber"]) {
        controls[key] = {
            value: "", type: key === "password" ? "password" : "text", hidden: key === "codeNumber",
            getClientRects() { return this.hidden ? [] : [{}]; },
            dispatchEvent(event) { events.push([key, event.type]); },
            click() { events.push([key, "click"]); }
        };
    }
    if (options.captcha) controls.codeNumber.hidden = false;
    if (options.missing) delete controls[options.missing];
    if (options.hidden) controls[options.hidden].hidden = true;
    if (options.plain) controls.password.type = "text";
    const context = {
        location: {origin:options.origin || origin, pathname:options.path || pathname},
        document: {getElementById: id => controls[id]},
        window: {checkForm: options.noHandler ? undefined : () => true},
        getComputedStyle: () => ({visibility:"visible"}), Event: class { constructor(type) { this.type=type; } },
        expected, values
    };
    const result=vm.runInNewContext(formCode+"\n(function(expected,values){"+submitCode+"})(expected,values)",context);
    assert.equal(result,shouldSubmit);
    if (shouldSubmit) {
        assert.equal(controls.username.value,values.account);
        assert.equal(controls.password.value,values.password);
        assert.deepEqual(events,[["username","input"],["password","input"],["login-account","click"]]);
    } else {
        assert.deepEqual(events,[]);
        if (controls.username) assert.equal(controls.username.value,"");
    }
}
check({},true);
for (const options of [{origin:"http://example.invalid"},{path:"/different"},{captcha:true},{missing:"password"},
        {hidden:"login-account"},{plain:true},{noHandler:true}]) check(options,false);
console.log("PASS portal form fill and click, seven origin/form/captcha refusal cases");
