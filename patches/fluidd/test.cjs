const fs=require('fs'), vm=require('vm'), assert=require('assert');
// Synthetic protocol fixture. No private device snapshot or vendor catalog required.
const info=(index,id,vendor,name,color='#060606')=>({
 index,filament_id:id,vendor_str:vendor,filament_str:name,color_rgb_str:[color],info_from_rfid:0,read_rfid_state:0
});
const snapshot={
 box_extras:{loaded_slot:'slot16',is_tool_change:0,boxes:[{
  is_online:1,aht20_temp:37,box_target_temp:37,aht20_humidity:24,
  box_inserted_0:1,box_inserted_1:1,box_inserted_2:1,box_inserted_3:1,
  filament_info:[info(0,'QFB53','QIDI','Odorless ABS'),info(1,'QFA90','Generic','PLA'),
   info(2,'QFA91','Generic','PLA+'),info(3,'QFA91','Generic','PLA+')]
 }]},
 multi_color_controller:{operation:{box_button_state:0,operate_state:0},
  task:{flow_id:null,current_queue:[],is_paused:false},extra:{filament_info:info(undefined,'QFA00','QIDI','PLA Basic')}}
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
snapshot.webhooks={state:'ready'};
snapshot.print_stats={state:'standby'};
snapshot.idle_timeout={state:'Ready'};
snapshot.virtual_sdcard={is_active:false};
for(let i=0;i<4;i++) snapshot['box_stepper slot'+i]={runout_button:0,rfid_state:0};
const store={state:{socket:{acceptingNotifications:true},printer:{printer:snapshot},config:{}},getters:{'socket/getConnectionState':true,'printer/getKlippyConnected':true}};
function h(tag, props, children){if(arguments.length===2){children=props;props={}}return {tag,props,children};}
class FakeVue {
 constructor(opts){this.opts=opts;Object.assign(this,opts.data());instance=this;}
 $mount(){this.$el=new El();return this;}
 $destroy(){this.destroyed=true;}
 vnode(){return this.opts.render.call(this,h);}
}
const sent=[];thermal.$store=store;thermal.sendGcode=cmd=>sent.push(cmd);
let update,unwatched=false,obs,disconnected=false;
const root={$children:[thermal],$store:store,$options:{_base:FakeVue},$watch(read,render){update=()=>render(read());update();return()=>{unwatched=true}}};
const window={};
const doc={documentElement:new El(),getElementById:()=>({__vue__:root})};
const pending=[];const flush=()=>{let n=0;while(pending.length){assert(++n<20);pending.shift()()}};
let catalogRequests=[];
const ctx={fetch:async(url)=>{catalogRequests.push(url);return {ok:true,json:async()=>syntheticCatalog}},window,document:doc,requestAnimationFrame:f=>pending.push(f),setTimeout:()=>1,clearTimeout:()=>{},MutationObserver:class{constructor(f){obs=f}observe(){}disconnect(){disconnected=true}}};
vm.runInNewContext(fs.readFileSync(require('path').join(__dirname,'q2-box.js'),'utf8'),ctx);
flush();assert.equal(col.children.length,2);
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
r.props.on.click();assert.deepEqual(sent,['READ_RFID SLOT=0']);
r.props.on.click();assert.equal(sent.length,1);
snapshot.box_extras.boxes[0].filament_info[0].read_rfid_state=1;snapshot['box_stepper slot0'].rfid_state=1;update();flush();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.box_extras.boxes[0].filament_info[0].read_rfid_state=0;snapshot['box_stepper slot0'].rfid_state=0;update();flush();
assert.match(text(),/reading ended/);
snapshot.print_stats.state='printing';update();flush();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
r.props.on.click();assert.equal(sent.length,1);
snapshot.print_stats.state='standby';update();flush();
snapshot.multi_color_controller.operation.operate_state=1;update();flush();
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.multi_color_controller.operation.operate_state=0;update();flush();
snapshot.box_extras.boxes[0].box_inserted_0=0;snapshot['box_stepper slot0'].runout_button=1;update();flush();
assert(getRFID(instance.vnode())[0].props.attrs.disabled);
assert.match(text(),/Input clear/);
r.props.on.click();assert.equal(sent.length,1);
(async()=>{
function find(v,pred){
 if(!v||typeof v!=='object')return [];
 if(Array.isArray(v))return v.flatMap(x=>find(x,pred));
 return [...(pred(v)?[v]:[]),...find(v.children,pred)];
}
const edit=n=>find(instance.vnode(),v=>v.tag==='button'&&v.props?.attrs?.title==='Edit '+n)[0];
const save=()=>find(instance.vnode(),v=>v.tag==='button'&&v.children==='Save')[0];
const change=(label,value)=>find(instance.vnode(),v=>v.tag==='select'&&v.props.attrs['aria-label']===label)[0].props.on.change({target:{value}});
const wait=()=>new Promise(r=>setImmediate(r));
assert(edit('Slot 1').props.attrs.disabled);
assert(!edit('Slot 4').props.attrs.disabled);
edit('Slot 4').props.on.click();await wait();
assert.equal(instance.edit.id,'QFA91');assert.equal(instance.edit.entries.length,4);
assert.equal(catalogRequests[0],'/assets/q2-filaments/filament-0.4.json');
change('Manufacturer','QIDI');assert.equal(instance.edit.id,'');assert(save().props.attrs.disabled);
assert.equal(sent.length,1);
change('Manufacturer','Generic');change('Material','QFA91');
instance.edit.color='#0000ff';save().props.on.click();
assert.equal(sent[1],"UPDATE_FILAMENT_INFORMATION SLOT=3 COLOR='0000FF' VENDOR='Generic' FILAMENT='PLA+'");
assert(getRFID(instance.vnode()).every(x=>x.props.attrs.disabled));
snapshot.box_extras.boxes[0].filament_info[3].color_rgb_str=['#0000FF'];update();flush();
assert.match(text(),/confirmed by printer/);
edit('Slot 4').props.on.click();await wait();
snapshot.box_extras.boxes[0].filament_info[3].color_rgb_str=['#060606'];update();flush();
save().props.on.click();assert.equal(sent.length,2);assert.match(text(),/state changed/);
for(const [diameter,count] of [[0.2,4],[0.6,4],[0.8,4]]){
 snapshot.configfile.settings.extruder.nozzle_diameter=diameter;update();flush();
 edit('External spool').props.on.click();await wait();assert.equal(instance.edit.entries.length,count);assert.equal(catalogRequests.at(-1),"/assets/q2-filaments/filament-"+diameter.toFixed(1)+".json");
 assert.equal(instance.edit.id,'QFA00');
 find(instance.vnode(),v=>v.tag==='button'&&v.children==='Cancel')[0].props.on.click();
}
snapshot.configfile.settings.extruder.nozzle_diameter=0.4;update();flush();
edit('External spool').props.on.click();await wait();
change('Manufacturer','Generic');change('Material','QFA90');
snapshot.print_stats.state='printing';update();flush();assert(save().props.attrs.disabled);
save().props.on.click();assert.equal(sent.length,2);
snapshot.print_stats.state='standby';update();flush();
edit('External spool').props.on.click();await wait();
change('Manufacturer','Generic');change('Material','QFA90');save().props.on.click();
assert.match(sent[2],/^UPDATE_FILAMENT_INFORMATION SLOT=16 /);
let button=instance.vnode().props.scopedSlots['collapse-button']();button.props.on.click();
assert(instance.collapsed);assert.match(text(),/"display":"none"/);
snapshot.box_extras.loaded_slot='slot1'; update();flush();
assert.match(text(),/Loaded/);
store.getters['socket/getConnectionState']=false;update();flush();
assert.match(text(),/Disconnected/);assert.doesNotMatch(text(),/Loaded/);
store.state.config.layoutMode=true;update();flush();assert.equal(col.children.length,1);assert(instance.destroyed);
store.state.config.layoutMode=false;update();flush();assert.equal(col.children.length,2);
root.$children=[];obs([{target:col}]);flush();assert.equal(col.children.length,1);assert(instance.destroyed);
root.$children=[thermal];obs([{target:col}]);flush();assert.equal(col.children.length,2);
window.q2BoxPreviewRemove();assert.equal(col.children.length,1);assert(unwatched&&disconnected);
console.log('PASS: material edit, vendor reset, catalogs, confirmation, stale state, busy guards, external mock; native component selection, synthetic data, collapse, disconnect, route/layout cleanup');

})().catch(e=>{console.error(e);process.exitCode=1});
