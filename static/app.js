const $ = s => document.querySelector(s);
const fields = $('#details').elements;
let selected, state, previous, timer;
function note(text) {
  const toast = $('#toast');
  document.body.append(toast);
  toast.hidden = false;
  toast.textContent = text;
  clearTimeout(timer);
  timer = setTimeout(() => toast.hidden = true, 5000);
}
async function post(path, body) {
  const response = await fetch(path, {method:'POST', headers:{'X-Channel':state?.account.id||'', 'X-Studio':$('meta[name=studio]').content}, body});
  if (!response.ok) throw Error((await response.text()).slice(0,250));
  return response.json();
}
window.onunhandledrejection = e => {
  const dlg = $('dialog[open]');
  if (dlg) dlg.close();
  note(e.reason.message);
};
function choose(id) {
  selected = id;
  previous = null;
  draw();
}
function draw() {
  const a = state.account;
  $('#switch').replaceChildren(...state.channels.map(x=>new Option(x.title+' · '+x.id.slice(-5),x.id,false,x.id===a.id)));
  $('#switch').hidden=!a.id;
  $('#overview').textContent=state.channels.length+' connected · '+state.rows.length+' projects';
  $('#calendar').replaceChildren(...state.rows.filter(x=>x.video&&x.publish&&Date.parse(x.publish)>Date.now()).sort((x,y)=>Date.parse(x.publish)-Date.parse(y.publish)).map(x=>{
    const el=document.createElement('li');el.textContent=new Date(x.publish).toLocaleString()+' · '+x.title;return el;
  }));
  $('#account').textContent = state.auth || a.title || 'Connect YouTube';
  $('#list').replaceChildren();
  const filter=$('#filter').value;
  const rows=state.rows.filter(x=>!filter||(filter==='draft'?!x.video:filter==='scheduled'?x.video&&Date.parse(x.publish)>Date.now():!!x.video));
  if(!rows.some(x=>x.id===selected)){selected=rows[0]?.id;previous=null}
  for(const item of rows) {
    const btn = document.createElement('button');
    btn.textContent = item.title;
    const label = document.createElement('span');
    label.textContent = item.style + ' · ' + item.stage;
    btn.append(label);
    btn.onclick = () => choose(item.id);
    if(item.id === selected) btn.className = 'active';
    $('#list').append(btn);
  }
  const r = state.rows.find(v => v.id === selected);
  if (!r){$('#editor').hidden=true;$('#intro').hidden=false;$('video').removeAttribute('src');return;}
  $('#intro').hidden = true;
  $('#editor').hidden = false;
  $('#heading').textContent = r.title;
  $('#status').textContent = r.stage;
  $('#render').hidden = r.style === 'mp4';
  $('#brief').hidden = r.style === 'mp4' || r.style === 'orbit';
  $('#path').textContent = '.studio/' + selected;
  $('fieldset').disabled = !!r.busy;
  $('#render').disabled = !!(r.busy || r.video);
  $('#mode option[value=keep]').disabled = !r.video;
  $('#edit').hidden = !r.video;
  $('#edit').textContent = a.editing ? 'Update on YouTube' : 'Enable editing';
  $('#pipeline').hidden = !!r.video || r.style === 'mp4';
  $('#upload').hidden = $('button[value=save]').hidden = !!r.video;
  fields.kids.disabled = fields.synthetic.disabled = !!r.video;
  $('#upload').disabled = !r.ready;
  $('#sheet').hidden = !r.sheet;
  $('#sheet').href = '/media/'+selected+'/sheet';
  $('#youtube').hidden = !r.video;
  $('#youtube').href = 'https://studio.youtube.com/video/'+encodeURIComponent(r.video)+'/edit';
  if (!previous || previous.video !== r.video) {
    $('#audioTools').hidden=!!r.video||r.style==='mp4';
    $('#reference').textContent=r.source?'Engineering reference · '+r.source:'';
    $('#tracks').replaceChildren();
    for(const track of ['voice','music','effects']){
      const label=document.createElement('label');
      label.textContent=track+(r.mix?' · replace':'');
      const input=document.createElement('input');input.type='file';input.accept='.wav';input.name='track_'+track;
      if(r.mix){const player=document.createElement('audio');player.controls=true;player.preload='none';player.src='/media/'+r.id+'/'+track;label.append(player)}
      label.append(input);$('#tracks').append(label)
    }
    fields.musicLevel.value=r.mix?.music??-28;
    fields.fxLevel.value=r.mix?.effects??-26;
    fields.cues.value=(r.mix?.cues||[]).map(a=>a.join(', ')).join('\n');
    $('#storyTools').hidden = fields.voice.disabled = !!r.video || !r.shots;
    fields.voice.disabled ||= !!r.mix; fields.voice.closest('label').hidden=!!r.mix; fields.voice.value = r.voice || 'am_fenrir';
    $('#shots').replaceChildren(...(r.shots || []).map((shot,i)=>{
      const li = document.createElement('li');
      li.textContent = shot+' · '+r.script.split('\n')[i];
      return li;
    }));
    $('#narration').hidden = fields.script.disabled = !!r.video || (!r.shots && r.style !== 'orbit');
    fields.script.value = r.script || '';
    fields.title.value = r.title;
    fields.description.value = r.description;
    fields.kids.checked = !!r.kids;
    fields.synthetic.checked = !!r.synthetic;
    $('#mode').value = r.video ? 'keep' : r.publish ? 'schedule' : 'private';
    fields.date.value = r.publish ? new Date(Date.parse(r.publish)-new Date(r.publish).getTimezoneOffset()*60000).toISOString().slice(0,16) : '';
    $('#mode').onchange();
  }
  if (!previous || previous.busy !== r.busy || previous.ready !== r.ready) {
    const vid = $('video');
    vid.hidden = $('#download').hidden = !r.ready;
    $('#placeholder').hidden = !!r.ready;
    vid.pause();
    vid.removeAttribute('src');
    if (r.ready) vid.src = $('#download').href = '/media/'+selected+'/movie';
    vid.load();
  }
  previous = r;
}
async function refresh() {
  const next=await (await fetch('/state')).json(); if(state?.account.id!==next.account.id){selected=null;previous=null;$('#filter').value=''} state=next;
  draw();
}
$('#mode').onchange = () => {
  fields.date.required = $('#mode').value === 'schedule';
  $('#pipeline').disabled = $('#mode').value !== 'private';
  $('#date').hidden = !fields.date.required;
};
$('#start').onclick = $('#new').onclick = () => $('#create').showModal();
document.querySelectorAll('.close').forEach(b => b.onclick = () => b.closest('dialog').close());
$('#style').onchange = () => {
  $('#script').hidden = $('#style').value !== 'orbit';
  $('#script textarea').required = !$('#script').hidden;
  const file = $('#project input[type=file]');
  file.disabled = file.hidden = $('#style').value !== 'mp4';
  file.required = !file.disabled;
};
$('#style').onchange();
$('#project').onsubmit = async e => {
  e.preventDefault();
  const button = e.submitter;
  button.disabled = true;
  try {
    const data = await post('/new', new FormData(e.target));
    $('#create').close();
    e.target.reset();
    $('#style').onchange();
    await refresh();
    $('#filter').value='';choose(data.id);
  } finally {button.disabled = false;}
};
$('#copy').onclick = async () => {
  if(previous.style==='concrete'){
    await navigator.clipboard.writeText('Produce a verified engineering story in .studio/'+selected+'. Use a visual puzzle, human reaction, cutaway and reveal. Verify the mechanism against primary sources and record URLs. Adapt script.json and src/shots.js together. Match recorded audio and cues. No upload.');
    return note('Engineering prompt copied.')
  }
  if(previous.shots) {
    await navigator.clipboard.writeText('Create an original fictional two-part mystery in the local project youtube-video-uploader/.studio/'+selected+
      '. Topic: '+fields.title.value+'. Match the selected story part. Use a contradiction, three visible clues, and a reveal that changes their meaning. Adapt script.json and src/shots.js together. Keep the fiction label, character continuity and smaller subtitles. Leave publication to me.');
    return note('Fiction prompt copied.');
  }
  await navigator.clipboard.writeText('Use the local faceless-shorts skill. In youtube-video-uploader/.studio/'+selected+
    ' customize this existing '+previous.style+' project for '+(state.account.brand||state.account.title||'my channel')+'. Topic: '+fields.title.value+
    '. Research sources, propose a 35-second English script and original shots for approval, then update script.json and src/shots.js in that folder. Leave uploading to me.');
  note('Prompt copied. Paste it into Codex.');
};
$('#filter').onchange=()=>{previous=null;draw()};
$('#channels').onclick=()=>$('#account').click();
$('#switch').onchange=async e=>{
 const d=new FormData();d.set('id',e.target.value);
 try{await post('/account/switch',d)}finally{await refresh()}
};
$('#settings').onclick=()=>{
 if(!state.account.id)return $('#account').click();
 for(const el of $('#preferences').elements)if(el.name)el.value=state.account[el.name];
 $('#prefs').showModal()
};
$('#preferences').onsubmit=async e=>{e.preventDefault();await post('/account/settings',new FormData(e.target));$('#prefs').close();await refresh()};
$('#addChannel').onclick=async()=>{await post('/account/connect');$('#login').close();await refresh()};
$('#account').onclick = () => {
  $('#addChannel').hidden=!state.account.id;
  $('#upgradeBox').hidden = !state.account.id || state.account.editing;
  $('#message').textContent = state.account.title || state.auth || (state.configured ? 'Desktop client found' : 'Desktop client needed');
  $('#loginBtn').textContent = state.account.id ? 'Disconnect' : 'Sign in';
  $('#login').showModal();
};
$('#upgrade').onclick = async () => {
  await post('/account/upgrade');
  $('#login').close();
  await refresh();
};
$('#loginBtn').onclick = async () => {
  if(state.account.id&&!confirm('Disconnect '+state.account.title+'? Projects stay on disk.'))return;
  await post('/account/'+(state.account.id ? 'disconnect':'connect'));
  $('#login').close();
  await refresh();
};
function metadata() {
  const data = new FormData($('#details'));
  if(previous.video||previous.style==='mp4')for(const k of ['musicLevel','fxLevel','cues','track_voice','track_music','track_effects'])data.delete(k);
  if(!Array.from(data).some(([k,v])=>k.startsWith('track_')&&v.size)&&!previous.mix)for(const k of ['musicLevel','fxLevel','cues'])data.delete(k);
  data.set('publish', fields.date.required && fields.date.value ? new Date(fields.date.value).toISOString() : '');
  return data;
}
$('#render').onclick = async () => {
  if (!confirm('Render the current project files? Unedited templates produce the example video. A successful render replaces the previous preview.')) return;
  const path = '/project/'+selected;
  await post(path+'/save', metadata());
  previous=null;await post(path+'/render');
  await refresh();
};
$('#details').onsubmit = async e => {
  e.preventDefault();
  const action = e.submitter.value;
  const data = metadata();
  if (action !== 'save') {
    if (!state.account.id || (action === 'edit' && !state.account.editing)) return $('#account').click();
    const visibility = data.get('publish') ? 'Public on '+new Date(data.get('publish')).toLocaleString() : $('#mode').selectedOptions[0].text;
    const task = action === 'pipeline' ? 'Render current files and upload automatically without preview. Unedited templates include sample scenes.' :
      action === 'edit' ? 'Update the existing video '+previous.video+'?' : 'Upload this reviewed video?';
    if (!confirm(task+'\n'+state.account.title+' ('+state.account.id+') · '+visibility+'\n'+fields.title.value+'\n'+fields.description.value)) return;
    data.set('approved','yes');
    data.set('owner',state.account.id);
  }
  const result = await post('/project/'+selected+'/'+action, data);
  previous=null;
  note(action === 'edit' ? 'YouTube visibility · '+result.visibility : action === 'save' ? 'Details saved' : 'Upload queued');
  await refresh();
};
refresh();
setInterval(() => {
  if (state && (state.rows.some(r => r.busy) || state.auth === 'Waiting for Google')) refresh();
}, 2500);
