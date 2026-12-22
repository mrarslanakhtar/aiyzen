#!/usr/bin/env node
// extract_calls.js - AST extraction of HTTP call sites from JS files.
// usage: node extract_calls.js <dir> [<dir>...]
// Prints one JSON line per call site: {file, callee, method, url, headers[], bodyKeys[]}
// Unparseable files print {file, parse_error}. Nothing is modified.
const fs = require("fs");
const path = require("path");
const acorn = require("acorn");
const walk = require("acorn-walk");

const HTTP_CALLEES = new Set(["fetch", "axios", "$http", "http", "got", "request", "superagent", "ky"]);
const HTTP_METHODS = new Set(["get", "post", "put", "patch", "delete", "head", "options", "request"]);

function str(node) {
  if (!node) return null;
  if (node.type === "Literal" && typeof node.value === "string") return node.value;
  if (node.type === "TemplateLiteral") {
    return node.quasis.map((q) => q.value.cooked || "").join("${}");
  }
  if (node.type === "BinaryExpression" && node.operator === "+") {
    return [str(node.left), str(node.right)].filter(Boolean).join("");
  }
  return null;
}

function propName(n) {
  if (!n) return null;
  if (n.type === "Identifier") return n.name;
  if (n.type === "Literal") return String(n.value);
  return null;
}

function objectKeys(obj) {
  const out = { keys: [], headers: [] };
  if (!obj || obj.type !== "ObjectExpression") return out;
  for (const p of obj.properties) {
    const k = propName(p.key);
    if (!k) continue;
    out.keys.push(k);
    if (k.toLowerCase() === "headers" && p.value && p.value.type === "ObjectExpression") {
      for (const h of p.value.properties) {
        const hk = propName(h.key);
        if (hk) out.headers.push(hk.toLowerCase());
      }
    }
  }
  return out;
}

function fileList(target) {
  const st = fs.statSync(target);
  if (st.isFile()) return [target];
  return fs.readdirSync(target).filter((f) => /\.(m?js|jsx|ts|tsx)$/.test(f)).map((f) => path.join(target, f));
}

for (const dir of process.argv.slice(2)) {
  for (const file of fileList(dir)) {
    let ast;
    const code = fs.readFileSync(file, "utf8");
    try {
      ast = acorn.parse(code, { ecmaVersion: "latest", sourceType: "module", allowHashBang: true, locations: false });
    } catch (e1) {
      try {  // classic script (with statements, top-level return)
        ast = acorn.parse(code, { ecmaVersion: "latest", sourceType: "script", allowHashBang: true,
                                  allowReturnOutsideFunction: true, allowAwaitOutsideFunction: true, locations: false });
      } catch (e2) {
        console.log(JSON.stringify({ file, parse_error: String(e2.message).slice(0, 120) }));
        continue;
      }
    }
    walk.simple(ast, {
      CallExpression(node) {
        const c = node.callee;
        let callee = null, method = null;
        if (c.type === "Identifier" && HTTP_CALLEES.has(c.name)) callee = c.name;
        else if (c.type === "MemberExpression") {
          const base = propName(c.object);
          const prop = propName(c.property);
          if (base && HTTP_CALLEES.has(base) && prop && HTTP_METHODS.has(prop)) { callee = base; method = prop.toUpperCase(); }
          else if (base === "XMLHttpRequest" && prop === "open") { callee = "xhr"; method = str(node.arguments[0]); }
        }
        if (!callee) return;
        let url = null, headers = [], bodyKeys = [];
        if (callee === "xhr") {
          url = str(node.arguments[1]);
        } else {
          url = str(node.arguments[0]);
          const isBodyArg = callee !== "fetch" && method && method !== "GET" && method !== "HEAD";
          const opts = isBodyArg ? node.arguments[2] : node.arguments[1];
          if (isBodyArg) bodyKeys = objectKeys(node.arguments[1]).keys;
          if (opts && opts.type === "ObjectExpression") {
            const o = objectKeys(opts);
            for (const p of opts.properties) {
              const k = propName(p.key);
              if (k === "method") method = (str(p.value) || method || "").toUpperCase() || method;
              if (k === "headers" && p.value.type === "ObjectExpression")
                for (const h of p.value.properties) { const hk = propName(h.key); if (hk) headers.push(hk.toLowerCase()); }
              if ((k === "body" || k === "data") && p.value.type === "ObjectExpression")
                bodyKeys = objectKeys(p.value).keys;
            }
            headers = [...new Set([...headers, ...o.headers])];
          }
        }
        if (!url) return;  // a call we cannot attribute to a URL is not a signal
        console.log(JSON.stringify({ file, callee, method: method || "GET", url: url || "", headers: [...new Set(headers)].sort(), bodyKeys: [...new Set(bodyKeys)].sort() }));
      },
    });
  }
}
