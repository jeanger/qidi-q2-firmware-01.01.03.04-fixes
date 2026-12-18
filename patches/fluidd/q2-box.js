/* QIDI Q2 F17 preview 0.4.0 - RFID and material editor, firmware 01.01.03.04 */
(() => {
    'use strict';
    window.q2BoxPreviewRemove?.();
    let root, stopWatching, card, cardType, queued = false, disposed = false;
    let model = {connected:false, available:false, boxes:[]};
    let pending = null, pendingTimer, notice = '';
    function nativeSender() {
        for (let vm = findThermals(root); vm; vm = vm.$parent) {
            if (vm.$store === root?.$store && typeof vm.sendGcode === 'function')
                return vm;
        }
    }
    function zero(v) { return v === 0 || v === false; }
    function active(v) { return v === 1 || v === true; }
    function publish() {
        if (card) { card.model=model; card.pendingSlot=pending?.slot ?? null; card.notice=notice; }
    }
    function endPending(message) {
        clearTimeout(pendingTimer);
        pending=null;
        notice=message;
        publish();
    }
    function observePending() {
        if (!pending) return;
        if (pending.expected) {
            const f=slotInfo(model,pending.slot);
            if (model.connected && f && matches(f,pending.expected))
                endPending('Material update confirmed by printer.');
            return;
        }
        const slot = model.boxes.find(b=>b.i===Math.floor(pending.slot/4))?.sensors[pending.slot%4];
        if (!model.connected || !slot) return;
        if (slot.reading) pending.seen=true;
        if (pending.seen && slot.idle)
            endPending('RFID reading ended. Check material data; tag success is not reported.');
    }
    function readRfid(n) {
        if (disposed || pending || card?.edit || !Number.isInteger(n) || n<0 || n>=16) return;
        const current=JSON.parse(snapshot());
        const slot=current.boxes.find(b=>b.i===Math.floor(n/4) && b.online)?.sensors[n%4];
        const sender=nativeSender();
        if (!current.canRead || !slot?.inserted || !slot.idle || !sender) {
            notice='RFID unavailable in the current printer / Box state.';
            model=current;
            publish();
            return;
        }
        pending={slot:n,seen:false};
        notice='RFID request sent to slot '+(n+1)+'. Waiting for reading state.';
        publish();
        pendingTimer=setTimeout(()=>endPending('RFID completion not confirmed. Check Box status before retrying.'),60000);
        try {
            sender.sendGcode('READ_RFID SLOT='+n);
        } catch (e) {
            endPending('RFID command could not be sent: '+String(e.message || e));
        }
    }
    function number(value, suffix) {
        return typeof value === 'number' && Number.isFinite(value)
            ? value.toFixed(suffix === '%' ? 0 : 1) + suffix : '—';
    }
    function snapshot() {
        const s = root?.$store;
        const p = s?.state?.printer?.printer;
        const connected = s?.getters['socket/getConnectionState'] === true &&
            s?.getters['printer/getKlippyConnected'] === true;
        const b = p?.box_extras, m = p?.multi_color_controller;
        // Vue tracks exactly the fields used for display.
        const info = f => f ? {
            vendor_str: f.vendor_str, filament_str: f.filament_str, filament_id:f.filament_id,
            color_rgb_str: Array.isArray(f.color_rgb_str) ? [...f.color_rgb_str] : [],
            index: f.index, info_from_rfid: f.info_from_rfid
        } : null;
        const boxes = Array.isArray(b?.boxes) ? b.boxes.map((box, i) => ({
            i, online: active(box?.is_online),
            temp: box?.aht20_temp, target: box?.box_target_temp, humidity: box?.aht20_humidity,
            slots: Array.isArray(box?.filament_info) ? box.filament_info.map(info) : [],
            sensors: Array.from({length:4},(_,j)=>{
                const stepper=p?.['box_stepper slot'+(i*4+j)];
                const f=box?.filament_info?.find?.(x=>x?.index===j);
                const r=[f?.read_rfid_state,stepper?.rfid_state];
                return {
                    inserted:active(box?.['box_inserted_'+j]) && zero(stepper?.runout_button),
                    clear:zero(box?.['box_inserted_'+j]) && active(stepper?.runout_button),
                    reading:r.some(active), idle:r.every(zero)
                };
            })
        })) : [];
        const op=m?.operation;
        const printState=p?.print_stats?.state;
        const ready=connected && s?.state?.socket?.acceptingNotifications===true &&
            p?.webhooks?.state==='ready' && ['standby','complete','cancelled'].includes(printState) &&
            ['Ready','Idle'].includes(p?.idle_timeout?.state) &&
            p?.virtual_sdcard?.is_active===false &&
            s?.state?.config?.layoutMode!==true;
        const boxIdle=zero(op?.box_button_state) && zero(op?.operate_state) &&
            zero(b?.is_tool_change) && m?.task?.flow_id===null &&
            Array.isArray(m?.task?.current_queue) && m.task.current_queue.length===0 &&
            m?.task?.is_paused===false &&
            boxes.filter(x=>x.online).every(x=>x.sensors.every(y=>y.idle));
        return JSON.stringify({
            canRead:!!(ready && boxIdle),
            connected, layoutMode: !!s?.state?.config?.layoutMode, available: !!(b && m),
            nozzle: p?.configfile?.settings?.extruder?.nozzle_diameter,
            loaded: b?.loaded_slot,
            boxes,
            external: info(m?.extra?.filament_info)
        });
    }
    function slotInfo(m,n) {
        return n===16 ? m.external :
            m.boxes.find(b=>b.i===Math.floor(n/4)&&b.online)?.slots.find(f=>f?.index===n%4);
    }
    function nozzle(m) {
        return [0.2,0.4,0.6,0.8].includes(m.nozzle) ? m.nozzle : null;
    }
    const hex = c=>typeof c==='string' && /^#[0-9a-f]{6}$/i.test(c);
    const safeName = s=>typeof s==='string' && /^[A-Za-z0-9][A-Za-z0-9 +./-]{0,79}$/.test(s);
    function canEdit(m,n) {
        if (!m.canRead || !m.available || !nozzle(m) || !Number.isInteger(n) || n<0 || n>16) return false;
        const f=slotInfo(m,n);
        if (!f || f.color_rgb_str.length!==1 || !hex(f.color_rgb_str[0])) return false;
        if (n===16) return true;
        const sensor=m.boxes.find(b=>b.i===Math.floor(n/4)&&b.online)?.sensors[n%4];
        return !!(sensor?.inserted && sensor.idle);
    }
    function matches(f,e) {
        return f.filament_id===e.id && f.vendor_str===e.vendor && f.filament_str===e.name &&
            f.color_rgb_str.length===1 && f.color_rgb_str[0]?.toUpperCase()===e.color.toUpperCase();
    }
    function parseCatalog(raw) {
        if (!raw || typeof raw!=='object' || Array.isArray(raw)) throw Error('Invalid catalog');
        const entries=[], ids=new Set();
        for (const [key,x] of Object.entries(raw)) {
            const vendor=x?.filament_vendor, id=x?.filament_id;
            const name=typeof vendor==='string' && key.startsWith(vendor+' ') ? key.slice(vendor.length+1) : '';
            if (!safeName(vendor) || !safeName(name) || !/^[A-Z0-9]{1,32}$/.test(id || '') || ids.has(id))
                throw Error('Invalid or ambiguous catalog entry');
            ids.add(id);
            entries.push({vendor,id,name});
        }
        if (!entries.length) throw Error('Empty catalog');
        return entries;
    }
    async function openEdit(n) {
        if (disposed || pending || !card || card.edit) return;
        const current=JSON.parse(snapshot()), ui=card;
        if (!canEdit(current,n)) { notice='Material editor unavailable in current state.'; model=current; publish(); return; }
        const f=slotInfo(current,n);
        const draft={slot:n,nozzle:nozzle(current),baseline:JSON.stringify(f),vendor:'',id:'',color:f.color_rgb_str[0],
            entries:[],loading:true,error:''};
        ui.edit=draft;
        try {
            const response=await fetch('/assets/q2-filaments/filament-'+draft.nozzle.toFixed(1)+'.json',
                {cache:'no-store',credentials:'same-origin',redirect:'error'});
            if (!response.ok) throw Error('Catalog HTTP '+response.status);
            const entries=parseCatalog(await response.json());
            if (disposed || card!==ui || ui.edit!==draft) return;
            draft.entries=entries;
            const found=entries.find(x=>x.id===f.filament_id && x.vendor===f.vendor_str && x.name===f.filament_str);
            if (found) {draft.vendor=found.vendor; draft.id=found.id;}
            draft.loading=false;
        } catch(e) {
            if (card===ui && ui.edit===draft) {draft.error='Catalog unavailable: '+String(e.message || e); draft.loading=false;}
        }
    }
    function saveEdit(ui) {
        const d=ui.edit;
        if (disposed || card!==ui || !d || pending || d.loading || d.error) return;
        const m=JSON.parse(snapshot()), f=slotInfo(m,d.slot), sender=nativeSender();
        if (!canEdit(m,d.slot) || nozzle(m)!==d.nozzle || JSON.stringify(f)!==d.baseline || !sender) {
            notice='Slot or printer state changed. Reopen editor and check material.';
            ui.edit=null; model=m; publish(); return;
        }
        const entry=d.entries.find(x=>x.id===d.id && x.vendor===d.vendor);
        if (!entry || !safeName(entry.vendor) || !safeName(entry.name) || !hex(d.color)) return;
        const expected={...entry,color:d.color.toUpperCase()};
        ui.edit=null;
        if (matches(f,expected)) {notice='No material changes.';publish();return;}
        pending={slot:d.slot,expected};
        notice='Material update requested. Waiting for printer data.';
        publish();
        pendingTimer=setTimeout(()=>endPending('Material update not confirmed. Check printer data before retrying.'),30000);
        try {
            sender.sendGcode("UPDATE_FILAMENT_INFORMATION SLOT="+d.slot+" COLOR='"+expected.color.slice(1)+
                "' VENDOR='"+entry.vendor+"' FILAMENT='"+entry.name+"'");
        } catch(e) {endPending('Material command could not be sent: '+String(e.message || e));}
    }
    function renderEditor(h,ui) {
        const d=ui.edit;
        if (!d) return null;
        const vendors=[...new Set(d.entries.map(x=>x.vendor))].sort();
        const materials=d.entries.filter(x=>x.vendor===d.vendor).sort((a,b)=>a.name.localeCompare(b.name));
        const locked=!canEdit(ui.model,d.slot) || ui.pendingSlot!==null;
        const select=(label,value,options,change,disabled)=>h('label',{class:'d-flex flex-column text-caption py-1'},[
            label,h('select',{class:'text-body-2 pa-2',style:{width:'100%',color:'inherit',border:'1px solid #888',borderRadius:'4px',background:'inherit'},
                attrs:{disabled,'aria-label':label},domProps:{value},on:{change:e=>change(e.target.value)}},
                [h('option',{attrs:{value:''}},'Select…'),...options.map(o=>h('option',{key:o.value,attrs:{value:o.value},style:{color:'#222',background:'#fff'}},o.label))])
        ]);
        return h('div',{class:'pa-2 mt-2',style:{border:'1px solid #888',borderRadius:'4px'}},[
            h('div',{class:'font-weight-medium'},'Edit '+(d.slot===16?'external spool':'slot '+(d.slot+1))),
            h('div',{class:'text-caption'},d.nozzle.toFixed(1)+' mm nozzle · printer catalog'),
            d.loading?h('div','Loading catalog…'):null,
            d.error?h('div',{class:'error--text'},d.error):null,
            !d.loading&&!d.error?select('Manufacturer',d.vendor,vendors.map(v=>({value:v,label:v})),
                v=>{d.vendor=v;d.id=''},locked):null,
            !d.loading&&!d.error?select('Material',d.id,materials.map(x=>({value:x.id,label:x.name})),
                v=>{d.id=v},locked||!d.vendor):null,
            !d.loading&&!d.error?h('label',{class:'d-flex align-center py-2 text-caption',style:{gap:'8px'}},[
                'Color',h('input',{attrs:{type:'color',disabled:locked,'aria-label':'Filament color'},
                    domProps:{value:d.color},on:{input:e=>{d.color=e.target.value}}}),d.color]):null,
            h('div',{class:'d-flex justify-end',style:{gap:'8px'}},[
                h('button',{class:'v-btn v-btn--outlined v-size--small',attrs:{type:'button'},on:{click:()=>{ui.edit=null}}},'Cancel'),
                h('button',{class:'v-btn v-btn--outlined v-size--small',attrs:{type:'button',
                    disabled:locked||d.loading||!!d.error||!d.entries.some(x=>x.id===d.id&&x.vendor===d.vendor)||!hex(d.color)},
                    on:{click:()=>saveEdit(ui)}},'Save')
            ])
        ]);
    }
    function renderSlot(h, label, info, active, sensor, n, ui) {
        const colors = (info?.color_rgb_str || [])
            .filter(c => typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c));
        const swatches = colors.map((color, i) => h('span', {
            key:i, attrs:{title:color, 'aria-label':color},
            style:{display:'inline-block',width:'20px',height:'20px',
                border:'1px solid #888',borderRadius:'50%',backgroundColor:color}
        }));
        return h('div', {
            class:'d-flex align-center py-2',
            style:{borderTop:'1px solid rgba(128,128,128,.25)',gap:'8px'}
        }, [
            h('div', {class:'d-flex flex-none',style:{gap:'3px',minWidth:'24px'}}, swatches),
            h('div', {class:'flex-grow-1',style:{minWidth:0}}, [
                h('div', {class:'text-body-2 font-weight-medium'}, label),
                h('div', {class:'text-caption',style:{overflowWrap:'anywhere'}},
                    [info?.vendor_str,info?.filament_str].filter(x=>typeof x==='string'&&x).join(' · ') || 'Unknown')
            ]),
            active ? h('span',{class:'text-caption font-weight-medium success--text'}, 'Loaded') : null,
            ui ? h('div',{class:'d-flex flex-column align-end',style:{gap:'4px'}},[
                sensor ? h('span',{class:'text-caption'},sensor.inserted?'Input detected':sensor.clear?'Input clear':'Input unknown') : null,
                sensor ? h('button',{
                    class:'v-btn v-btn--outlined v-size--x-small',
                    attrs:{type:'button',disabled:!ui.model.canRead || !sensor.inserted || !sensor.idle || ui.pendingSlot!==null || !!ui.edit,
                        title:'Read RFID for '+label},
                    on:{click:()=>readRfid(n)}
                }, sensor.reading?'Reading…':'RFID') : null,
                h('button',{class:'v-btn v-btn--outlined v-size--x-small',
                    attrs:{type:'button',title:'Edit '+label,disabled:!canEdit(ui.model,n)||ui.pendingSlot!==null||!!ui.edit},
                    on:{click:()=>openEdit(n)}},'Edit')
            ]) : null
        ]);
    }
    function renderBody(h, m, ui) {
        if (!m.connected) return [h('div', 'Disconnected')];
        if (!m.available) return [h('div', 'Waiting for Box data')];
        const rows = [];
        for (const box of m.boxes.filter(b=>b.online)) {
            rows.push(h('div',{key:'box'+box.i,class:'d-flex align-center flex-wrap pb-1',
                style:{gap:'8px'}},[
                h('span',{class:'font-weight-medium'}, 'Box '+(box.i+1)),
                h('span',{class:'text-caption success--text'},'Online'),
                h('span',{class:'spacer'}),
                h('span',{class:'text-body-2'},number(box.temp,' °C')+' / '+number(box.target,' °C')+' · '+number(box.humidity,'%')+' RH')
            ]));
            for (let i=0;i<4;i++) {
                const f=box.slots.find(x=>x?.index===i);
                const n=box.i*4+i;
                rows.push(renderSlot(h,'Slot '+(n+1),f,m.loaded==='slot'+n,box.sensors[i],n,ui));
            }
        }
        if (!m.boxes.some(b=>b.online)) rows.push(h('div','No online Box'));
        rows.push(renderSlot(h,'External spool',m.external,m.loaded==='slot16',null,16,ui));
        if (ui.edit) rows.push(renderEditor(h,ui));
        if (ui.notice) rows.push(h('div',{class:'text-caption pt-2',attrs:{role:'status'}},ui.notice));
        return rows;
    }
    function createCard(thermal) {
        const Vue = root.$options._base;
        const NativeCard = thermal.constructor;
        return new Vue({
            parent:root,
            data:()=>({model,edit:null,collapsed:false,pendingSlot:pending?.slot ?? null,notice}),
            render(h) {
                const self=this;
                return h(NativeCard,{
                    class:'mb-2 mb-sm-4 mt-2 mt-sm-4',
                    props:{title:'QIDI Box',icon:'$filament',draggable:false,
                        collapsable:false,lazy:false},
                    attrs:{id:'q2-f17-box'},
                    scopedSlots:{
                        'collapse-button':()=>h('button',{
                            class:'v-btn v-btn--icon v-btn--round v-size--small',
                            attrs:{type:'button','aria-label':self.collapsed?'Expand QIDI Box':'Collapse QIDI Box',
                                'aria-expanded':String(!self.collapsed)},
                            on:{click:()=>{self.collapsed=!self.collapsed}}
                        },[h('span',{class:'v-btn__content'},[
                            h('svg',{attrs:{width:24,height:24,viewBox:'0 0 24 24','aria-hidden':'true'}},[
                                h('path',{attrs:{fill:'currentColor',d:self.collapsed?
                                    'M7.41 8.59 12 13.17 16.59 8.59 18 10 12 16 6 10Z':
                                    'M7.41 15.41 12 10.83 16.59 15.41 18 14 12 8 6 14Z'}})
                            ])
                        ])])
                    }
                },[h('div',{class:'v-card__text pt-2 pb-2',
                    style:{display:self.collapsed?'none':undefined}},renderBody(h,self.model,self))]);
            }
        }).$mount();
    }
    function findThermals(vm) {
        if (vm?.$props?.layoutPath === 'dashboard.temperature-card') return vm;
        for (const child of vm?.$children || []) {
            const found = findThermals(child);
            if (found) return found;
        }
    }
    function destroyCard() {
        if (!card) return;
        const el=card.$el;
        card.$destroy();
        el?.remove();
        card=undefined;
        cardType=undefined;
    }
    function reconcile() {
        queued=false;
        if (disposed) return;
        const next=document.getElementById('app')?.__vue__;
        if (next!==root) {
            stopWatching?.();
            stopWatching=undefined;
            destroyCard();
            root=next;
            if (root?.$store) {
                stopWatching=root.$watch(snapshot, raw=>{
                    model=JSON.parse(raw);
                    observePending();
                    publish();
                    schedule();
                },{immediate:true});
            }
        }
        const thermal=findThermals(root);
        const group=thermal?.$el?.closest('.list-group');
        if (!group || !group.isConnected || root?.$store?.state?.config?.layoutMode) {
            destroyCard();
            return;
        }
        if (!card || cardType!==thermal.constructor) {
            destroyCard();
            card=createCard(thermal);
            cardType=thermal.constructor;
        }
        if (group.nextElementSibling!==card.$el) group.after(card.$el);
    }
    function schedule() {
        if (queued || disposed) return;
        queued=true;
        requestAnimationFrame(reconcile);
    }
    function remove() {
        disposed=true;
        clearTimeout(pendingTimer);
        observer.disconnect();
        stopWatching?.();
        destroyCard();
        if (window.q2BoxPreviewRemove===remove) delete window.q2BoxPreviewRemove;
    }
    const observer=new MutationObserver(records=>{
        if (records.some(r=>!card?.$el?.contains(r.target))) schedule();
    });
    observer.observe(document.documentElement,{childList:true,subtree:true});
    window.q2BoxPreviewRemove=remove;
    schedule();
})();
