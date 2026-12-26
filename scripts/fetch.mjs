import fs from 'node:fs';
const [url, target, agent, limitArg] = process.argv.slice(2);
// A broken or hostile server must not exhaust memory or disk in an unattended run.
const limit = Number(limitArg || 64_000_000);
try {
 const r=await fetch(url,{headers:{'User-Agent':agent},signal:AbortSignal.timeout(45000)});
 if (Number(r.headers.get('content-length'))>limit) throw new Error(`response exceeds ${limit} bytes`);
 const chunks=[];
 let size=0;
 if (r.body) for await (const chunk of r.body) {
  size+=chunk.length;
  if (size>limit) throw new Error(`response exceeds ${limit} bytes`);
  chunks.push(chunk);
 }
 fs.writeFileSync(target,Buffer.concat(chunks));
 console.log(JSON.stringify({status:r.status,url:r.url,headers:Object.fromEntries(r.headers)}));
} catch(e) { console.error(String(e)); process.exitCode=1; }
