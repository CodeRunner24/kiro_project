// Logic check with a small DOM stub; this is not browser/render validation.
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const source=fs.readFileSync(require('node:path').join(__dirname,'RESULTS.html'),'utf8');
const script=source.match(/<script>([\s\S]*?)<\/script>/)[1];
const ctx=new Proxy({}, {get:()=>()=>{}});
const nodes={};
for(const id of ['trial','frame','replay','state','play']) nodes[id]={value:0,max:0,children:[],
    appendChild(x){this.children.push(x)},getContext(){return ctx}};
let tick;
const sandbox={document:{getElementById:id=>nodes[id],createElement:()=>({})},setInterval:fn=>tick=fn};
vm.runInNewContext(script,sandbox);
assert.equal(nodes.trial.children.length,7);
assert.match(nodes.state.textContent,/XYZ/);
const initial=nodes.state.textContent;
nodes.play.onclick();tick();
assert.notEqual(nodes.state.textContent,initial);
nodes.trial.value=5;nodes.trial.onchange();
nodes.frame.value=nodes.frame.max;nodes.frame.oninput();
assert.match(nodes.state.textContent,/fall/);
console.log('Report JS logic passed: 7 trials, playback advances, broken bridge ends in fall. Browser rendering not verified.');
