const $ = id => document.getElementById(id);
let rows = [], editing = null;
function add(parent, tag, text, cls = '') {
  const el = document.createElement(tag);
  el.textContent = text;
  el.className = cls;
  parent.append(el);
  return el;
}
async function api(path, method = 'GET', data) {
  const res = await fetch(path, {method, headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)});
  const result = await res.json();
  if (!res.ok) throw Error(typeof result.detail === 'string' ? result.detail : 'Check ticket length and CSV format.');
  return result;
}
function draw() {
  $('total').textContent = rows.length + ' tickets';
  $('charts').replaceChildren();
  for (const key of ['category','priority']) {
    const col = add($('charts'),'div','');
    for (const opt of Array.from($(key).options).slice(1)) {
      const count = rows.filter(t => t[key] === opt.value).length;
      const label = add(col,'label',opt.value);
      add(label,'b',count);
      const bar = add(label,'progress','');
      bar.max = rows.length || 1;
      bar.value = count;
    }
  }
  $('list').replaceChildren();
  for (const t of rows) {
    if (['category','priority'].some(k => $(k).value && $(k).value !== t[k])) continue;
    if (!t.ticket_text.toLowerCase().includes($('search').value.toLowerCase())) continue;
    const card = add($('list'),'article','');
    const line = add(card,'div','','line');
    add(line,'b','#'+t.id);
    add(line,'span',t.priority,t.priority);
    for (const value of [t.category,t.sentiment,t.assigned_team]) add(line,'span',value);
    add(line,'time',new Date(t.created_at).toLocaleString());
    add(card,'p',t.ticket_text);
    add(card,'blockquote','Draft reply · '+t.suggested_reply);
    const actions = add(card,'div','','actions');
    add(actions,'button','Edit').onclick = () => edit(t);
    add(actions,'button','Delete').onclick = () => {
      if (confirm('Delete ticket #'+t.id+' permanently?')) run(async () => {
        await api('/tickets/'+t.id,'DELETE');
        if (editing === t.id) edit(null);
        return 'Ticket deleted.';
      });
    };
  }
  if (!$('list').children.length) add($('list'),'section',rows.length ? 'No matching tickets.' : 'Your queue is empty. Submit a ticket or import a CSV to begin.');
}
function edit(t) {
  editing = t?.id ?? null;
  $('body').value = t?.ticket_text || '';
  $('title').textContent = t ? 'Edit #'+editing : 'New ticket';
  $('submit').textContent = t ? 'Save and triage' : 'Triage ticket';
  $('cancel').hidden = !t;
  $('upload').hidden = !!t;
  if (t) $('body').focus();
}
async function run(action) {
  $('status').className = '';
  $('status').textContent = 'Working…';
  document.querySelectorAll('button,textarea').forEach(el => el.disabled = true);
  try {
    const message = await action();
    rows = await api('/tickets');
    draw();
    $('status').textContent = message;
  } catch (e) {
    $('status').className = 'error';
    $('status').textContent = e.message;
  } finally {
    document.querySelectorAll('button,textarea').forEach(el => el.disabled = false);
  }
}
$('form').onsubmit = e => {
  e.preventDefault();
  run(async () => {
    const saved = await api(editing ? '/tickets/'+editing : '/triage',editing ? 'PUT':'POST',{ticket_text:$('body').value});
    edit(null);
    for (const id of ['search','category','priority']) $(id).value = '';
    return 'Saved #'+saved.id+' · '+saved.priority+' · '+saved.assigned_team;
  });
};
$('cancel').onclick = () => edit(null);
$('upload').onclick = () => $('file').click();
$('file').onchange = () => {
  const file = $('file').files[0];
  if (!file) return;
  $('file').value = '';
  run(async () => {
    if (file.size > 200000) throw Error('CSV exceeds 200 KB.');
    const saved = await api('/bulk','POST',{csv_text:await file.text()});
    return saved.length+' tickets imported.';
  });
};
for (const id of ['search','category','priority']) $(id).oninput = draw;
run(async () => {
  $('mode').textContent = (await api('/mode')).mode;
  return '';
});
