const fs=require('node:fs');const vm=require('node:vm');const assert=require('node:assert/strict');const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'../assets/analytics.js'),'utf8');
function boot({choice=null,gpc=false,dnt=null,host='senrelay.com',id='G-12744VW651'}={}){
 const elements=[],scripts=[],store=new Map();if(choice)store.set('senrelay-analytics-consent-v1',JSON.stringify({choice,at:Date.now()}));
 function element(tag){const e={tag,hidden:false,children:[],listeners:{},setAttribute(){},append(...a){this.children.push(...a)},appendChild(a){this.children.push(a)},addEventListener(k,f){this.listeners[k]=f},focus(){},click(){if(!this.disabled)this.listeners.click?.()}};elements.push(e);return e;}
 const document={documentElement:{lang:'en'},title:'Field Lab Product',referrer:'https://search.example/private/path?email=hidden@example.com',cookie:'',querySelector(){return id?{content:id}:null},createElement:element,body:element('body'),head:{appendChild(e){scripts.push(e)}}};
 const events=[];const window={dispatchEvent(e){events.push(e.type)},addEventListener(){}};let reloads=0;
 const context={document,window,navigator:{globalPrivacyControl:gpc,doNotTrack:dnt},location:{hostname:host,origin:'https://'+host,pathname:'/products/test/',search:'?checkout_id=secret&email=person@example.com',reload(){reloads++}},localStorage:{getItem(k){return store.get(k)||null},setItem(k,v){store.set(k,v)}},Event:class{constructor(type){this.type=type}},Date,URL,Set,Number,JSON};
 vm.runInNewContext(source,context);return{...context,elements,scripts,events,get reloads(){return reloads},button(text){return elements.find(e=>e.textContent===text)},commands(){return(window.dataLayer||[]).filter(e=>typeof e[0]==='string').map(e=>Array.from(e))}};
}
let count=0;function test(name,f){f();count++;console.log('PASS '+name)}
test('unknown consent sends no Google request',()=>{const s=boot();assert.equal(s.scripts.length,0);assert.equal(s.window.gtag,undefined)});
test('rejection never loads GA4',()=>{const s=boot();s.button('Reject analytics').click();assert.equal(s.scripts.length,0)});
test('acceptance loads exactly one GA4 script',()=>{const s=boot();s.button('Allow analytics').click();s.button('Allow analytics').click();assert.equal(s.scripts.length,1)});
test('one page view per consented page',()=>{const s=boot({choice:'granted'});assert.equal(s.commands().filter(c=>c[0]==='event'&&c[1]==='page_view').length,1)});
test('URLs never include query/hash or referrer paths',()=>{const s=boot({choice:'granted'});const view=s.commands().find(c=>c[1]==='page_view')[2];assert.equal(view.page_location,'https://senrelay.com/products/test/');assert.equal(view.page_referrer,'https://search.example/');assert(!JSON.stringify(s.commands()).includes('hidden@example.com'))});
test('advertising permissions stay denied',()=>{const s=boot({choice:'granted'});for(const c of s.commands().filter(c=>c[0]==='consent'))for(const f of ['ad_storage','ad_user_data','ad_personalization'])assert.equal(c[2][f],'denied')});
test('event allowlist drops arbitrary events and fields',()=>{const s=boot({choice:'granted'});s.window.SenrelayAnalytics.track('chat_content',{text:'private'});s.window.SenrelayAnalytics.track('download_click',{email:'private@example.com',value:9,items:[{item_id:'sku',price:9,secret:'private'}]});const commands=JSON.stringify(s.commands());assert(!commands.includes('private'));assert(commands.includes('download_click'))});
test('withdrawal disables sending and reloads page',()=>{const s=boot({choice:'granted'});s.button('Reject analytics').click();assert.equal(s.window['ga-disable-G-12744VW651'],true);assert.equal(s.reloads,1)});
test('Global Privacy Control prevents GA4 loading',()=>{const s=boot({choice:'granted',gpc:true});s.button('Allow analytics').click();assert.equal(s.scripts.length,0)});
test('Do Not Track prevents GA4 loading',()=>{assert.equal(boot({choice:'granted',dnt:'1'}).scripts.length,0)});
test('non-production hostname has no GA controls or loading',()=>{const s=boot({host:'preview.pages.dev',choice:'granted'});assert.equal(s.window.SenrelayAnalytics,undefined);assert.equal(s.scripts.length,0)});
test('missing or malformed ID stays disabled',()=>{for(const id of ['', 'not-an-id'])assert.equal(boot({id,choice:'granted'}).scripts.length,0)});
test('global privacy fields precede Google initialization',()=>{const s=boot({choice:'granted'});const cs=s.commands();const ix=cs.findIndex(c=>c[0]==='set');assert(ix>=0&&ix<cs.findIndex(c=>c[0]==='js'));assert.equal(cs[ix][1].send_page_view,false);assert(!cs[ix][1].page_location.includes('?'));assert.equal(cs[ix][1].page_referrer,'https://search.example/')});
console.log(JSON.stringify({tests:count,passed:count,scope:'local VM regression, not real GA4 receipt'}));
