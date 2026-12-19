const fs=require('fs'), vm=require('vm'), assert=require('assert');
// Synthetic protocol fixture. No private device snapshot or vendor catalog required.
const info=(index,id,vendor,name,color='#060606')=>({
 index,min_temp:190,max_temp:240,filament_id:id,vendor_str:vendor,filament_str:name,color_rgb_str:[color],info_from_rfid:0,read_rfid_state:0
});
const snapshot={
 box_extras:{loaded_slot:'slot16',last_load_slot:'slot16',is_tool_change:0,boxes:[{
  is_online:1,aht20_temp:37,box_target_temp:37,aht20_humidity:24,
  box_inserted_0:1,box_inserted_1:1,box_inserted_2:1,box_inserted_3:1,
  filament_info:[info(0,'QFB53','QIDI','Odorless ABS'),info(1,'QFA90','Generic','PLA'),
   info(2,'QFA91','Generic','PLA+'),info(3,'QFA91','Generic','PLA+')]
 }]},
 multi_color_controller:{operation:{box_button_state:0,operate_state:0,active_slot:"slot16"},
  task:{flow_id:null,current_queue:[],current_step:"",is_paused:false},extra:{filament_info:info(undefined,'QFA00','QIDI','PLA Basic')}}
};
const syntheticCatalog={
 'QIDI PLA Basic':{filament_vendor:'QIDI',filament_id:'QFA00'},
 'QIDI Odorless ABS':{filament_vendor:'QIDI',filament_id:'QFB53'},
 'Generic PLA':{filament_vendor:'Generic',filament_id:'QFA90'},
 'Generic PLA+':{filament_vendor:'Generic',filament_id:'QFA91'}
};
class El {
 constructor(){this.parent=null;this.isConnected=true;}
 contains(t){return t===this;}
 remove(){if(this.parent){this.parent.children=this.parent.children.filter(x=>x!==this);this.parent=null;}}
 get nextElementSibling(){return this.parent?.children[this.parent.children.indexOf(this)+1];}
 after(el){el.remove();let l=this.parent.children;l.splice(l.indexOf(this)+1,0,el);el.parent=this.parent;}
}
const group=new El(), col={children:[group]};group.parent=col;
let instance;
function NativeCard(){}
const thermal={$props:{layoutPath:'dashboard.temperature-card'},$el:{closest:()=>group},constructor:NativeCard};
snapshot.configfile={settings:{extruder:{nozzle_diameter:0.4}}};
snapshot.extruder={target:0};snapshot['filament_switch_sensor filament_switch_sensor']={enabled:true,filament_detected:false};
snapshot.webhooks={state:'ready'};
snapshot.print_stats={state:'standby'};
snapshot.idle_timeout={state:'Ready'};
snapshot.virtual_sdcard={is_active:false};
for(let i=0;i<4;i++) snapshot['box_stepper slot'+i]={runout_button:0,rfid_state:0};
const origin='http://printer.example.test', socketUrl='ws://printer.example.test/websocket';
const localConfig=()=>({apiUrl:origin,socketUrl,instances:[{apiUrl:origin,socketUrl,active:true}]});
const store={state:{socket:{acceptingNotifications:true,apiConnected:true,ready:true,connectionId:42},printer:{printer:snapshot},config:localConfig()},getters:{'socket/getConnectionState':true,'printer/getKlippyConnected':true}};
function h(tag, props, children){if(arguments.length===2){children=props;props={}}return {tag,props,children};}
class FakeVue {
 constructor(opts){this.opts=opts;Object.assign(this,opts.data());instance=this;}
 $mount(){this.$el=new El();return this;}
 $destroy(){this.destroyed=true;}
 vnode(){return this.opts.render.call(this,h);}
}
const sent=[];thermal.$store=store;thermal.sendGcode=cmd=>sent.push(cmd);
let update,unwatched=false,obs,disconnected=false;
const root={$children:[thermal],$store:store,$options:{_base:FakeVue},$watch(read,render){update=()=>render(read(root));update();return()=>{unwatched=true}}};
let confirmResult=true, confirmHook; const window={confirm:()=>{confirmHook?.();return confirmResult}};
const doc={documentElement:new El(),getElementById:()=>({__vue__:root})};
const pending=[];const flush=()=>{let n=0;while(pending.length){assert(++n<20);pending.shift()()}};
let catalogRequests=[];
let timerCallback, tick, failStatus=false, partialStatus=false, statusCalls=0, responseHook;
const ctx={AbortSignal,URL,location:{origin},setInterval:f=>{tick=f;return 1},clearInterval:()=>{},
 fetch:async(url)=>{
  if(url.startsWith('/printer/objects/query?')){
   statusCalls++;
   if(failStatus) throw Error('HTTP unavailable');
   const data=JSON.parse(JSON.stringify(snapshot));
   if(partialStatus) delete data.multi_color_controller.task.flow_id;
   return {ok:true,json:async()=>{responseHook?.();return {result:{status:data}};}};
  }
  catalogRequests.push(url);return {ok:true,json:async()=>syntheticCatalog}
 },window,document:doc,requestAnimationFrame:f=>pending.push(f),setTimeout:f=>{timerCallback=f;return 1},clearTimeout:()=>{},MutationObserver:class{constructor(f){obs=f}observe(){}disconnect(){disconnected=true}}};
vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'q2-box.js'),'utf8'),ctx);
(async()=>{
const wait=()=>new Promise(r=>setImmediate(r));
const poll=async()=>{await tick();await wait();};
flush();await wait();assert.equal(col.children.length,2);
assert.equal(instance.vnode().tag,NativeCard);
assert.equal(instance.vnode().props.props.icon,'$filament');
const text=()=>JSON.stringify(instance.vnode());
assert.match(text(),/37\.0 °C.*24% RH/);
assert.match(text(),/Odorless ABS/);
assert.match(text(),/External spool/);
assert.doesNotMatch(text(),/Box 2/);
function getRFID(v){
 if(!v||typeof v!=='object')return [];
 if(Array.isArray(v))return v.flatMap(getRFID);
 return [...(v.tag==='button'&&v.props?.attrs?.title?.startsWith('Read RFID')?[v]:[]),...getRFID(v.children)];
}
assert.equal(getRFID(instance.vnode()).length,4);
let r=getRFID(instance.vnode())[0];assert.equal(r.props.attrs.disabled,false);
await r.props.on.click();assert.deepEqual(sent,['READ_RFID SLOT=0']);
await r.props.on.click();assert.equal(sent.length,1);
snapshot.box_extras.boxes[0].filament_info[0].read_rfid_state=1;snapshot['box_stepper slot0'].rfid_state=1;update();flush();await poll();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.box_extras.boxes[0].filament_info[0].read_rfid_state=0;snapshot['box_stepper slot0'].rfid_state=0;update();flush();await poll();
assert.match(text(),/reading ended/);
snapshot.print_stats.state='printing';update();flush();await poll();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
await r.props.on.click();assert.equal(sent.length,1);
snapshot.print_stats.state='standby';update();flush();await poll();
snapshot.multi_color_controller.operation.operate_state=1;update();flush();await poll();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.multi_color_controller.operation.operate_state=0;update();flush();await poll();
snapshot.box_extras.boxes[0].box_inserted_0=0;snapshot['box_stepper slot0'].runout_button=1;update();flush();await poll();
assert(getRFID(instance.vnode())[0].props.attrs.disabled);
assert.match(text(),/Input clear/);
await r.props.on.click();assert.equal(sent.length,1);
function find(v,pred){
 if(!v||typeof v!=='object')return [];
 if(Array.isArray(v))return v.flatMap(x=>find(x,pred));
 return [...(pred(v)?[v]:[]),...find(v.children,pred)];
}
const edit=n=>find(instance.vnode(),v=>v.tag==='button'&&v.props?.attrs?.title==='Edit '+n)[0];
const save=()=>find(instance.vnode(),v=>v.tag==='button'&&v.children==='Save')[0];
const change=(label,value)=>find(instance.vnode(),v=>v.tag==='select'&&v.props.attrs['aria-label']===label)[0].props.on.change({target:{value}});
assert(edit('Slot 1').props.attrs.disabled);
assert(!edit('Slot 4').props.attrs.disabled);
await edit('Slot 4').props.on.click();await wait();
assert.equal(instance.edit.id,'QFA91');assert.equal(instance.edit.entries.length,4);
assert.equal(catalogRequests[0],'/assets/q2-filaments/filament-0.4.json');
change('Manufacturer','QIDI');assert.equal(instance.edit.id,'');assert(save().props.attrs.disabled);
assert.equal(sent.length,1);
change('Manufacturer','Generic');change('Material','QFA91');
instance.edit.color='#0000ff';await save().props.on.click();
assert.equal(sent[1],"UPDATE_FILAMENT_INFORMATION SLOT=3 COLOR='0000FF' VENDOR='Generic' FILAMENT='PLA+'");
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.box_extras.boxes[0].filament_info[3].color_rgb_str=['#0000FF'];update();flush();await poll();
assert.match(text(),/confirmed by printer/);
await edit('Slot 4').props.on.click();await wait();
snapshot.box_extras.boxes[0].filament_info[3].color_rgb_str=['#060606'];update();flush();await poll();
await save().props.on.click();assert.equal(sent.length,2);assert.match(text(),/state changed/);
for(const [diameter,count] of [[0.2,4],[0.6,4],[0.8,4]]){
 snapshot.configfile.settings.extruder.nozzle_diameter=diameter;update();flush();await poll();
 await edit('External spool').props.on.click();await wait();assert.equal(instance.edit.entries.length,count);assert.equal(catalogRequests.at(-1),"/assets/q2-filaments/filament-"+diameter.toFixed(1)+".json");
 assert.equal(instance.edit.id,'QFA00');
 find(instance.vnode(),v=>v.tag==='button'&&v.children==='Cancel')[0].props.on.click();
}
snapshot.configfile.settings.extruder.nozzle_diameter=0.4;update();flush();await poll();
await edit('External spool').props.on.click();await wait();
change('Manufacturer','Generic');change('Material','QFA90');
snapshot.print_stats.state='printing';update();flush();await poll();assert(save().props.attrs.disabled);
await save().props.on.click();assert.equal(sent.length,2);
snapshot.print_stats.state='standby';update();flush();await poll();
await edit('External spool').props.on.click();await wait();
change('Manufacturer','Generic');change('Material','QFA90');await save().props.on.click();
assert.match(sent[2],/^UPDATE_FILAMENT_INFORMATION SLOT=16 /);
// Complete synthetic external metadata action; exercise native Box motion with observed flow sequences.
snapshot.multi_color_controller.extra.filament_info=info(undefined,'QFA90','Generic','PLA');
update();flush();await poll();
const operation=snapshot.multi_color_controller.operation, task=snapshot.multi_color_controller.task, b=snapshot.box_extras;
const input=snapshot['filament_switch_sensor filament_switch_sensor'];
const motion=(title)=>find(instance.vnode(),v=>v.tag==='button'&&v.props?.attrs?.title===title)[0];
assert(!motion('Load Slot 4').props.attrs.disabled);
confirmResult=false;await motion('Load Slot 4').props.on.click();assert.equal(sent.length,3);
confirmResult=true;input.filament_detected=true;update();flush();await poll();
assert(motion('Load Slot 4').props.attrs.disabled);await motion('Load Slot 4').props.on.click();assert.equal(sent.length,3);
input.filament_detected=false;input.enabled=false;update();flush();await poll();assert(!motion('Load Slot 4').props.attrs.disabled);
input.filament_detected=true;update();flush();await poll();assert(motion('Load Slot 4').props.attrs.disabled);
input.filament_detected=false;update();flush();await poll();
input.enabled=true;delete snapshot['filament_switch_sensor filament_switch_sensor'];update();flush();await poll();assert(motion('Load Slot 4').props.attrs.disabled);
snapshot['filament_switch_sensor filament_switch_sensor']=input;update();flush();await poll();
confirmHook=()=>{snapshot.print_stats.state='printing'};
await motion('Load Slot 4').props.on.click();assert.equal(sent.length,3);confirmHook=null;
snapshot.print_stats.state='standby';update();flush();await poll();
await motion('Load Slot 4').props.on.click();assert.equal(sent[3],'LOAD_FILAMENT_CONTROL SLOT=3');
await motion('Load Slot 4').props.on.click();assert.equal(sent.length,4);
Object.assign(operation,{box_button_state:1,operate_state:1,active_slot:'slot3'});
Object.assign(task,{flow_id:1,current_queue:['BOX_HEAT','BOX_LOAD','BOX_WIPE'],current_step:'BOX_HEAT'});
update();flush();await poll();assert.match(text(),/BOX_HEAT/);assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.extruder.target=280;task.current_step='BOX_LOAD';b.loaded_slot=b.last_load_slot='slot3';update();flush();await poll();
assert(motion('Unload Slot 4').props.attrs.disabled);assert.equal(instance.pendingSlot,3);
task.current_step='BOX_WIPE';snapshot.extruder.target=0;update();flush();await poll();assert.equal(instance.pendingSlot,3);
Object.assign(operation,{box_button_state:0,operate_state:0,active_slot:'slot16'});
Object.assign(task,{flow_id:null,current_queue:[],current_step:''});
input.filament_detected=true;
// Replay the real browser's partial nested task object while the API remains complete.
store.state.printer.printer={...snapshot,multi_color_controller:{...snapshot.multi_color_controller,task:{current_queue:[],current_step:''}}};
update();flush();await poll();assert.equal(instance.pendingSlot,null);assert.match(text(),/completed according/);
assert(!motion('Unload Slot 4').props.attrs.disabled);assert(motion('Load Slot 2').props.attrs.disabled);
// Full-status query failure must block all writes even if the cached UI was ready.
failStatus=true;await motion('Unload Slot 4').props.on.click();assert.equal(sent.length,4);assert(motion('Unload Slot 4').props.attrs.disabled);
failStatus=false;partialStatus=true;await poll();assert(motion('Unload Slot 4').props.attrs.disabled);
partialStatus=false;await poll();assert(!motion('Unload Slot 4').props.attrs.disabled);
store.state.printer.printer=snapshot;
await motion('Unload Slot 4').props.on.click();assert.equal(sent[4],'UNLOAD_FILAMENT_CONTROL SLOT=3');
Object.assign(operation,{box_button_state:1,operate_state:1,active_slot:'slot3'});
Object.assign(task,{flow_id:3,current_queue:['BOX_HEAT','BOX_CUT','BOX_UNLOAD'],current_step:'BOX_HEAT'});
snapshot.extruder.target=280;update();flush();await poll();task.current_step='BOX_UNLOAD';b.loaded_slot=b.last_load_slot='slot16';update();flush();await poll();
assert.equal(instance.pendingSlot,3);assert(motion('Load Slot 4').props.attrs.disabled);
Object.assign(operation,{box_button_state:0,operate_state:0,active_slot:'slot16'});
Object.assign(task,{flow_id:null,current_queue:[],current_step:''});
snapshot.extruder.target=0;input.filament_detected=false;update();flush();await poll();assert.equal(instance.pendingSlot,null);
// Binding failures must block even stale click callbacks, not just disabled buttons.
const initialCount=sent.length;
const staleClick=motion('Load Slot 4').props.on.click;
const staleRfid=getRFID(instance.vnode())[0].props.on.click;
const staleEdit=edit('Slot 4').props.on.click;
const config=store.state.config;
const socket=store.state.socket;
for(const invalidate of [
 ()=>{config.apiUrl='http://other.example.test'},
 ()=>{config.apiUrl=origin+'/proxy'},
 ()=>{config.socketUrl='ws://other.example.test/websocket'},
 ()=>{config.socketUrl='ws://printer.example.test:81/websocket'},
 ()=>{config.socketUrl='wss://printer.example.test/websocket'},
 ()=>{config.socketUrl=socketUrl+'?different=1'},
 ()=>{config.instances[0].apiUrl='http://other.example.test'},
 ()=>{config.instances[0].socketUrl='ws://other.example.test/websocket'},
 ()=>{config.instances.push({...config.instances[0]})},
 ()=>{config.instances[0].active=false},
 ()=>{delete config.instances},
 ()=>{delete config.apiUrl},
 ()=>{delete socket.connectionId},
 ()=>{socket.connectionId=0},
 ()=>{socket.ready=false},
 ()=>{socket.apiConnected=false},
 ()=>{socket.acceptingNotifications=false},
 ()=>{socket.connecting=true},
 ()=>{socket.disconnecting=true}
]){
 invalidate();
 // Do not deliver a watcher notification before the stale click.
 const calls=statusCalls;
 await staleClick();await staleRfid();await staleEdit();
 assert.equal(sent.length,initialCount);
 assert.equal(statusCalls,calls,'invalid target must not be queried');
 assert(!instance.edit);
 update();flush();await poll();
 assert.match(text(),/Controls blocked/);
 assert(motion('Load Slot 4').props.attrs.disabled);
 assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
 Object.assign(config,localConfig());
 Object.assign(socket,{connectionId:42,ready:true,apiConnected:true,acceptingNotifications:true,connecting:false,disconnecting:false});
 update();flush();await poll();
 assert(!motion('Load Slot 4').props.attrs.disabled);
}
// A new connection during the asynchronous response invalidates the response.
responseHook=()=>{socket.connectionId++;responseHook=null};
await staleClick();assert.equal(sent.length,initialCount);assert.match(text(),/Controls blocked/);
await poll();assert(!motion('Load Slot 4').props.attrs.disabled);
// Switching connection after operator confirmation must require a new confirmation.
confirmHook=()=>{socket.connectionId++};
await staleClick();assert.equal(sent.length,initialCount);confirmHook=null;
await poll();
// Opening an editor on an old connection cannot authorize a later save.
await edit('Slot 4').props.on.click();await wait();
instance.edit.color='#112233';
socket.connectionId++;update();flush();await poll();
assert(save().props.attrs.disabled);
await save().props.on.click();assert.equal(sent.length,initialCount);
assert(!instance.edit);
// A native flow observed on the old connection cannot complete on a new one.
await staleClick();assert.equal(sent.length,initialCount+1);
Object.assign(operation,{box_button_state:1,operate_state:1,active_slot:'slot3'});
Object.assign(task,{flow_id:1,current_queue:['BOX_HEAT'],current_step:'BOX_HEAT'});
update();flush();await poll();
socket.connectionId++;update();flush();
Object.assign(operation,{box_button_state:0,operate_state:0,active_slot:'slot16'});
Object.assign(task,{flow_id:null,current_queue:[],current_step:''});
b.loaded_slot=b.last_load_slot='slot3';input.filament_detected=true;
await poll();
assert.equal(instance.pendingSlot,3);
assert.match(text(),/connection changed during request/);
assert.doesNotMatch(text(),/completed according/);
assert(motion('Unload Slot 4').props.attrs.disabled);
await motion('Unload Slot 4').props.on.click();assert.equal(sent.length,initialCount+1);
// Simulate an explicit page reload after local physical verification.
const reload=async()=>{
 window.q2BoxPreviewRemove();
 vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'q2-box.js'),'utf8'),ctx);
 flush();await wait();
};
b.loaded_slot=b.last_load_slot='slot16';input.filament_detected=false;
await reload();
assert(!motion('Load Slot 4').props.attrs.disabled);
// Pending RFID/material results cannot be accepted from a replacement connection.
await getRFID(instance.vnode())[3].props.on.click();
assert.equal(sent.at(-1),'READ_RFID SLOT=3');
snapshot.box_extras.boxes[0].filament_info[3].read_rfid_state=1;
snapshot['box_stepper slot3'].rfid_state=1;update();flush();await poll();
socket.connectionId++;
snapshot.box_extras.boxes[0].filament_info[3].read_rfid_state=0;
snapshot['box_stepper slot3'].rfid_state=0;update();flush();await poll();
timerCallback();assert.equal(instance.pendingSlot,3);
assert.doesNotMatch(text(),/reading ended/);
await reload();
await edit('Slot 4').props.on.click();await wait();
instance.edit.color='#112233';await save().props.on.click();
assert.match(sent.at(-1),/^UPDATE_FILAMENT_INFORMATION SLOT=3 /);
socket.connectionId++;
snapshot.box_extras.boxes[0].filament_info[3].color_rgb_str=['#112233'];
update();flush();await poll();timerCallback();
assert.equal(instance.pendingSlot,3);
assert.doesNotMatch(text(),/confirmed by printer/);
await reload();
// A request that never reaches observed flow remains locked on timeout.
await motion('Load Slot 4').props.on.click();assert.equal(sent.at(-1),'LOAD_FILAMENT_CONTROL SLOT=3');timerCallback();
assert.equal(instance.pendingSlot,3);assert.match(text(),/Controls locked/);
assert(motion('Load Slot 4').props.attrs.disabled);
let button=instance.vnode().props.scopedSlots['collapse-button']();button.props.on.click();
assert(instance.collapsed);assert.match(text(),/"display":"none"/);
snapshot.box_extras.loaded_slot='slot1'; update();flush();await poll();
assert.match(text(),/Loaded/);
store.getters['socket/getConnectionState']=false;update();flush();await poll();
assert.match(text(),/Disconnected/);assert.doesNotMatch(text(),/Loaded/);
store.state.config.layoutMode=true;update();flush();await poll();assert.equal(col.children.length,1);assert(instance.destroyed);
store.state.config.layoutMode=false;update();flush();await poll();assert.equal(col.children.length,2);
root.$children=[];obs([{target:col}]);flush();assert.equal(col.children.length,1);assert(instance.destroyed);
root.$children=[thermal];obs([{target:col}]);flush();assert.equal(col.children.length,2);
window.q2BoxPreviewRemove();assert.equal(col.children.length,1);assert(unwatched&&disconnected);
console.log('PASS: local API/socket/instance binding, invalid targets, connection changes during response/confirmation/editor/native flow; full-status query with partial Vuex task replay, failed/incomplete HTTP blocking, load/unload observed-flow replay, duplicate lock, confirmation cancellation and recheck, external sensor guard, timeout lock; material edit, vendor reset, catalogs, confirmation, stale state, busy guards, external mock; native component selection, synthetic data, collapse, disconnect, route/layout cleanup');

})().catch(e=>{console.error(e);process.exitCode=1});
