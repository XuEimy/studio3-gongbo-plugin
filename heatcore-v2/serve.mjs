import http from 'node:http';
import { createReadStream } from 'node:fs';
import { stat } from 'node:fs/promises';
import { resolve, dirname, extname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawn } from 'node:child_process';

const root=resolve(dirname(fileURLToPath(import.meta.url)),'dist');
const port=Number(process.env.HEATCORE_PORT||4173);
const types={'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json; charset=utf-8','.geojson':'application/geo+json; charset=utf-8','.woff':'font/woff','.woff2':'font/woff2','.svg':'image/svg+xml','.png':'image/png'};
const server=http.createServer(async(req,res)=>{
  try{
    const url=new URL(req.url,'http://localhost');
    const path=resolve(root,'.'+decodeURIComponent(url.pathname==='/'?'/index.html':url.pathname));
    if(!path.startsWith(root+sep)){res.writeHead(403);res.end('Forbidden');return;}
    const info=await stat(path);if(!info.isFile())throw new Error('Not a file');
    res.writeHead(200,{'Content-Type':types[extname(path)]||'application/octet-stream','Content-Length':info.size});
    createReadStream(path).pipe(res);
  }catch{res.writeHead(404);res.end('File not found. Run npm run build first.');}
});
server.on('error',err=>{console.error(err.code==='EADDRINUSE'?`端口${port}已在使用。请打开 http://127.0.0.1:${port}`:err.message);process.exitCode=1;});
server.listen(port,'127.0.0.1',()=>{
  const url=`http://127.0.0.1:${port}`;
  console.log(`工博热芯 · 嘉定能源沙盘\n${url}\n按 Ctrl+C 结束展示服务。`);
  if(process.argv.includes('--open')){
    const command=process.platform==='darwin'?'open':process.platform==='win32'?'explorer':'xdg-open';
    const child=spawn(command,[url],{stdio:'ignore',detached:true});child.on('error',()=>{});child.unref();
  }
});
