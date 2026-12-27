const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync('integrations/chatgpt-firefox/content.js','utf8');
function harness(){
 let running=false,node={getAttribute:()=>'old',querySelector:()=>true}, callback, now=0, seq=0;
 const messages=[],timers=new Map(),location={pathname:"/c/example"};
 const ctx={document:{querySelector:()=>running?{}:null,querySelectorAll:()=>node?[node]:[],documentElement:{},addEventListener:(_,fn)=>{ctx.click=fn}},location,Element:class {},crypto:{randomUUID:()=>'aaaa-bbbb'},browser:{runtime:{sendMessage:m=>{messages.push(m);return Promise.resolve()}}},MutationObserver:class{constructor(fn){callback=fn}observe(){}},setTimeout:(f,n)=>{const id=++seq;timers.set(id,{f,t:now+n});return id},clearTimeout:id=>timers.delete(id)};
 vm.runInNewContext(code,ctx);
 function advance(ms){let end=now+ms;while(true){let first=[...timers].filter(([_,x])=>x.t<=end).sort((a,b)=>a[1].t-b[1].t)[0];if(!first)break;timers.delete(first[0]);now=first[1].t;first[1].f()}now=end;}
 function set(state,id){running=state;if(id!==undefined)node=id?{getAttribute:()=>id,querySelector:()=>true}:null;callback();advance(250)}
 return {set,advance,messages,location,stopClick:()=>ctx.click({target:Object.assign(new ctx.Element(),{closest:()=>true})})};
}
let h=harness();h.set(true);h.set(false,"new");h.advance(2000);assert.equal(h.messages.length,1);assert.deepEqual(Object.keys(h.messages[0]).sort(),["key","type"]);
h=harness();h.set(true);h.set(false);h.advance(2000);assert.equal(h.messages.length,0);
h=harness();h.set(true);h.stopClick();h.set(false,"new");h.advance(2000);assert.equal(h.messages.length,0);
h=harness();h.set(true);h.location.pathname="/c/different";h.set(false,"new");h.advance(2000);assert.equal(h.messages.length,0);
h=harness();h.set(true);h.set(false,"new");h.set(true);h.advance(2000);assert.equal(h.messages.length,0);h.set(false,"new");h.advance(2000);assert.equal(h.messages.length,1);
console.log("5 ChatGPT observer tests passed");
