// A loopback-only, three-command test peer. It neither evaluates incoming code nor navigates anywhere.
const http = require("http");
const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const [directory, report] = process.argv.slice(2);
const endpoint = "/fixture/" + crypto.randomBytes(16).toString("hex");
const seen = { navigated:false, readyChecks:0, submitted:false, closed:false };
const server = http.createServer((req,res) => {
    if (req.url !== "/json/list") { res.writeHead(404).end(); return; }
    res.setHeader("Content-Type","application/json");
    res.end(JSON.stringify([{ type:"page", webSocketDebuggerUrl:"ws://127.0.0.1:"+server.address().port+endpoint }]));
});
server.on("upgrade",(req,socket,head) => {
    if (req.url!==endpoint || !req.headers["sec-websocket-key"]) { socket.destroy(); return; }
    const accept=crypto.createHash("sha1").update(req.headers["sec-websocket-key"]+"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest("base64");
    socket.write("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: "+accept+"\r\n\r\n");
    let pending=Buffer.alloc(0), fragmented="";
    function receive(chunk) {
        pending=Buffer.concat([pending,chunk]);
        if (pending.length>65536) { socket.destroy(); return; }
        while(pending.length>=2) {
            const opcode=pending[0]&15, final=(pending[0]&128)!==0;
            let length=pending[1]&127, offset=2;
            if(!(pending[1]&128) || length===127) { socket.destroy();return; }
            if(length===126){if(pending.length<4)return;length=pending.readUInt16BE(2);offset=4;}
            if(pending.length<offset+4+length)return;
            const mask=pending.subarray(offset,offset+4),payload=Buffer.from(pending.subarray(offset+4,offset+4+length));
            pending=pending.subarray(offset+4+length);
            for(let i=0;i<payload.length;i++)payload[i]^=mask[i%4];
            if(opcode===8){socket.end();return;}
            if(opcode!==1 && opcode!==0){socket.destroy();return;}
            fragmented+=payload.toString("utf8");
            if(!final)continue;
            const msg=JSON.parse(fragmented); fragmented="";
            let reply={id:msg.id,result:{}};
            if(msg.method==="Page.navigate"){
                seen.navigated=msg.params.url==="http://172.30.21.100/tpl/whut/login.html?acip=fixture&ip=fixture";
                if(!seen.navigated)reply={id:msg.id,error:{code:-1,message:"unexpected fixture URL"}};
            }else if(msg.method==="Runtime.evaluate"){
                const text=msg.params.expression;
                let value=false;
                if(seen.navigated && text.includes("return Boolean(findLoginForm(")){
                    value=++seen.readyChecks>=2;
                }else if(seen.navigated && seen.readyChecks>=2 && text.includes("form.submit.click()") &&
                         text.includes("transport-fixture") && text.includes("fixture-only-password")){
                    seen.submitted=value=true;
                }
                reply.result={result:{type:"boolean",value}};
            }else if(msg.method==="Browser.close"){
                seen.closed=true;fs.writeFileSync(report,JSON.stringify(seen));
            }else reply={id:msg.id,error:{code:-1,message:"unknown fixture method"}};
            const raw=Buffer.from(JSON.stringify(reply));
            if(raw.length>=126)throw Error("fixture response outside expected range");
            socket.write(Buffer.concat([Buffer.from([129,raw.length]),raw]));
            if(seen.closed){socket.end();server.close();return;}
        }
    }
    socket.on("error",()=>{});socket.on("data",receive); if(head.length)receive(head);
});
const limit=setTimeout(()=>process.exit(3),22000);limit.unref();
server.listen(0,"127.0.0.1",()=>fs.writeFileSync(path.join(directory,"DevToolsActivePort"),String(server.address().port)+"\n"+endpoint));
