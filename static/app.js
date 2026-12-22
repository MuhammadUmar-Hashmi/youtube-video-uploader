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
  const response = await fetch(path, {method:'POST', headers:{'X-Studio':$('meta[name=studio]').content}, body});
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
  $('#account').textContent = state.auth || a.title || 'Connect YouTube';
  $('#list').replaceChildren();
  selected ||= state.rows[0]?.id;
  for(const item of state.rows) {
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
  if (!r) return;
  $('#intro').hidden = true;
  $('#editor').hidden = false;
  $('#heading').textContent = r.title;
  $('#status').textContent = r.stage;
  $('#render').hidden = r.style === 'mp4';
  $('#brief').hidden = r.style === 'mp4' || r.style === 'orbit';
  $('#path').textContent = '.studio/' + selected;
  $('fieldset').disabled = $('#render').disabled = !!(r.busy || r.video);
  $('#upload').disabled = !r.ready;
  $('#sheet').hidden = !r.sheet;
  $('#sheet').href = '/media/'+selected+'/sheet';
  $('#youtube').hidden = !r.video;
  $('#youtube').href = 'https://studio.youtube.com/video/'+encodeURIComponent(r.video)+'/edit';
  if (!previous) {
    $('#narration').hidden = fields.script.disabled = r.style !== 'orbit';
    fields.script.value = r.script || '';
    fields.title.value = r.title;
    fields.description.value = r.description;
    fields.kids.checked = !!r.kids;
    fields.synthetic.checked = !!r.synthetic;
    $('#mode').selectedIndex = r.publish ? 1 : 0;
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
  state = await (await fetch('/state')).json();
  draw();
}
$('#mode').onchange = () => {
  fields.date.required = !!$('#mode').selectedIndex;
  $('#date').hidden = !fields.date.required;
};
$('#start').onclick = $('#new').onclick = () => $('#create').showModal();
document.querySelectorAll('.close').forEach(b => b.onclick = () => b.closest('dialog').close());
$('#style').onchange = () => {
  $('#script').hidden = $('#style').value !== 'orbit';
  $('#script textarea').required = !$('#script').hidden;
  const file = $('input[type=file]');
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
    choose(data.id);
  } finally {button.disabled = false;}
};
$('#copy').onclick = async () => {
  await navigator.clipboard.writeText('Use the local faceless-shorts skill. In youtube-video-uploader/.studio/'+selected+
    ' customize this existing '+previous.style+' project for Beyond Ordinary. Topic: '+fields.title.value+
    '. Research sources, propose a 35-second English script and original shots for approval, then update script.json and src/shots.js in that folder. Leave uploading to me.');
  note('Prompt copied. Paste it into Codex.');
};
$('#account').onclick = () => {
  $('#message').textContent = state.account.title || state.auth || (state.configured ? 'Desktop client found' : 'Desktop client needed');
  $('#loginBtn').textContent = state.account.id ? 'Disconnect' : 'Sign in';
  $('#login').showModal();
};
$('#loginBtn').onclick = async () => {
  await post('/account/'+(state.account.id ? 'disconnect':'connect'));
  $('#login').close();
  await refresh();
};
function metadata() {
  const data = new FormData($('#details'));
  data.set('publish', fields.date.required && fields.date.value ? new Date(fields.date.value).toISOString() : '');
  return data;
}
$('#render').onclick = async () => {
  if (!confirm('Render the current project files? Unedited templates produce the example video. A successful render replaces the previous preview.')) return;
  const path = '/project/'+selected;
  await post(path+'/save', metadata());
  await post(path+'/render');
  await refresh();
};
$('#details').onsubmit = async e => {
  e.preventDefault();
  const action = e.submitter.value;
  const data = metadata();
  if (action === 'upload') {
    if (!state.account.id) return $('#account').click();
    const visibility = data.get('publish') ? 'Public on '+new Date(data.get('publish')).toLocaleString() : 'Private';
    if (!confirm('I reviewed this video and its audience settings. Upload to '+state.account.title+'?\n'+fields.title.value+'\nEducation · '+visibility)) return;
    data.set('approved','yes');
    data.set('owner',state.account.id);
  }
  await post('/project/'+selected+'/'+action, data);
  note(action === 'save' ? 'Details saved' : 'Upload queued');
  await refresh();
};
refresh();
setInterval(() => {
  if (state && (state.rows.some(r => r.busy) || state.auth === 'Waiting for Google')) refresh();
}, 2500);
