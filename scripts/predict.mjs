// Run the frozen scanner without consulting reference CSVs or statement values.
import {readFileSync} from 'node:fs';
import {build} from '../web/node_modules/esbuild/lib/main.js';
const artifact=await build({entryPoints:["web/app/scan.ts"],bundle:true,write:false,format:"esm"});
const {scan}=await import("data:text/javascript;base64,"+Buffer.from(artifact.outputFiles[0].contents).toString("base64"));
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const metricNames=new Set(["RevenueFromContractWithCustomerExcludingAssessedTax","Revenues","SalesRevenueNet"]);
const extra=read('validation/external/inputs.json').map(({year,issuer})=>{
 const rows=scan(issuer,issuer.ticker).rows.filter(r=>metricNames.has(r.concept)&&r.unit==='USD'&&+r.next_end.slice(0,4)===year);
 return {ticker:issuer.ticker,year,rows};
});
const panel=read('data/universe.json').map(d=>scan(d,d.ticker));
process.stdout.write(JSON.stringify({panel,extra}));
