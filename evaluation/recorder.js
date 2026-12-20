// No analytics, remote calls or persistent browser storage. Keep fields in this tab.
const $ = id => document.getElementById(id);
const tasks = [
  'Which city leads the ranking, and how many AQI reports support it?',
  'What share of winter PM2.5 readings exceeded the daily limit? Give the limit.',
  'Which Delhi station leads by Poor+ rate, and how many AQI reports does it have?',
  'Open an above-range AQI day. Explain why the original reading is retained.'
];
const roles = ['Student','Teacher','Analyst','Other'];
const names = ['Final_Project_Report.pdf','Evaluation_and_Ethics.pdf'];
const sessions = [1,2,3], steps = [1,2,3,4];
let active=null, busy=false, saved=false;
function show(i) {
  sessions.forEach(j => {
    $('session'+j).hidden=i!==j;
    $('tab'+j).setAttribute('aria-pressed',String(i===j));
  });
}
for (const i of sessions) {
  $('tabs').insertAdjacentHTML('beforeend','<button id="tab'+i+'">Participant '+i+'</button>');
  $('tab'+i).onclick=()=>show(i);
  const roleOptions=roles.map(r=>'<option>'+r+'</option>').join('');
  $('sessions').insertAdjacentHTML('beforeend',`<div id="session${i}">
    <div class="row" style="margin:20px 0 0"><h3>P${i}</h3><label class="role">Actual role <select id="role${i}"><option value="">Choose role</option>${roleOptions}</select></label></div>
    <div class="tasks" id="tasks${i}"></div><label>Observation or feedback, without names
    <textarea id="obs${i}" rows="2" maxlength="88" placeholder="What was difficult, or what worked well?"></textarea></label></div>`);
  for(const j of steps) {
    const key=i+''+j;
    $('tasks'+i).insertAdjacentHTML('beforeend',`<div class="task"><div><b>T${j}</b> &nbsp;${tasks[j-1]}<span>Time limit · ${j===1?60:90} seconds</span></div>
    <button id="run${key}">Start</button><select aria-label="P${i} T${j} outcome" id="out${key}"><option value="">Outcome</option><option value="P">Unassisted</option><option value="A">Assisted</option><option value="F">Failed</option></select>
    <label>Seconds<input type="number" id="time${key}" min="1" max="9999" step="1"></label></div>`);
    $('run'+key).onclick=()=>toggle(key);
  }
}
show(1);
function toggle(key){
 const btn=$('run'+key);
 if(active && active.key===key){
   clearInterval(active.timer);active.tick();active=null;
   btn.textContent='Start';btn.classList.remove('timer');
   document.querySelectorAll('.task button,nav button').forEach(t=>t.disabled=false);
   update();return;
 }
 if(active)return;
 if($('time'+key).value&&!confirm('Replace the existing time and outcome for this task?'))return;
 const start=Date.now(), tick=()=>{$('time'+key).value=Math.max(1,Math.ceil((Date.now()-start)/1000));};
 $('out'+key).value='';tick();active={key,tick,timer:setInterval(tick,500)};
 btn.textContent='Stop';btn.classList.add('timer');
 document.querySelectorAll('.task button,nav button').forEach(t=>t.disabled=t!==btn);
 window.open('dashboard/Air_Quality_Atlas.html','_blank','noopener');
 update();
}
function collect(){
 let n=0,pass=0,help=0,fail=0,people=0;const data={};
 for(const i of sessions){
  const role=$('role'+i).value, obs=$('obs'+i).value.trim();
  let completed=0;const row=[];
  for(const j of steps){
    const k=i+''+j,sec=Number($('time'+k).value),o=$('out'+k).value;
    if(!o || !Number.isInteger(sec)||sec<1||sec>9999)continue;
    const actual=(o==='P' && sec>(j===1?60:90))?'F':o;
    completed++;n++;if(actual==='P')pass++;else if(actual==='A')help++;else fail++;
    row.push('T'+j+' '+actual+' '+sec+'s');
  }
  if(completed===4&&role&&obs)people++;
  data['participant_'+i]=role+' | '+row.join(', ')+'. '+obs;
 }
 const metrics=pass+'/12 unassisted passes, '+help+' assisted, '+fail+' failed or late.';
 data.findings=metrics+' '+$('finding').value.trim();
 data.change=$('change').value.trim();data.retest=$('retest').value.trim();
 return {people,n,metrics,data};
}
function update(){
 saved=false;
 const s=collect();$('count').textContent=s.people+' / 3 sessions complete';
 $('total').textContent=s.n<12?s.n+' / 12 tasks recorded. Complete every task for a combined score.':s.metrics;
 $('state').textContent='';$('downloads').replaceChildren();
}
document.addEventListener('input',update);
function validated(){
 const c=collect();
 if(active)throw Error('Stop the running timer first.');
 if(c.people!==3)throw Error('Complete all four tasks, a role and one observation for each of the three participants.');
 if(!['finding','change','retest'].every(x=>$(x).value.trim()))throw Error('Record the main finding, revision and retest status.');
 if(!$('confirm').checked)throw Error('Confirm that the entries describe three real sessions.');
 return c.data;
}
async function fill(bytes,data,pages){
 const doc=await PDFLib.PDFDocument.load(bytes);
 if(doc.getPageCount()!==pages)throw Error('Unexpected report length. Select the reports from this edition.');
 const form=doc.getForm(), font=await doc.embedFont(PDFLib.StandardFonts.Helvetica);
 if(form.getFields().length!==6)throw Error('Expected six participant fields. Use the original editable reports from this edition.');
 for(const [key,raw] of Object.entries(data)){
   const value=raw.replace(/\s+/g,' ').trim(),field=form.getTextField(key);
   if(value.length>field.getMaxLength())throw Error('Shorten the entry for '+key+'.');
   if(!value.split(' ').every(w=>font.widthOfTextAtSize(w,8)<497))throw Error('A word is too long in '+key+'.');
   field.setText(value);field.setFontSize(8.5);field.updateAppearances(font);
 }
 const out=await doc.save({useObjectStreams:false});
 const check=(await PDFLib.PDFDocument.load(out)).getForm();
 for(const [key,val] of Object.entries(data)){
   if(check.getTextField(key).getText()!==val.replace(/\s+/g,' ').trim())throw Error('Report field verification failed.');
 }
 return out;
}
async function write(handle,bytes){
 const stream=await handle.createWritable();await stream.write(bytes);await stream.close();
}
async function processFiles(folder){
 if(busy)return;
 busy=true;const status=$('state');status.className='';status.textContent='';
 try{
   const entries=validated();
   let handles,files;
   if(folder){
     if(!window.showDirectoryPicker){$('fallback').open=true;throw Error('Use the alternative download option below.');}
     const dir=await window.showDirectoryPicker({mode:'readwrite'});
     handles=await Promise.all(names.map(n=>dir.getFileHandle(n)));
     files=await Promise.all(handles.map(h=>h.getFile()));
   }else{
     files=names.map(n=>Array.from($('files').files).find(f=>f.name===n));
     if(files.some(f=>!f))throw Error('Select both original PDF reports together.');
   }
   const original=await Promise.all(files.map(f=>f.arrayBuffer()));
   const revised=await Promise.all(original.map((b,i)=>fill(b,entries,i?2:15)));
   if(folder){
     if(!confirm('Write the observed sessions into both PDF reports? This replaces any previous entries in the six evaluation fields.'))return;
     let attempted=0;
     try{
       for(let i=0;i<2;i++){
         attempted=i+1;
         await write(handles[i],revised[i]);
         const actual=new Uint8Array(await (await handles[i].getFile()).arrayBuffer());
         if(actual.length!==revised[i].length||!actual.every((v,k)=>v===revised[i][k]))throw Error('Saved file verification failed.');
       }
     }catch(e){
       for(let i=0;i<attempted;i++)await write(handles[i],original[i]);
       throw Error('Save failed. Previous copies restored. Close the PDF viewer and retry.');
     }
     status.textContent='Saved and verified both PDF reports. The evaluation fields now match.';saved=true;
   }else{
     $('downloads').replaceChildren();
     revised.forEach((b,i)=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([b],{type:'application/pdf'}));a.download=names[i];a.textContent=names[i];$('downloads').append(a)});
     status.textContent='Both files are ready. Download each one and replace the matching file in reports.';
   }
 }catch(e){
  status.className='error';status.textContent=e.name==='AbortError'?'Folder selection cancelled.':e.message;
 }finally{busy=false}
}
$('save').onclick=()=>processFiles(true);$('download').onclick=()=>processFiles(false);
window.addEventListener('beforeunload',e=>{if(!saved&&(active||collect().n)){e.preventDefault();e.returnValue=''}});
update();
