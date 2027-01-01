/* Independent read-only overlay; historical reference dates never enter requests. */
export function createObservationsMode(bridge) {
  const {map, text} = bridge;
  const button = document.createElement('button');
  button.id='observations-mode-toggle'; button.type='button'; button.className='map-control-button';
  button.setAttribute('aria-pressed','false');
  button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><ellipse cx="6" cy="12" rx="5" ry="7"/><ellipse cx="18" cy="12" rx="5" ry="7"/><circle cx="7" cy="12" r="2"/><circle cx="19" cy="12" r="2"/></svg>';
  bridge.after().after(button);
  const panel=document.createElement('section'); panel.id='observations-mode-panel'; panel.className='om-panel';panel.hidden=true;
  const heading=document.createElement('label'), select=document.createElement('select'), status=document.createElement('p');
  const filters=document.createElement('fieldset');filters.className='om-outcome-filter';
  const legend=document.createElement('legend');legend.className='om-visually-hidden';filters.append(legend);
  const filterInputs=['favorable','unfavorable','all'].map(value=>{
    const label=document.createElement('label'),input=document.createElement('input'),caption=document.createElement('span');
    input.type='radio';input.name='observations-outcome';input.value=value;input.checked=value==='all';
    label.append(input,caption);filters.append(label);return {input,caption,value};
  });
  select.id='observations-species';heading.htmlFor=select.id; status.className='om-status';status.setAttribute('role','status');
  panel.append(filters,heading,select,status);
  const layer=document.createElement('div');layer.className='om-overlay';
  const legs=document.createElementNS('http://www.w3.org/2000/svg','svg');legs.classList.add('om-legs');legs.setAttribute('aria-hidden','true');
  const markers=document.createElement('div');markers.className='om-markers';layer.append(legs,markers);
  map.getContainer().append(layer,panel);
  // Controls and observation icons consume their own gestures, never prediction clicks.
  for(const type of ['click','dblclick','pointerdown','mousedown','touchstart','wheel']) panel.addEventListener(type,e=>e.stopPropagation());
  let enabled=false, destroyed=false, serial=0, controller=null, popup=null, points=[], species=[], revision='', expanded=null, page=0;
  let detailController=null, currentDetail=null, assistantDetail=false;
  let abundanceFlags=null, outcome='all', loadingPoints=false;
  const date=value=>/^\d{4}-\d{2}-\d{2}/.test(value) ? value.slice(0,10).split('-').reverse().join('/') : value;
  const mushroom='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 13C3 1 21 1 21 13Z" fill="#e85d41"/><path d="M9 13h6l2 8H7Z" fill="#fff2d1"/><path d="M3 13C3 1 21 1 21 13ZM9 13l-2 8h10l-2-8" fill="none" stroke="#533321" stroke-width="1.5"/><circle cx="8" cy="9" r="1.5" fill="white"/><circle cx="15" cy="7" r="1.5" fill="white"/></svg>';
  function closeDetail() {detailController?.abort();detailController=null;popup?.remove();popup=null;currentDetail=null;}
  function clear() {markers.replaceChildren();legs.replaceChildren();}
  function deactivate() {
    enabled=false;serial++;controller?.abort();closeDetail();points=[];species=[];revision='';expanded=null;
    abundanceFlags?.clear();abundanceFlags=null;loadingPoints=false;setOutcome('all');
    button.setAttribute('aria-pressed','false');panel.hidden=true;clear();select.replaceChildren();
  }
  async function get(action, params, signal) {
    const response=await bridge.fetch(`${bridge.config.apiBase}/observations/${action}?${new URLSearchParams(params)}`,{cache:'no-store',signal});
    if(response.status===403 || response.status===401) {deactivate();throw new Error('forbidden');}
    if(!response.ok)throw new Error(response.status===409?'observations_changed':'observations_unavailable');
    return response.json();
  }
  function showError(error) {
    if(error.name==='AbortError' || !enabled)return;
    status.textContent=text(error.message==='observations_changed'?'obs_changed':'obs_error');
  }
  function options() {
    const previous=select.value;select.replaceChildren();
    const empty=document.createElement('option');empty.value='';empty.textContent=text('obs_choose');select.append(empty);
    for(const row of species) {const option=document.createElement('option');option.value=row.id;option.textContent=`${row.name} (${speciesCount(row)})`;select.append(option);}
    select.value=previous;
  }
  async function activate() {
    setOutcome('all');filters.disabled=true;
    enabled=true;button.setAttribute('aria-pressed','true');panel.hidden=false;status.textContent=text('obs_loading');
    const own=++serial;controller?.abort();controller=new AbortController();select.disabled=true;
    try {
      const data=await get('species',{},controller.signal);
      if(own!==serial || !enabled)return;
      const flags=data.abundance_favorable;
      if(!flags || typeof flags!=='object' || Array.isArray(flags) || Object.keys(flags).length>64)throw Error('observations_unavailable');
      abundanceFlags=new Map(Object.entries(flags));
      species=data.species;revision=data.revision;options();status.textContent=species.length?'':text('obs_empty');
    } catch(error) {showError(error);}
    finally {if(own===serial){select.disabled=false;filters.disabled=!abundanceFlags;}}
  }
  async function choose() {
    const sid=select.value,own=++serial;controller?.abort();controller=new AbortController();closeDetail();points=[];expanded=null;clear();
    loadingPoints=false;
    if(!sid){status.textContent='';return;}
    loadingPoints=true;
    status.textContent=text('obs_loading');
    try {
      let offset=0;const loaded=[];
      do {
        const data=await get('points',{species_id:sid,offset:String(offset),revision},controller.signal);
        if(own!==serial || !enabled)return;
        if(data.revision!==revision || !Array.isArray(data.points) || loaded.length+data.points.length>10000)throw Error('observations_changed');
        loaded.push(...data.points);offset=data.next_offset;
      } while(offset!==null);
      points=loaded;loadingPoints=false;render();summary();
    } catch(error) {showError(error);}
    finally {if(own===serial)loadingPoints=false;}
  }
  function setOutcome(value){outcome=value;for(const row of filterInputs)row.input.checked=row.value===value;}
  function matches(row){const favorable=abundanceFlags?.get(row[4])===1;return outcome==='all'||(outcome==='favorable'?favorable:!favorable);}
  function speciesCount(row){return outcome==='all'?row.count:outcome==='favorable'?row.favorable_count:row.count-row.favorable_count;}
  function filterChanged(value){
    setOutcome(value);closeDetail();expanded=null;page=0;options();render();summary();
  }
  function summary() {
    if(loadingPoints)return;
    if(select.value) {
      const row=species.find(r=>r.id===select.value);
      const visible=points.reduce((count,point)=>count+Number(matches(point)),0);
      status.textContent=`${visible} / ${row?speciesCount(row):visible}`;
    } else status.textContent=species.length?'':text('obs_empty');
  }
  function marker(x,y,items,spider=false) {
    const node=document.createElement('button');node.type='button';node.className=`om-marker${spider?' om-spider':''}`;
    node.style.left=`${x}px`;node.style.top=`${y}px`;
    if(items.length===1) {
      node.innerHTML=mushroom;
      node.setAttribute('aria-label',`${text('obs_observation')} · ${date(items[0][3])} · ${items[0][0]}`);
      node.title=node.getAttribute('aria-label');node.dataset.observationId=items[0][0];
      if(spider){const caption=document.createElement('span');caption.className='om-date';caption.textContent=date(items[0][3]);node.append(caption);}
    } else {node.textContent=String(items.length);node.classList.add('om-cluster');node.setAttribute('aria-label',`${items.length} ${text('obs_expand')}`);}
    for(const type of ['dblclick','pointerdown','mousedown','touchstart'])node.addEventListener(type,e=>e.stopPropagation());
    node.addEventListener('click',event=>{
      event.stopPropagation();
      if(items.length===1){
        if(popup && currentDetail?.[0]===items[0][0])closeDetail();
        else detail(items[0]);
      }
      else {
        const openIds=new Set((expanded||[]).map(row=>row[0]));
        const sameGroup=openIds.size===items.length && items.every(row=>openIds.has(row[0]));
        closeDetail();
        expanded=sameGroup?null:items.slice().sort((a,b)=>a[3].localeCompare(b[3])||a[0].localeCompare(b[0]));
        page=0;render();
      }
    });
    markers.append(node);return node;
  }
  function line(from,to) {
    const node=document.createElementNS(legs.namespaceURI,'line');
    for(const [key,value] of Object.entries({x1:from.x,y1:from.y,x2:to.x,y2:to.y}))node.setAttribute(key,String(value));
    legs.append(node);
  }
  function render() {
    clear();if(!enabled || destroyed)return;
    const canvas=map.getCanvas(),w=canvas.clientWidth,h=canvas.clientHeight;
    // Pixel grouping combines exact coincidences and overlapping icons at this zoom.
    const groups=new Map();
    for(const row of points){if(!matches(row))continue;const p=map.project([row[1],row[2]]);if(p.x<-24||p.y<-24||p.x>w+24||p.y>h+24)continue;
      const key=`${Math.floor(p.x/44)}:${Math.floor(p.y/44)}`;
      if(!groups.has(key))groups.set(key,{x:p.x,y:p.y,items:[]});groups.get(key).items.push(row);
    }
    for(const g of groups.values())marker(g.x,g.y,g.items);
    if(!expanded)return;
    const original=map.project([expanded[0][1],expanded[0][2]]);
    const radius=expanded.length<=3?85:125;
    const center={x:Math.max(radius+45,Math.min(w-radius-45,original.x)),y:Math.max(radius+40,Math.min(h-radius-55,original.y))};
    // At most eight dated icons at once; large groups remain fully navigable.
    const batch=expanded.slice(page*8,page*8+8);
    batch.forEach((row,index)=>{
      const angle=-Math.PI/2+2*Math.PI*index/batch.length;
      const p={x:center.x+Math.cos(angle)*radius,y:center.y+Math.sin(angle)*radius};
      line(map.project([row[1],row[2]]),p);marker(p.x,p.y,[row],true);
    });
    if(expanded.length>8){
      const nav=document.createElement('div');nav.className='om-pages';nav.style.left=`${center.x}px`;nav.style.top=`${center.y}px`;
      for(const step of [-1,1]){const b=document.createElement('button');b.type='button';b.textContent=step<0?'‹':'›';b.ariaLabel=text(step<0?'obs_previous':'obs_next');b.disabled=page+step<0||(page+step)*8>=expanded.length;b.onclick=e=>{e.stopPropagation();page+=step;render();};nav.append(b);}
      const count=document.createElement('span');count.textContent=`${page*8+1}–${page*8+batch.length} / ${expanded.length}`;nav.append(count);markers.append(nav);
    }
  }
  function moonBadge(moon) {
    if(!moon || !['waxing','waning','full','new'].includes(moon.category) || !Number.isFinite(moon.illuminated_fraction))return null;
    const badge=document.createElement('figure');badge.className='om-moon';
    const caption=document.createElement('figcaption');caption.textContent=text(`obs_moon_${moon.category}`);
    badge.setAttribute('aria-label',`${text('obs_moon')} · ${caption.textContent}`);
    // Northern-hemisphere illustration: waxing lights the right side. The
    // terminator follows the computed fraction, not a fixed half-moon icon.
    const fraction=Math.max(0,Math.min(1,moon.illuminated_fraction)),curve=2*fraction-1;
    const prefix=`om-moon-${serial}`,terminator=Math.abs(26*curve);
    const path=`M32 6 A26 26 0 0 1 32 58 ${terminator<0.001?'L32 6':`A${terminator} 26 0 0 ${curve>=0?1:0} 32 6`} Z`;
    const craters='<g fill="#7f8c9c" opacity=".3"><ellipse cx="23" cy="22" rx="7" ry="8"/><ellipse cx="39" cy="19" rx="5" ry="6"/><ellipse cx="42" cy="35" rx="8" ry="10"/><circle cx="25" cy="42" r="5"/><circle cx="35" cy="49" r="3"/></g><g fill="none" stroke="#f4f6f7" stroke-opacity=".32"><circle cx="21" cy="34" r="4"/><circle cx="35" cy="26" r="3"/><circle cx="31" cy="50" r="2"/></g>';
    badge.innerHTML=`<svg viewBox="0 0 64 64" aria-hidden="true"><defs>
      <radialGradient id="${prefix}-light" cx="35%" cy="28%" r="75%"><stop stop-color="#fff9e8"/><stop offset=".55" stop-color="#dce3e9"/><stop offset="1" stop-color="#8795a7"/></radialGradient>
      <radialGradient id="${prefix}-dark" cx="35%" cy="28%" r="75%"><stop stop-color="#34455d"/><stop offset="1" stop-color="#101e32"/></radialGradient>
      <clipPath id="${prefix}-lit"><path d="${path}" transform="${moon.waxing?'':'translate(64 0) scale(-1 1)'}"/></clipPath>
      </defs><circle cx="32" cy="32" r="29" fill="#e8eef5"/><circle cx="32" cy="32" r="26" fill="url(#${prefix}-dark)"/>
      <g opacity=".14">${craters}</g><g clip-path="url(#${prefix}-lit)"><circle cx="32" cy="32" r="26" fill="url(#${prefix}-light)"/>${craters}</g>
      <circle cx="32" cy="32" r="26" fill="none" stroke="#8293a7" stroke-opacity=".3"/></svg>`;
    badge.append(caption);return badge;
  }
  async function detail(row, snapshot=revision, assistant=false) {
    closeDetail();bridge.closePopups();
    detailController=new AbortController();const body=document.createElement('section');body.className='om-detail';body.textContent=text('obs_loading');
    const point=map.project([row[1],row[2]]),mapHeight=map.getContainer().clientHeight;
    const availableHeight=Math.max(120,Math.min(460,Math.max(point.y,mapHeight-point.y)-50));
    body.style.maxHeight=`${availableHeight}px`;
    body.style.setProperty('--om-photo-height',`${Math.max(80,availableHeight-90)}px`);
    popup=new maplibregl.Popup({maxWidth:'330px',offset:18,closeOnClick:false,focusAfterOpen:false,className:'om-popup'}).setLngLat([row[1],row[2]]).setDOMContent(body).addTo(map);
    currentDetail=row; // Also allow toggling closed while the request is pending.
    assistantDetail=assistant;
    const current=popup;current.on('close',()=>{if(popup===current){detailController?.abort();popup=null;currentDetail=null;}});
    const photoUrls=[];
    current.on('close',()=>{for(const url of photoUrls)URL.revokeObjectURL(url);});
    try {
      const data=await get('detail',{id:row[0],revision:snapshot,lang:bridge.language()},detailController.signal);
      if(destroyed||(!enabled&&!assistant)||popup!==current)return;
      if(assistant && (data.revision!==snapshot || data.observation.id!==row[0] ||
          data.observation.coordinates?.[0]!==row[1] || data.observation.coordinates?.[1]!==row[2]))
        throw Error('observations_changed');
      body.replaceChildren();
      const title=document.createElement('h3');title.textContent=data.observation.species;body.append(title);
      if (data.observation.pending_validation) {
        const pending = document.createElement('strong');
        pending.textContent = {ca:'Pendent de validar',en:'Pending validation'}[bridge.language()] || 'Pendiente de validar';
        body.append(pending);
      }
      const fields=document.createElement('dl'),moon=moonBadge(data.observation.moon);
      if(moon)fields.classList.add('om-fields-with-moon');
      const contextValues=key=>data.observation[key].map((value,index)=>
        data.observation.gis?.[key]?.includes(index)?`${value} (${text('obs_gis_accepted')})`:value).join(', ');
      const coordinates=data.observation.coordinates;
      const coordinateText=Array.isArray(coordinates)&&coordinates.length===2&&coordinates.every(Number.isFinite)
        ?`${coordinates[1].toFixed(6)}, ${coordinates[0].toFixed(6)}`:'';
      const uncertainty=data.observation.uncertainty;
      const uncertaintyLabel={declared:'obs_precision_declared',assumed_unknown_500m:'obs_precision_assigned',manual:'obs_precision_manual'}[uncertainty?.origin];
      const uncertaintyText=Number.isFinite(uncertainty?.meters)
        ?`${uncertainty.meters.toLocaleString(bridge.language(),{maximumFractionDigits:3})} m${uncertainty.meters!==0&&uncertaintyLabel?' · '+text(uncertaintyLabel):''}`:'';
      const altitudeText=Number.isFinite(data.observation.altitude_m)
        ?`${data.observation.altitude_m.toLocaleString(bridge.language(),{maximumFractionDigits:1})} m`:'';
      for(const [key,value] of Object.entries({date:date(data.observation.date),altitude:altitudeText,area:data.observation.area,microarea:data.observation.microarea,coordinates:coordinateText,uncertainty:uncertaintyText,abundance:data.observation.abundance,hosts:contextValues('hosts'),forest:contextValues('forest'),observer:data.observation.observer,id:data.observation.id})){
        if ((key==='area' || key==='microarea') && !Object.hasOwn(data.observation,key)) continue;
        const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=text(`obs_${key}`);dd.textContent=value||text('obs_unknown');
        const group=document.createElement('div');group.className=`om-field om-field-${key}`;group.append(dt,dd);fields.append(group);
      }
      if(moon){const cell=document.createElement('div');cell.className='om-moon-cell';const dt=document.createElement('dt');dt.className='om-visually-hidden';dt.textContent=text('obs_moon');const dd=document.createElement('dd');dd.append(moon);cell.append(dt,dd);fields.append(cell);}
      body.append(fields);
      const footer=document.createElement('div');footer.className='om-detail-footer';
      const actions=document.createElement('div');actions.className='om-detail-actions';
      footer.append(actions);
      if(coordinateText){
        const maps=document.createElement('a');maps.className='om-google-maps';maps.textContent=text('obs_google_maps');
        maps.href=`https://www.google.com/maps/dir/?${new URLSearchParams({api:'1',destination:`${coordinates[1]},${coordinates[0]}`})}`;
        maps.target='_blank';maps.rel='noopener noreferrer';actions.append(maps);
        if(bridge.checkPrediction && data.observation.species_id){
          const check=document.createElement('button');check.type='button';check.className='om-check-prediction';check.textContent=text('obs_check_prediction');
          actions.append(check);
          check.onclick=async()=>{
            check.disabled=true;
            try{
              await bridge.checkPrediction(data.observation,()=>{if(enabled&&!destroyed&&!assistant)detail(row);},
                ()=>popup===current,closeDetail);
            }catch(error){
              if(popup===current){check.disabled=false;check.textContent=text('obs_check_error');}
            }
          };
        }
      }
      body.append(footer);
      if(data.observation.has_photo){
        const signal=detailController.signal;
        const loadPhoto=async size=>{
          const params=new URLSearchParams({id:row[0],revision:snapshot,size});
          const response=await bridge.fetch(`${bridge.config.apiBase}/observations/photo?${params}`,{cache:'no-store',signal});
          if(response.status===401||response.status===403){deactivate();throw Error('forbidden');}
          if(!response.ok)throw Error('photo_unavailable');
          const blob=await response.blob();
          if(signal.aborted||popup!==current)throw new DOMException('Closed','AbortError');
          const url=URL.createObjectURL(blob);photoUrls.push(url);return url;
        };
        const thumb=document.createElement('button');thumb.type='button';thumb.className='om-photo-thumb';thumb.title=thumb.ariaLabel=text('obs_photo_open');thumb.hidden=true;
        const image=document.createElement('img');image.alt=text('obs_photo');thumb.append(image);footer.prepend(thumb);
        const viewer=document.createElement('div');viewer.className='om-photo-viewer';viewer.hidden=true;
        const back=document.createElement('button');back.type='button';back.textContent=text('obs_photo_back');
        const large=document.createElement('img');large.alt=text('obs_photo');
        const message=document.createElement('p');message.setAttribute('role','status');
        viewer.append(back,large,message);body.append(viewer);
        const returnToDetails=()=>{viewer.hidden=true;fields.hidden=false;footer.hidden=false;thumb.hidden=false;thumb.focus();current.setLngLat(current.getLngLat());};
        back.onclick=returnToDetails;
        viewer.addEventListener('keydown',event=>{if(event.key==='Escape'){event.stopPropagation();returnToDetails();}});
        let largeUrl=null;
        thumb.onclick=async()=>{
          fields.hidden=true;footer.hidden=true;thumb.hidden=true;viewer.hidden=false;back.focus();message.textContent=text('obs_loading');
          body.scrollTop=0;current.setLngLat(current.getLngLat());
          try{largeUrl=largeUrl||await loadPhoto('large');large.src=largeUrl;message.textContent='';}
          catch(error){if(error.name!=='AbortError')message.textContent=text('obs_photo_error');}
        };
        image.onload=()=>{if(!signal.aborted&&popup===current){thumb.hidden=false;current.setLngLat(current.getLngLat());}};
        image.onerror=()=>thumb.remove();
        loadPhoto('thumb').then(url=>{image.src=url;}).catch(()=>thumb.remove());
      }
      current.setLngLat(current.getLngLat());
    }catch(error){if(error.name!=='AbortError'&&popup===current)body.textContent=text(error.message==='observations_changed'?'obs_changed':'obs_error');}
  }
  function collapse(){if(expanded){expanded=null;render();}}
  function moving(){expanded=null;clear();}
  function refreshLanguage(){button.title=button.ariaLabel=text(bridge.ownOnly?'obs_mine':'obs_show');legend.textContent=text('obs_outcome');for(const row of filterInputs)row.caption.textContent=text(`obs_outcome_${row.value}`);heading.textContent=text(bridge.ownOnly?'obs_mine':'obs_species');select.ariaLabel=text('obs_species');options();if(enabled){summary();render();if(currentDetail&&!assistantDetail)detail(currentDetail);}}
  for(const row of filterInputs)row.input.addEventListener('change',()=>{if(row.input.checked)filterChanged(row.value);});
  button.onclick=()=>enabled?deactivate():activate();select.onchange=choose;
  map.on('click',collapse);map.on('movestart',moving);map.on('moveend',render);map.on('resize',render);
  const escape=e=>{if(e.key==='Escape'){closeDetail();collapse();}};document.addEventListener('keydown',escape);
  refreshLanguage();
  function showRecord(item, snapshot) {
    const row=[item.id,...item.point,item.fecha];
    detail(row,snapshot,true);
    return ()=>{if(currentDetail===row)closeDetail();};
  }
  async function refreshRecords() {
    if (!enabled) return;
    const previous = outcome;
    await activate();
    if (enabled && abundanceFlags) {
      setOutcome(previous); options();
      await choose();
    }
  }
  return {refreshLanguage,refreshRecords,showRecord,destroy(){destroyed=true;deactivate();map.off('click',collapse);map.off('movestart',moving);map.off('moveend',render);map.off('resize',render);document.removeEventListener('keydown',escape);button.remove();panel.remove();layer.remove();}};
}
