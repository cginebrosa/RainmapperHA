/* Shared observation workspace. Point changes remain a draft until the form is saved. */
(() => {
  if (window.rainmapperObservationMapWorkspace) return;
  const labels=JSON.parse(document.getElementById('observation-map-labels').textContent);
  const t=key=>labels[key]||key;
  const element=(tag,text)=>{const el=document.createElement(tag);if(text!=null)el.textContent=text;return el;};
  const cache=new Map();let lastSearch=0;
  // Include polygon boundaries; holes exclude their interior, but not their boundary.
  function ringContains(ring,x,y) {
    let inside=false;
    for(let i=0,j=ring.length-1;i<ring.length;j=i++) {
      const [ax,ay]=ring[j],[bx,by]=ring[i];
      const cross=(x-ax)*(by-ay)-(y-ay)*(bx-ax);
      if(Math.abs(cross)<1e-12&&x>=Math.min(ax,bx)&&x<=Math.max(ax,bx)&&y>=Math.min(ay,by)&&y<=Math.max(ay,by))return 2;
      if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)inside=!inside;
    }
    return inside?1:0;
  }
  function containsPoint(geometry,point) {
    const polygons=geometry?.type==='Polygon'?[geometry.coordinates]:geometry?.type==='MultiPolygon'?geometry.coordinates:[];
    return polygons.some(rings=>{
      const outer=ringContains(rings[0]||[],point.lng,point.lat);
      return outer===2||(outer===1&&!rings.slice(1).some(ring=>ringContains(ring,point.lng,point.lat)===1));
    });
  }
  function coordinateQuery(query){
    query=query.replace(/º/g,'°').replace(/[′’‘]/g,"'").replace(/[″“”]/g,'"');
    const decimal='[+-]?(?:\\d+(?:\\.\\d*)?|\\.\\d+)';
    const match=query.match(new RegExp('^\\s*('+decimal+')(?:\\s*[,;]\\s*|\\s+)('+decimal+')\\s*$'));
    const comma=query.match(/^\s*([+-]?\d+(?:,\d+)?)\s*;\s*([+-]?\d+(?:,\d+)?)\s*$/);
    const pair=match?match.slice(1).map(Number):comma?comma.slice(1).map(v=>Number(v.replace(',','.'))):null;
    if(pair)return Math.abs(pair[0])<=90&&Math.abs(pair[1])<=180?pair:false;
    // Google Maps-style DMS coordinates are resolved locally, like decimals.
    // Hemisphere letters identify the axes even if longitude comes first.
    const component=String.raw`(\d{1,3})\s*°\s*(\d{1,2})\s*'\s*(\d{1,2}(?:[.,]\d+)?)\s*"\s*([NSEWO])`;
    const dms=query.match(new RegExp(`^\\s*${component}\\s*[,;]?\\s*${component}\\s*$`,'i'));
    if(dms){
      const coordinates=[];
      for(const parts of [dms.slice(1,5),dms.slice(5,9)]){
        const [degrees,minutes,seconds]=parts.slice(0,3).map(v=>Number(v.replace(',','.')));
        const hemisphere=parts[3].toUpperCase(),axis=/[NS]/.test(hemisphere)?0:1;
        const value=degrees+minutes/60+seconds/3600;
        if(minutes>=60||seconds>=60||value>(axis===0?90:180)||coordinates[axis]!==undefined)return false;
        coordinates[axis]=/[SWO]/.test(hemisphere)?-value:value;
      }
      return coordinates;
    }
    // Malformed coordinate input must not fall through to an online place search.
    return /^[+\-\d.,;\s]+$/.test(query)||/^\s*[+-]?\d+\s*°/.test(query)?false:null;
  }
  function initialView(data,first) {
    if(!data.location_missing)return {center:[first.lon,first.lat],zoom:15};
    const sites=data.known_sites||[],selected=sites.find(site=>site.kind==='micro_area'&&String(site.id)===data.assigned_micro_area_id);
    let west=Infinity,south=Infinity,east=-Infinity,north=-Infinity;
    function extend(coordinates) {
      if(!Array.isArray(coordinates))return;
      if(typeof coordinates[0]==='number'){
        const [lon,lat]=coordinates;if(!Number.isFinite(lon)||!Number.isFinite(lat)||Math.abs(lon)>180||Math.abs(lat)>90)return;
        west=Math.min(west,lon);east=Math.max(east,lon);south=Math.min(south,lat);north=Math.max(north,lat);
      } else coordinates.forEach(extend);
    }
    for(const site of selected?[selected]:sites)extend(site.geometry?.coordinates);
    // Same fallback view as the known-sites map. This is a camera, never an observation point.
    if(!Number.isFinite(west))return {center:[1.7,41.8],zoom:7};
    return {center:[(west+east)/2,(south+north)/2],zoom:selected?14:7,bounds:[[west,south],[east,north]],maxZoom:selected?16:9};
  }
  function attachSearch(map,node,lifetime) {
    const shell=node.parentElement,form=shell.querySelector('.observation-search-panel');if(!form)return;
    const input=form.querySelector('input'),status=form.querySelector('.observation-search-status'),results=form.querySelector('.observation-search-results'),submit=form.querySelector('button');
    const toggle=element('button');toggle.type='button';toggle.className='observation-map-control';toggle.dataset.observationSearchToggle='';toggle.title=t('search');toggle.setAttribute('aria-label',t('search'));toggle.setAttribute('aria-expanded','false');
    toggle.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"></circle><path d="m15 15 7 7"></path></svg>';
    shell.querySelector('.observation-map-controls').prepend(toggle);
    let request=null,marker=null;
    function stop(){request?.abort();request=null;submit.disabled=false;}
    function close(){form.hidden=true;toggle.setAttribute('aria-expanded','false');stop();}
    function show(place){close();marker?.remove();const el=element('div',place.name);el.className='observation-search-marker';el.style.pointerEvents='none';marker=new maplibregl.Marker({element:el,anchor:'bottom'}).setLngLat([place.lon,place.lat]).addTo(map);map.flyTo({center:[place.lon,place.lat],zoom:place.zoom||15,duration:600});input.blur();}
    toggle.addEventListener('click',()=>{if(!form.hidden){close();return;}form.hidden=false;toggle.setAttribute('aria-expanded','true');shell.querySelector('.observation-layer-panel').hidden=true;input.focus();},{signal:lifetime.signal});
    form.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close();toggle.focus();}},{signal:lifetime.signal});
    form.addEventListener('submit',async e=>{
      e.preventDefault();const query=input.value.trim().replace(/\s+/g,' ');if(query.length<2||query.length>160)return;
      stop();results.replaceChildren();marker?.remove();marker=null;
      const coords=coordinateQuery(query);
      if(coords!==null){if(coords===false)status.textContent=t('sites_coordinates_invalid');else show({name:coords.map(x=>x.toFixed(6)).join(', '),lat:coords[0],lon:coords[1],zoom:16});return;}
      const controller=new AbortController();request=controller;submit.disabled=true;
      const start=performance.now(),progress=()=>{if(request===controller&&!controller.signal.aborted)status.textContent=t('sites_search_loading')+' ('+Math.floor((performance.now()-start)/1000)+' s)';};
      progress();const interval=setInterval(progress,1000);let timedOut=false;
      const deadline=setTimeout(()=>{timedOut=true;controller.abort();},60000);
      controller.signal.addEventListener('abort',()=>{clearInterval(interval);clearTimeout(deadline);},{once:true});
      try {
        const c=map.getCenter(),params=new URLSearchParams({q:query,limit:'8',lat:c.lat.toFixed(1),lon:((((c.lng+180)%360+360)%360)-180).toFixed(1)}),key=params.toString();
        let places=cache.get(key);
        if(!places){
          await new Promise(resolve=>setTimeout(resolve,Math.max(0,1000-(Date.now()-lastSearch))));if(controller.signal.aborted)throw new DOMException('Aborted','AbortError');
          lastSearch=Date.now();const response=await fetch('https://photon.komoot.io/api/?'+params,{signal:controller.signal});if(!response.ok)throw Error('Photon '+response.status);
          const data=await response.json();places=(data.features||[]).filter(f=>f.geometry?.type==='Point'&&f.geometry.coordinates.every(Number.isFinite)).map(f=>({lon:f.geometry.coordinates[0],lat:f.geometry.coordinates[1],name:[...new Set(['name','city','county','state','country'].map(k=>f.properties?.[k]).filter(Boolean))].join(' · ')}));
          if(controller.signal.aborted)return;cache.set(key,places);if(cache.size>50)cache.delete(cache.keys().next().value);
        }
        if(request!==controller)return;
        for(const place of places){const button=element('button',place.name);button.type='button';button.addEventListener('click',()=>show(place),{signal:lifetime.signal});results.append(button);}
        status.textContent=t(places.length?'search_choose':'search_empty');
      } catch(error){if(request===controller&&(!controller.signal.aborted||timedOut))status.textContent=t(timedOut?'sites_search_timeout':'search_error');}
      finally{clearInterval(interval);clearTimeout(deadline);if(request===controller){request=null;submit.disabled=false;}}
    },{signal:lifetime.signal});
    return {close,dispose(){close();marker?.remove();toggle.remove();}};
  }
  // Hiding the dialog never cancels a write already in progress on HA.
  // Reuse the saved workspace, including sites without polygons in the selector.
  // The parent editor stays mounted so file inputs and unsaved evidence survive.
  function syncKnownSites({rows,geojson}) {
    const active=rows.filter(row=>!row.archived);
    const areas=new Map(active.filter(row=>row.kind==='area').map(row=>[row.id,row.name]));
    const choices=active.filter(row=>row.kind==='micro_area')
      .map(row=>[row.id,(areas.get(row.parent)||row.parent)+' · '+row.name])
      .sort((a,b)=>a[1].localeCompare(b[1]));
    const geometry=new Map(geojson.features.map(feature=>[feature.properties.key,feature.geometry]));
    const sites=active.filter(row=>row.has_geometry&&geometry.has(row.key)).map(row=>({
      kind:row.kind,id:row.id,name:row.name,area_id:row.kind==='area'?row.id:row.parent,
      geometry:geometry.get(row.key)
    }));
    document.getElementById('observation-known-sites-data').textContent=JSON.stringify(sites);
    for(const field of document.querySelectorAll('form.observation-form select[name="micro_area_id"]')){
      const selected=field.value;
      const options=choices.map(([id,label])=>new Option(label,id));
      if(selected&&!choices.some(([id])=>id===selected)){
        options.push(new Option(selected+' ('+t('archived')+')',selected));
      }
      field.replaceChildren(field.options[0],...options);
      field.value=selected;
    }
  }
  function manageSites(link){
    const fields=link.closest('form').elements,url=new URL(link.href);
    for(const axis of ['lat','lon'])url.searchParams.set('observation_'+axis,fields['location_'+axis]?.value||'');
    const micro=fields.micro_area_id?.value;
    if(micro){url.searchParams.set('kind','micro_area');url.searchParams.set('id',micro);}
    else {url.searchParams.delete('kind');url.searchParams.delete('id');}
    const dialog=element('dialog'),frame=element('iframe'),back=element('button','← '+t('back'));
    const loading=element('span',t('loading'));
    loading.setAttribute('role','status');
    dialog.className='observation-sites-dialog';
    frame.title=link.textContent.trim();
    dialog.setAttribute('aria-label',frame.title);
    frame.returnToObservation=workspace=>{
      if(workspace)syncKnownSites(workspace);
      dialog.close();
      dialog.remove();
      link.focus({preventScroll:true});
    };
    // Keep an exit available even if Ingress fails to load the workspace.
    const leave=()=>frame.leaveSites?frame.leaveSites():frame.returnToObservation();
    back.onclick=leave;
    dialog.oncancel=event=>{event.preventDefault();leave();};
    frame.onload=()=>{
      loading.remove();
      back.hidden=!!frame.leaveSites;
    };
    frame.src=url.href;
    dialog.append(back,loading,frame);
    document.body.append(dialog);
    dialog.showModal();
  }
  document.addEventListener('click',event=>{
    const link=event.target.closest('.observation-manage-sites-link');
    if(!link||event.defaultPrevented||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
    event.preventDefault();
    manageSites(link);
  });
  function siteProgress(card, name, calculate, moving) {
    const dialog=element('dialog'),title=element('h2',t(moving?'point_saving':'site_saving')),detail=element('p'),
          meter=element('progress'),clock=element('span'),action=element('button',t('site_hide')),
          indicator=element('button');
    dialog.className='site-save-dialog';
    dialog.setAttribute('aria-label',title.textContent);
    title.setAttribute('role','status');
    action.type=indicator.type='button';
    action.className='primary';
    indicator.className='site-save-indicator';
    indicator.hidden=true;
    detail.textContent=(calculate?t('site_processing')+' ':'')+t('site_wait');
    dialog.append(title,element('strong',name),detail,meter,clock,action);
    document.body.append(dialog,indicator);
    const started=Date.now();
    function tick(){
      const seconds=Math.floor((Date.now()-started)/1000);
      clock.textContent=Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
      indicator.textContent=title.textContent+' '+clock.textContent+' · '+name;
    }
    tick();
    const timer=setInterval(tick,1000);
    const locked=card.querySelectorAll('.observation-map-footer,.observation-site-map-shell');
    locked.forEach(node=>node.inert=true);
    function open(){indicator.hidden=true;dialog.showModal();}
    function hide(){dialog.close();indicator.hidden=false;}
    function remove(){dialog.close();dialog.remove();indicator.remove();}
    indicator.onclick=open;
    action.onclick=hide;
    dialog.oncancel=e=>{e.preventDefault();action.click();};
    open();
    return (message,reason='',destination=null)=>{
      clearInterval(timer);
      if(!destination)locked.forEach(node=>node.inert=false);
      title.textContent=message;
      dialog.setAttribute('aria-label',message);
      detail.textContent=reason;
      meter.remove();clock.remove();
      indicator.textContent=message+' · '+name;
      action.textContent=t(destination&&!destination.hash?'site_view':'site_map');
      action.onclick=()=>{
        remove();
        if(!destination)return;
        // A fragment change alone would leave the list and site catalogue stale.
        history.replaceState(history.state,'',destination);
        location.reload();
      };
      if(dialog.open)action.focus();
    };
  }
  async function saveMapChanges(card, form, mode, features) {
    const body=new URLSearchParams(new FormData(form));
    const moving=mode==='point';
    const area=mode==='area'||mode==='edit_area';
    const id=area?body.get('new_site_area_id'):body.get('edit_site_id')||body.get('micro_area_id');
    const name=moving?body.get('location_lat')+', '+body.get('location_lon'):
      body.get('new_site_name')||features.find(f=>f.properties.id===id&&
      f.properties.kind===(area?'area':'micro_area'))?.properties.name||id;
    const destination=new URL(card.querySelector('[data-modal-history-close]').href,location.href);
    if(area)destination.hash=card.closest('.modal-layer').id;
    const finish=siteProgress(card,name,mode.includes('micro_area'),moving);
    try {
      const response=await fetch(location.pathname+location.search,{
        method:'POST',headers:{'X-Rainmapper-Async':'1'},body
      });
      const result=await response.json();
      if(result.ok===false){
        finish(t(moving?'point_save_failed':'site_failed'),result.site_conflict?t('site_conflict'):result.error);
        return;
      }
      if(!response.ok||result.ok!==true||result.observation_id!==body.get('observation_id')||
          (!moving&&!(area?result.area_id:result.micro_area_id))){
        finish(t('site_unknown'));
        return;
      }
      finish(t(moving?'point_saved':area?'site_area_saved':'site_confirmed'),'',destination);
    } catch {finish(t('site_unknown'));}
  }
  function attach(map,node,data,first,features,assignment,setEditing) {
    const card=node.closest('.evidence-map-modal'),modal=node.closest('.modal-layer'),form=card.querySelector('[data-coordinate-form]');
    if(!form)return;
    const lifetime=new AbortController(),search=attachSearch(map,node,lifetime),preview=card.querySelector('.observation-point-preview');
    const start=card.querySelector('[data-coordinate-start]'),confirm=card.querySelector('[data-coordinate-confirm]'),cancel=card.querySelector('[data-coordinate-cancel]'),value=card.querySelector('[data-coordinate-value]'),dialog=form.querySelector('[data-coordinate-confirm-modal]');
    let editing=false,candidate=null,marker=null,revision=0,pending=null,busy=false,disposed=false,debounce=null;
    const disabled=new Map();
    function field(name,value){form.elements.namedItem(name).value=value;}
    function ready(){confirm.disabled=!candidate?.report||candidate.microId===null||(!modal.rainmapperDraftForm&&candidate.report.altitude_m==null);}
    function render() {
      preview.replaceChildren(element('h3',t(candidate.report?'point_ready':'point_start')));
      preview.append(element('p',candidate.lat.toFixed(7)+', '+candidate.lng.toFixed(7)));
      const micros=candidate.micros;
      preview.append(element('p',t('micro_label')+': '+(micros.length===1?micros[0].properties.name:t(micros.length?'micro_multiple':'micro_none'))));
      if(micros.length>1){const select=element('select');select.setAttribute('aria-label',t('micro_label'));select.append(new Option(t('micro_multiple'),''));for(const micro of micros)select.append(new Option(micro.properties.name,micro.properties.id));select.value=candidate.microId||'';select.addEventListener('change',()=>{candidate.microId=select.value||null;ready();});preview.append(select);}
      if(!candidate.report){preview.append(element('p',t(candidate.failed?'point_failed':'point_loading')));return;}
      const report=candidate.report,list=element('dl');
      list.append(element('dt',t('altitude')),element('dd',report.altitude_m==null?t('missing'):report.altitude_m+' m'));
      for(const [key,label] of [['host_ids','hosts'],['forest_type_ids','forest'],['soil_tendency_ids','soil'],['habitat_feature_ids','habitat']]){
        const ids=report.values?.[key]||[];list.append(element('dt',t(label)),element('dd',ids.length?ids.map(id=>candidate.labels?.[key]?.[id]||id).join(', '):t('missing')));
      }
      preview.append(list);if(report.gaps?.length)preview.append(element('small',t('gis_gaps')+': '+report.gaps.join(', ')));
      if(modal.rainmapperDraftForm)preview.append(element('small',t('point_draft_hint')));
    }
    // Serial requests: fast repeated clicks replace pending work, never fan out GIS work.
    async function drain() {
      if(busy||!pending||!editing||disposed)return;
      const item=pending;pending=null;busy=true;
      const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),30000);
      try {
        const url=new URL(location.href);url.pathname=url.pathname.replace(/\/mushrooms\/.*$/,'/api/mushrooms/observation-gis-preview');url.hash='';url.search=new URLSearchParams({location_lat:item.lat,location_lon:item.lng});
        const response=await fetch(url,{credentials:'same-origin',cache:'no-store',signal:controller.signal}),payload=await response.json();
        if(disposed||!editing||item.revision!==revision)return;
        if(!response.ok||!payload.ok||!payload.report)throw Error('GIS preview unavailable');
        candidate.report=payload.report;candidate.labels=payload.labels;render();ready();
      } catch(error){if(!disposed&&editing&&item.revision===revision){candidate.failed=true;render();}}
      finally{clearTimeout(timeout);busy=false;drain();}
    }
    function select(point) {
      if(!editing||disposed)return;
      const lat=Number(Number(point.lat).toFixed(7)),lng=Number(Number(point.lng).toFixed(7));
      if(!Number.isFinite(lat)||!Number.isFinite(lng)||Math.abs(lat)>90||Math.abs(lng)>180)return;
      const micros=features.filter(f=>f.properties.kind==='micro_area'&&containsPoint(f.geometry,{lat,lng}));
      candidate={lat,lng,micros,microId:micros.length===1?String(micros[0].properties.id):micros.length?null:'',report:null,revision:++revision};
      pending=candidate;confirm.disabled=true;preview.hidden=false;dialog.hidden=true;
      if(!marker)marker=new maplibregl.Marker({color:'#168cff'}).setLngLat({lat,lng}).addTo(map);else marker.setLngLat({lat,lng});
      marker.getElement().style.pointerEvents='none';render();clearTimeout(debounce);debounce=setTimeout(drain,180);
    }
    function stop() {
      revision++;pending=null;candidate=null;clearTimeout(debounce);editing=false;setEditing(false);
      card.classList.remove('is-coordinate-editing');node.classList.remove('coordinate-editing');map.getCanvas().style.cursor='';
      marker?.remove();marker=null;preview.hidden=true;dialog.hidden=true;confirm.disabled=true;cancel.disabled=true;start.disabled=false;value.hidden=true;
      disabled.forEach((v,control)=>{control.disabled=v;});disabled.clear();
      if(!disposed)map.resize();
    }
    function begin(){search?.close();setEditing(true);editing=true;card.classList.add('is-coordinate-editing');node.classList.add('coordinate-editing');map.getCanvas().style.cursor='crosshair';start.disabled=true;cancel.disabled=false;value.hidden=false;value.textContent=t('point_hint');assignment.querySelectorAll('button,input').forEach(control=>{disabled.set(control,control.disabled);control.disabled=true;});map.resize();}
    start.addEventListener('click',begin,{signal:lifetime.signal});cancel.addEventListener('click',stop,{signal:lifetime.signal});
    confirm.addEventListener('click',()=>{
      if(confirm.disabled||!candidate)return;
      field('location_lat',candidate.lat.toFixed(7));field('location_lon',candidate.lng.toFixed(7));field('altitude_m',candidate.report.altitude_m??'');field('micro_area_id',candidate.microId);field('gis_recovery_json',JSON.stringify(candidate.report));
      if(modal.rainmapperDraftForm){form.requestSubmit();return;}
      form.querySelector('[data-coordinate-confirm-text]').textContent=candidate.lat.toFixed(7)+', '+candidate.lng.toFixed(7);dialog.hidden=false;
    },{signal:lifetime.signal});
    dialog.querySelector('[data-coordinate-confirm-cancel]').addEventListener('click',()=>dialog.hidden=true,{signal:lifetime.signal});
    form.rainmapperSelectCoordinate=select;
    form.rainmapperCoordinateApplied=()=>{
      if(!candidate)return;
      first.lat=data.lat=candidate.lat;first.lon=data.lon=candidate.lng;data.assigned_micro_area_id=candidate.microId;data.location_missing=false;
      map.rainmapperPlaceObservationMarker(first);
      start.textContent=t('point_start');card.querySelector('.observation-gis-toggle').disabled=false;card.querySelector('.observation-site-map-legend').hidden=false;
      assignment.elements.micro_area_id.value=candidate.microId;
      for(const feature of features)feature.properties.assigned=String(feature.properties.id)===candidate.microId;
      map.getSource('known-sites').setData({type:'FeatureCollection',features});
      card.querySelector('[data-observation-map-summary]').textContent=(modal.rainmapperDraftForm?.elements.observation_id?.value||t('draft'))+' · '+first.lat.toFixed(6)+', '+first.lon.toFixed(6);
      const link=card.querySelector('.observation-site-map-legend a');if(link)link.href='https://www.google.com/maps?q='+first.lat+','+first.lon;
      const {known_sites:sharedSites,...pointData}=data;card.querySelector('.observation-site-map-data').textContent=JSON.stringify(pointData);
      stop();value.hidden=false;value.textContent=t('point_applied');assignment.querySelector('[data-site-assign]').hidden=true;
      assignment.querySelector('[data-site-proposal]').textContent=t('micro_label')+': '+(features.find(f=>f.properties.kind==='micro_area'&&String(f.properties.id)===data.assigned_micro_area_id)?.properties.name||t('micro_none'));
    };
    // Only the list map writes directly. The editor owns its unsaved draft.
    let savingSite=false;
    async function persist(event,mode){
      event.preventDefault();
      if(savingSite||event.target.closest('[inert]')||modal.id==='observation-map-draft')return;
      savingSite=true;
      try {await saveMapChanges(card,event.target,mode,features);}
      finally {savingSite=false;}
    }
    form.addEventListener('submit',event=>{
      if(!modal.rainmapperDraftForm){
        dialog.hidden=true;
        persist(event,'point');
      }
    },{signal:lifetime.signal});
    assignment.addEventListener('submit',async event=>{
      const mode=assignment.elements.new_site_kind.value,draft=modal.rainmapperDraftForm;
      if(!draft)return persist(event,mode);
      if(!mode)return;
      event.preventDefault();event.stopPropagation();if(savingSite)return;
      const geometryText=assignment.elements.new_site_geometry_json.value;if(!geometryText)return;
      const geometry=JSON.parse(geometryText),kind=mode.includes('micro_area')?'micro_area':'area',creating=!mode.startsWith('edit_');
      const id=kind==='micro_area'?assignment.elements.edit_site_id.value:assignment.elements.new_site_area_id.value;
      const parent=assignment.elements.new_site_area_id.value;
      const proposal=assignment.querySelector('[data-site-proposal]'),button=assignment.querySelector('[data-new-site-submit]');
      const base=location.pathname.replace(/\/mushrooms\/.*$/,''),request=async(url,options={})=>{
        const response=await fetch(url,{credentials:'same-origin',...options}),payload=await response.json();
        if(!response.ok||payload.ok===false)throw Error(payload.error||t('site_failed'));return payload;
      };
      if(kind==='micro_area'&&!data.location_missing&&!containsPoint(geometry,{lat:first.lat,lng:first.lon})){proposal.textContent=t('site_contains_point');return;}
      savingSite=true;button.disabled=true;proposal.textContent=t('site_saving');let persisted=false;
      try {
        const params=new URLSearchParams({kind,id:creating?'':id});if(creating){params.set('new','1');params.set('parent',parent);}
        const detail=await request(base+'/api/mushrooms/known-site-detail?'+params),template=document.createElement('template');template.innerHTML=detail.editor_html;
        const editor=template.content.querySelector('form');if(!editor)throw Error(t('site_failed'));
        if(disposed||modal.rainmapperDraftForm!==draft)return;
        const body=new URLSearchParams(new FormData(editor));body.set('geometry_json',geometryText);body.set('save_confirmation','1');
        body.set('known_site_action',(creating?'create_':'save_')+kind);if(creating)body.set('name',assignment.elements.new_site_name.value);
        const result=await request(base+'/mushrooms/known-sites',{method:'POST',headers:{Accept:'application/json'},body});persisted=true;
        const savedId=new URL(result.redirect,location.href).searchParams.get('id');
        const fresh=await request(base+'/api/mushrooms/known-sites-map');
        const rows=fresh.known_sites||[];if(disposed||modal.rainmapperDraftForm!==draft)return;data.known_sites=rows;
        document.getElementById('observation-known-sites-data').textContent=JSON.stringify(rows);
        if(kind==='micro_area'&&savedId){
          const field=draft?.elements.namedItem('micro_area_id');
          const site=rows.find(row=>String(row.id)===savedId&&row.kind==='micro_area');
          if(field){if(![...field.options].some(option=>option.value===savedId))field.add(new Option(site?.name||savedId,savedId));field.value=savedId;field.dispatchEvent(new Event('change',{bubbles:true}));}
          data.assigned_micro_area_id=savedId;assignment.elements.micro_area_id.value=savedId;
        }
        features.splice(0,features.length,...rows.map(site=>({type:'Feature',geometry:site.geometry,properties:{kind:site.kind,id:site.id,name:site.name,area_id:site.area_id,assigned:String(site.id)===data.assigned_micro_area_id}})));
        map.getSource('known-sites').setData({type:'FeatureCollection',features});
        assignment.querySelector('[data-new-site-cancel]').click();proposal.textContent=t('site_saved');
      } catch(error){proposal.textContent=(persisted?t('site_refresh_failed'):t('site_failed'))+' '+error.message;}
      finally{savingSite=false;button.disabled=false;}
    },{signal:lifetime.signal});
    card.querySelector('.observation-gis-toggle').disabled=!!data.location_missing;
    if(data.location_missing){start.textContent=t('point_set');begin();}
    const changed=()=>{if(location.hash!=='#'+modal.id){stop();search?.close();}};
    window.addEventListener('hashchange',changed,{signal:lifetime.signal});
    map.on('remove',()=>{disposed=true;stop();search?.dispose();lifetime.abort();delete form.rainmapperSelectCoordinate;delete form.rainmapperCoordinateApplied;});
  }
  window.rainmapperObservationMapWorkspace={attach,coordinateQuery,containsPoint,initialView,t};
})();
