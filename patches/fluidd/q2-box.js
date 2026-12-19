/* QIDI Q2 F17 preview 0.5.3 - RFID, material editor and Box load/unload, firmware 01.01.03.04 */
(() => {
    'use strict';
    window.q2BoxPreviewRemove?.();
    let root, stopWatching, card, cardType, queued = false, disposed = false;
    let model = {connected:false, available:false, boxes:[]};
    let pending = null, pendingTimer, notice = '';
    let checking=false, refreshPromise=null, statusError='';
    // The local HTTP API, the configured native socket and the active instance
    // must all name the same endpoint. Unknown configuration fails closed.
    let lastKey=null, bindingEpoch=0;
    const bindingError='Local printer connection not verified. Controls blocked.';
    function targetKey() {
        const s=root?.$store, c=s?.state?.config, socket=s?.state?.socket;
        try {
            if (disposed || document.getElementById('app')?.__vue__!==root) return null;
            const local=new URL(location.origin);
            if (!['http:','https:'].includes(local.protocol)) return null;
            const ws=new URL('/websocket',local);
            ws.protocol=local.protocol==='https:'?'wss:':'ws:';
            const matchesUrl=(value,expected)=>{
                if (typeof value!=='string' || !value) return false;
                const actual=new URL(value);
                return actual.href===expected.href && !actual.username && !actual.password;
            };
            const active=Array.isArray(c?.instances)?c.instances.filter(i=>i?.active===true):[];
            if (active.length!==1 || !matchesUrl(c.apiUrl,local) ||
                !matchesUrl(c.socketUrl,ws) || !matchesUrl(active[0].apiUrl,local) ||
                !matchesUrl(active[0].socketUrl,ws) ||
                socket?.apiConnected!==true || socket?.ready!==true ||
                socket?.acceptingNotifications!==true || socket.connecting===true ||
                socket.disconnecting===true ||
                s?.getters['socket/getConnectionState']!==true ||
                s?.getters['printer/getKlippyConnected']!==true ||
                !Number.isSafeInteger(socket.connectionId) || socket.connectionId<=0) return null;
            return JSON.stringify([local.origin,ws.href,socket.connectionId]);
        } catch(e) { return null; }
    }
    function currentBinding() {
        const key=targetKey();
        if (key!==lastKey) {lastKey=key;bindingEpoch++;}
        const stamp=key===null?null:JSON.stringify([bindingEpoch,key]);
        if (pending && stamp!==pending.binding) {
            pending.bindingLost=true;
            pending.interrupted=true;
            notice='Printer connection changed during request. Controls locked; check printer locally before reloading Fluidd.';
        }
        return stamp;
    }
    function requireBinding(expected) {
        const stamp=currentBinding();
        if (!stamp || (expected!==undefined && stamp!==expected)) throw Error(bindingError);
        return stamp;
    }
    function nativeSender() {
        for (let vm = findThermals(root); vm; vm = vm.$parent) {
            if (vm.$store === root?.$store && typeof vm.sendGcode === 'function')
                return vm;
        }
    }
    function zero(v) { return v === 0 || v === false; }
    function active(v) { return v === 1 || v === true; }
    function publish() {
        if (card) { card.model=model; card.pendingSlot=pending?.slot ?? null; card.notice=notice; card.checking=checking; card.statusError=statusError; }
    }
    function endPending(message) {
        clearTimeout(pendingTimer);
        pending=null;
        notice=message;
        publish();
    }
    function requestTimeout(message) {
        currentBinding();
        if (pending?.bindingLost) publish();
        else endPending(message);
    }
    function observePending() {
        if (!pending || pending.bindingLost) return;
        if (pending.action) {
            if (!model.connected || !model.notifications) {
                pending.interrupted=true;
                return;
            }
            const expectedFlow=pending.action==='load'?1:3;
            if (model.flow===expectedFlow && model.activeSlot==='slot'+pending.slot &&
                model.operationBusy) pending.seen=true;
            else if (model.flow!==null && (model.flow!==expectedFlow ||
                model.activeSlot!=='slot'+pending.slot)) pending.interrupted=true;
            if (pending.seen && model.canRead && model.operationIdle && model.heaterTarget===0) {
                const expectedLoaded=pending.action==='load'?'slot'+pending.slot:'slot16';
                const ok=!pending.interrupted && model.loaded===expectedLoaded &&
                    model.lastLoaded===expectedLoaded;
                endPending(ok?'Box operation completed according to printer state. Verify filament physically.':
                    'Box operation ended; result uncertain. Check printer before further actions.');
            }
            return;
        }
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
    // Vuex can replace nested task fields with partial notification objects.
    // Read full Moonraker status, without writing to Fluidd's store.
    async function fetchModel() {
        const owner=root, live=owner?.$store?.state?.printer?.printer;
        if (!live || disposed) throw Error('Printer state unavailable');
        const binding=requireBinding();
        const fields={
            box_extras:'boxes,loaded_slot,last_load_slot,is_tool_change',
            multi_color_controller:'operation,task,extra',
            webhooks:'state',print_stats:'state',idle_timeout:'state',
            virtual_sdcard:'is_active',extruder:'target',
            'filament_switch_sensor filament_switch_sensor':'filament_detected,enabled'
        };
        for (const key of Object.keys(live))
            if (/^box_stepper slot(?:[0-9]|1[0-5])$/.test(key)) fields[key]='runout_button,rfid_state';
        const query=Object.entries(fields).map(([k,v])=>encodeURIComponent(k)+'='+encodeURIComponent(v)).join('&');
        const r=await fetch('/printer/objects/query?'+query,
            {cache:'no-store',credentials:'same-origin',redirect:'error',signal:AbortSignal.timeout(5000)});
        if (!r.ok) throw Error('Status HTTP '+r.status);
        const data=(await r.json())?.result?.status;
        requireBinding(binding);
        const t=data?.multi_color_controller?.task;
        if (disposed || owner!==root || !data?.box_extras || !data?.multi_color_controller?.operation ||
            !t || !Object.prototype.hasOwnProperty.call(t,'flow_id') ||
            !Array.isArray(t.current_queue) || typeof t.current_step!=='string' ||
            typeof t.is_paused!=='boolean') throw Error('Incomplete or outdated printer status');
        return {...JSON.parse(snapshot(data)),binding};
    }
    function acceptStatus(current) {
        requireBinding(current.binding);
        model=current; statusError='';
        observePending();publish();
    }
    function statusFailure(e) {
        if (disposed) return;
        model={...model,canRead:false,operationIdle:false};
        currentBinding();
        statusError=e?.message===bindingError?bindingError:'Full printer status unavailable. Controls blocked.';
        if (pending?.action) pending.interrupted=true;
        publish();
    }
    function refresh() {
        if (disposed || checking || refreshPromise || (!card && !pending)) return;
        refreshPromise=fetchModel().then(acceptStatus).catch(statusFailure).finally(()=>{refreshPromise=null});
        return refreshPromise;
    }
    async function checked(fn) {
        if (disposed || checking || pending) return;
        checking=true;publish();
        try {
            if (refreshPromise) await refreshPromise;
            const current=await fetchModel();
            if (disposed) return;
            acceptStatus(current);
            if (!card || pending) return;
            await fn(current);
        } catch(e) {statusFailure(e);}
        finally {checking=false;publish();}
    }
    function readRfid(n) {
        if (disposed || pending || card?.edit || !Number.isInteger(n) || n<0 || n>=16) return;
        return checked(current=>{
        const slot=current.boxes.find(b=>b.i===Math.floor(n/4) && b.online)?.sensors[n%4];
        const sender=nativeSender();
        if (!current.canRead || !slot?.inserted || !slot.idle || !sender) {
            notice='RFID unavailable in the current printer / Box state.';
            model=current;
            publish();
            return;
        }
        pending={slot:n,seen:false,binding:current.binding};
        notice='RFID request sent to slot '+(n+1)+'. Waiting for reading state.';
        publish();
        pendingTimer=setTimeout(()=>requestTimeout('RFID completion not confirmed. Check Box status before retrying.'),60000);
        try {
            requireBinding(current.binding);
            sender.sendGcode('READ_RFID SLOT='+n);
        } catch (e) {
            if (pending?.bindingLost) statusFailure(e);
            else endPending('RFID command could not be sent: '+String(e.message || e));
        }
        });
    }
    function number(value, suffix) {
        return typeof value === 'number' && Number.isFinite(value)
            ? value.toFixed(suffix === '%' ? 0 : 1) + suffix : '—';
    }
    function snapshot(status) {
        const s = root?.$store;
        const p = status === undefined ? s?.state?.printer?.printer : {configfile:s?.state?.printer?.printer?.configfile,...status};
        const connected = s?.getters['socket/getConnectionState'] === true &&
            s?.getters['printer/getKlippyConnected'] === true;
        const b = p?.box_extras, m = p?.multi_color_controller;
        // Vue tracks exactly the fields used for display.
        const info = f => f ? {
            vendor_str: f.vendor_str, filament_str: f.filament_str, filament_id:f.filament_id,
            color_rgb_str: Array.isArray(f.color_rgb_str) ? [...f.color_rgb_str] : [],
            index: f.index, info_from_rfid: f.info_from_rfid, min_temp:f.min_temp, max_temp:f.max_temp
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
        const key=targetKey();
        const ready=!!key && connected && s?.state?.socket?.acceptingNotifications===true &&
            p?.webhooks?.state==='ready' && ['standby','complete','cancelled'].includes(printState) &&
            ['Ready','Idle'].includes(p?.idle_timeout?.state) &&
            p?.virtual_sdcard?.is_active===false &&
            s?.state?.config?.layoutMode!==true;
        const boxIdle=zero(op?.box_button_state) && zero(op?.operate_state) &&
            zero(b?.is_tool_change) && m?.task?.flow_id===null &&
            Array.isArray(m?.task?.current_queue) && m.task.current_queue.length===0 &&
            m?.task?.is_paused===false &&
            boxes.filter(x=>x.online).every(x=>x.sensors.every(y=>y.idle));
        const operationIdle=!!(boxIdle && op?.active_slot==='slot16' && m?.task?.current_step==='');
        const filamentSensor=p?.['filament_switch_sensor filament_switch_sensor'];
        const filamentDetected=filamentSensor?.filament_detected;
        return JSON.stringify({
            targetKey:key, notifications:s?.state?.socket?.acceptingNotifications===true,
            operationIdle, operationBusy:active(op?.box_button_state)&&active(op?.operate_state),
            activeSlot:op?.active_slot, flow:m?.task?.flow_id, step:m?.task?.current_step,
            taskPaused:m?.task?.is_paused,
            heaterTarget:p?.extruder?.target, filamentDetected, filamentSensorEnabled:filamentSensor?.enabled,
            lastLoaded:b?.last_load_slot,
            canRead:!!(ready && operationIdle),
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
        return checked(async current=>{
        const ui=card;
        if (!canEdit(current,n)) { notice='Material editor unavailable in current state.'; model=current; publish(); return; }
        const f=slotInfo(current,n);
        const draft={slot:n,binding:current.binding,nozzle:nozzle(current),baseline:JSON.stringify(f),vendor:'',id:'',color:f.color_rgb_str[0],
            entries:[],loading:true,error:''};
        ui.edit=draft;
        try {
            const response=await fetch('/assets/q2-filaments/filament-'+draft.nozzle.toFixed(1)+'.json',
                {cache:'no-store',credentials:'same-origin',redirect:'error'});
            if (!response.ok) throw Error('Catalog HTTP '+response.status);
            const entries=parseCatalog(await response.json());
            requireBinding(draft.binding);
            if (disposed || card!==ui || ui.edit!==draft) return;
            draft.entries=entries;
            const found=entries.find(x=>x.id===f.filament_id && x.vendor===f.vendor_str && x.name===f.filament_str);
            if (found) {draft.vendor=found.vendor; draft.id=found.id;}
            draft.loading=false;
        } catch(e) {
            if (card===ui && ui.edit===draft) {draft.error='Catalog unavailable: '+String(e.message || e); draft.loading=false;}
        }
        });
    }
    function saveEdit(ui) {
        const d=ui.edit;
        if (disposed || card!==ui || !d || pending || d.loading || d.error) return;
        return checked(m=>{
        if (card!==ui || ui.edit!==d) return;
        const f=slotInfo(m,d.slot), sender=nativeSender();
        if (m.binding!==d.binding || !canEdit(m,d.slot) || nozzle(m)!==d.nozzle || JSON.stringify(f)!==d.baseline || !sender) {
            notice='Slot or printer state changed. Reopen editor and check material.';
            ui.edit=null; model=m; publish(); return;
        }
        const entry=d.entries.find(x=>x.id===d.id && x.vendor===d.vendor);
        if (!entry || !safeName(entry.vendor) || !safeName(entry.name) || !hex(d.color)) return;
        const expected={...entry,color:d.color.toUpperCase()};
        ui.edit=null;
        if (matches(f,expected)) {notice='No material changes.';publish();return;}
        pending={slot:d.slot,expected,binding:m.binding};
        notice='Material update requested. Waiting for printer data.';
        publish();
        pendingTimer=setTimeout(()=>requestTimeout('Material update not confirmed. Check printer data before retrying.'),30000);
        try {
            requireBinding(m.binding);
            sender.sendGcode("UPDATE_FILAMENT_INFORMATION SLOT="+d.slot+" COLOR='"+expected.color.slice(1)+
                "' VENDOR='"+entry.vendor+"' FILAMENT='"+entry.name+"'");
        } catch(e) {if (pending?.bindingLost) statusFailure(e); else endPending('Material command could not be sent: '+String(e.message || e));}
        });
    }
    function renderEditor(h,ui) {
        const d=ui.edit;
        if (!d) return null;
        const vendors=[...new Set(d.entries.map(x=>x.vendor))].sort();
        const materials=d.entries.filter(x=>x.vendor===d.vendor).sort((a,b)=>a.name.localeCompare(b.name));
        const locked=ui.model.binding!==d.binding || !canEdit(ui.model,d.slot) || ui.pendingSlot!==null || ui.checking;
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
    function canOperate(m,n,action) {
        // Scope of live evidence: one Box, slots 0..3, native load/unload only.
        if (!m.canRead || !m.operationIdle || m.heaterTarget!==0 ||
            !Number.isInteger(n) || n<0 || n>3 ||
            m.boxes.filter(b=>b.online).length!==1) return false;
        const f=slotInfo(m,n), sensor=m.boxes.find(b=>b.i===0&&b.online)?.sensors[n];
        if (!f || !safeName(f.vendor_str) || !safeName(f.filament_str) ||
            !/^[A-Z0-9]{1,32}$/.test(f.filament_id||'') ||
            !Number.isFinite(f.min_temp) || !Number.isFinite(f.max_temp) ||
            f.min_temp<=0 || f.max_temp<f.min_temp || !sensor?.inserted || !sensor.idle)
            return false;
        if (action==='load')
            return m.loaded==='slot16' && m.lastLoaded==='slot16' && typeof m.filamentSensorEnabled==='boolean' && m.filamentDetected===false;
        if (action==='unload')
            return m.loaded==='slot'+n && m.lastLoaded==='slot'+n;
        return false;
    }
    function runBoxAction(n,action) {
        if (disposed || pending || card?.edit) return;
        return checked(async before=>{
        const material=slotInfo(before,n);
        if (!canOperate(before,n,action) || !nativeSender()) {
            notice='Box operation unavailable. Check printer, filament path and slot state.';
            model=before;publish();return;
        }
        const label=action==='load'?'Load':'Unload';
        const question=label+' slot '+(n+1)+' ('+material.vendor_str+' '+material.filament_str+
            ')?\nConfigured material range: '+material.min_temp+'–'+material.max_temp+
            ' °C. QIDI controls the actual heating and movement.\nConfirm the physical filament matches this profile, '+
            'the path and print area are clear, and you are at the printer. For Load, confirm no external filament is loaded.';
        if (!window.confirm(question)) return;
        requireBinding(before.binding);
        const current=await fetchModel();
        requireBinding(before.binding);
        acceptStatus(current);
        const sender=nativeSender();
        if (disposed || !card || pending || card.edit || !sender || !canOperate(current,n,action) ||
            JSON.stringify(slotInfo(current,n))!==JSON.stringify(material)) {
            notice='Printer or material state changed. Check and start again.';
            model=current;publish();return;
        }
        pending={slot:n,action,seen:false,interrupted:false,binding:current.binding};
        notice=label+' requested. Waiting for native QIDI operation.';
        publish();
        // Keep the lock on timeout; do not silently make another request possible.
        pendingTimer=setTimeout(()=>{
            if (pending?.action) {
                currentBinding();
                pending.interrupted=true;
                if (!pending.bindingLost) notice='Box operation not confirmed. Controls locked; check printer locally before reloading Fluidd.';
                publish();
            }
        },360000);
        try {
            requireBinding(current.binding);
            sender.sendGcode((action==='load'?'LOAD_FILAMENT_CONTROL':'UNLOAD_FILAMENT_CONTROL')+' SLOT='+n);
        } catch(e) {
            pending.interrupted=true;
            notice='Command result uncertain. Controls locked; check printer locally before reloading Fluidd.';
            publish();
        }
        });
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
                    attrs:{type:'button',disabled:!ui.model.canRead || !sensor.inserted || !sensor.idle || ui.pendingSlot!==null || !!ui.edit || ui.checking,
                        title:'Read RFID for '+label},
                    on:{click:()=>readRfid(n)}
                }, sensor.reading?'Reading…':'RFID') : null,
                sensor && n<4 ? h('button',{
                    class:'v-btn v-btn--outlined v-size--x-small',
                    attrs:{type:'button',title:(active?'Unload ':'Load ')+label,
                        disabled:!canOperate(ui.model,n,active?'unload':'load')||
                            ui.pendingSlot!==null||!!ui.edit||ui.checking},
                    on:{click:()=>runBoxAction(n,active?'unload':'load')}
                },active?'Unload':'Load') : null,
                h('button',{class:'v-btn v-btn--outlined v-size--x-small',
                    attrs:{type:'button',title:'Edit '+label,disabled:!canEdit(ui.model,n)||ui.pendingSlot!==null||!!ui.edit||ui.checking},
                    on:{click:()=>openEdit(n)}},'Edit')
            ]) : null
        ]);
    }
    function renderBody(h, m, ui) {
        if (!m.connected) return [h('div', 'Disconnected'),ui.statusError?h('div',ui.statusError):null,ui.notice?h('div',ui.notice):null];
        if (!m.available) return [h('div', 'Waiting for Box data'),ui.statusError?h('div',ui.statusError):null,ui.notice?h('div',ui.notice):null];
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
        rows.push(renderSlot(h,'External spool',m.external,false,null,16,ui));
        if (m.loaded==='slot16') rows.push(h('div',{class:'text-caption'},
            m.filamentDetected===false?'No Box slot loaded · filament sensor clear':
                m.filamentDetected===true?'No Box slot loaded · filament detected (source unverified)':
                    'No Box slot loaded · filament sensor unavailable'));
        if (m.operationBusy || (m.flow!==null && m.flow!==undefined))
            rows.push(h('div',{class:'text-caption pt-2',attrs:{role:'status'}},
                'Box operation: '+(m.activeSlot||'unknown')+' · '+(m.step||'waiting')+
                (m.taskPaused?' · paused':'')));

        if (ui.edit) rows.push(renderEditor(h,ui));
        if (ui.statusError) rows.push(h('div',{class:'text-caption error--text',attrs:{role:'status'}},ui.statusError));
        if (ui.notice) rows.push(h('div',{class:'text-caption pt-2',attrs:{role:'status'}},ui.notice));
        return rows;
    }
    function createCard(thermal) {
        const Vue = root.$options._base;
        const NativeCard = thermal.constructor;
        return new Vue({
            parent:root,
            data:()=>({model,edit:null,collapsed:false,pendingSlot:pending?.slot ?? null,notice,checking,statusError}),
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
            lastKey=null;bindingEpoch++;
            model={...model,canRead:false,operationIdle:false};
            currentBinding();
            if (root?.$store) {
                stopWatching=root.$watch(()=>snapshot(), raw=>{
                    const live=JSON.parse(raw);
                    const stamp=currentBinding();
                    if (!stamp || stamp!==model.binding) {
                        model={...live,canRead:false,operationIdle:false};
                        statusError=bindingError;
                        publish();
                    } else if (!live.connected || !live.notifications) {
                        model={...live,canRead:false,operationIdle:false};
                        if (pending?.action) pending.interrupted=true;
                        publish();
                    } else if (live.operationBusy && model.canRead) {
                        model={...model,canRead:false,operationIdle:false};
                        publish();
                    }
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
            refresh();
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
        clearInterval(statusTimer);
        observer.disconnect();
        stopWatching?.();
        destroyCard();
        if (window.q2BoxPreviewRemove===remove) delete window.q2BoxPreviewRemove;
    }
    const observer=new MutationObserver(records=>{
        if (records.some(r=>!card?.$el?.contains(r.target))) schedule();
    });
    observer.observe(document.documentElement,{childList:true,subtree:true});
    const statusTimer=setInterval(refresh,2000);
    window.q2BoxPreviewRemove=remove;
    schedule();
})();
