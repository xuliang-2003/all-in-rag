const $ = s => document.querySelector(s)
const icons = {
  bowl:'M2 11h20c0 5-4 9-10 9S2 16 2 11Zm6 11h8M7 8c-2-3 2-3 0-6m5 6c-2-3 2-3 0-6m5 6c-2-3 2-3 0-6',
  clock:'M3 12a9 9 0 1 0 2-5.7L2 9m0-5v5h5m5-2v5l3 2',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6',
  arrow:'M3 12h17m-7-7 7 7-7 7',
  close:'M5 5l14 14M19 5 5 19',
  swap:'M3 10a9 9 0 0 1 15-5l3 3m0-5v5h-5m5 6a9 9 0 0 1-15 5l-3-3m0 5v-5h5',
  save:'M6 3h12a1 1 0 0 1 1 1v17l-7-4-7 4V4a1 1 0 0 1 1-1Z',
  spark:'M12 2Q11 11 2 12q9 1 10 10 1-9 10-10Q13 11 12 2ZM4 2v4M2 4h4m14 12v6m-3-3h6'
}
const icon = n => '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+icons[n]+'"/></svg>'
document.querySelectorAll('[data-icon]').forEach(el=>el.outerHTML=icon(el.dataset.icon))
const esc = s => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const content = $('#content'), dialog=$('dialog'), input=$('#query')
let catalog, items, page='home', offset=0, category='全部', seq=0, current='', filter=''
const read = k => {try{return JSON.parse(localStorage.getItem('cook-'+k))||[]}catch{return []}}
const save = (k,v) => {try{localStorage.setItem('cook-'+k,JSON.stringify(v))}catch{}}
let saved=read('saved'), recent=read('recent')
async function api(path,question) {
  const res=await fetch('/api/'+path,question?{method:'POST',headers:{'Content-Type':'application/json','X-Recipe-App':'1'},body:JSON.stringify({question})}:{})
  if(!res.ok) throw Error('连接失败')
  return res.json()
}
function mark(id) {
  const active=saved.includes(id)
  return '<button class="mark '+(active?'on':'')+'" data-save="'+id+'" aria-pressed="'+active+'" aria-label="'+(active?'取消收藏':'收藏')+esc(items[id].name)+'">'+icon('save')+'</button>'
}
function cards(ids) {
  return '<div class="grid">'+ids.map(id=>{
    const d=items[id]
    const visual = d.photo?'<img loading="lazy" alt="" src="/photo/'+id+'">':'<div class="fallback">'+icon('bowl')+'</div>'
    return '<div class="card"><button data-open="'+id+'">'+visual+'<strong>'+esc(d.name)+'</strong><div class="meta">'+d.category+'<span>·</span><span aria-label="难度'+d.stars+'星" class="stars">'+'★'.repeat(d.stars)+'<em>'+'★'.repeat(5-d.stars)+'</em></span></div></button>'+mark(id)+'</div>'
  }).join('')+'</div>'
}
function home() {
  content.innerHTML='<div class="heading"><h2>'+icon('spark')+'今日灵感</h2><button id="swap">'+icon('swap')+'换一批</button></div>'+cards(catalog.featured.slice(offset,offset+4))
}
function library() {
  let ids=page==='saved'?saved.filter(id=>items[id]):catalog.items.map(d=>d.id)
  const all=ids.length
  ids=ids.filter(id=>(category==='全部'||items[id].category===category)&&items[id].name.includes(filter))
  if(page==='library') ids.sort((a,b)=>Number(items[b].photo)-Number(items[a].photo))
  $('#results').innerHTML=ids.length?cards(ids):'<p class="empty">'+(all?'没有匹配的菜谱，试试其他关键词。':'点菜谱右上角的书签，就能收藏到这里。')+'</p>'
}
function navigate(to) {
  page=to;seq++;current='';filter='';category='全部'
  $('#hero').hidden=to!=='home'
  document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.page===page))
  input.value=''
  if(page==='home') home()
  else {
    content.innerHTML='<div class="heading"><h2>'+(page==='saved'?'我的收藏':'菜谱大全')+'</h2><input id="filter" placeholder="按菜名查找" aria-label="按菜名查找"></div><div id="tabs">'+
    ['全部',...new Set(catalog.items.map(d=>d.category))].map(c=>'<button data-cat="'+c+'" class="'+(c==='全部'?'selected':'')+'">'+c+'</button>').join('')+'</div><div id="results"></div>'
    $('#filter').oninput=e=>{filter=e.target.value.trim();library()}
    library()
  }
  window.scrollTo(0,0)
}
const lines = s=>s.split('\n').filter(Boolean).map(x=>'<li>'+esc(x)+'</li>').join('')
async function search(q) {
  if(!q)return
  if(page!=='home')navigate('home')
  const request=++seq
  input.value=current=q
  content.innerHTML='<p class="empty">正在查找相关菜谱…</p>'
  try {
    const {mode,ids}=await api('search',q)
    if(request!==seq)return
    recent=[q,...recent.filter(x=>x!==q)].slice(0,15);save('recent',recent)
    let out='<div class="heading"><h2>'+icon('spark')+mode+'查询</h2><button data-page="home">返回推荐 '+icon('close')+'</button></div>'
    if(!ids.length){content.innerHTML=out+'<p class="empty">没有找到合适的菜谱。可以换个菜名，或减少一种食材。</p>';return}
    if(mode!=='推荐') {
      const d=await api('recipe/'+ids[0])
      if(request!==seq)return
      out+='<section class="extract"><h3>'+esc(d.name)+' · '+mode+'</h3>'+
        (mode==='食材'?'<ol class="part0">'+lines(d.parts[1])+'</ol>':'<ol>'+lines(d.parts[3].split('\n').slice(0,4).join('\n'))+'</ol>')+
        '<button class="link" data-open="'+d.id+'">完整步骤与用量 '+icon('arrow')+'</button></section>'
    }
    out+='<div id="ai"><button class="primary" id="ask">'+icon('spark')+'用千问解答</button>'+
      '<label><input type="checkbox" id="stream" checked> 流式显示</label>'+
      '<small>阿里云百炼 · '+esc(catalog.model)+' · 点击后可能计费 · 本次运行剩余 '+catalog.left+' 次</small></div><h3>相关菜谱</h3>'+cards(ids)
    content.innerHTML=out
    if(catalog.notice) $('#ai').textContent=catalog.notice
  } catch {if(request===seq)content.innerHTML='查询失败，请检查服务后重试。'}
}
async function readStream(res,onText) {
  const reader=res.body.getReader(), decoder=new TextDecoder()
  let buffer=''
  try {
    for(;;) {
      const {done,value}=await reader.read()
      if(done)throw Error('回答中断')
      buffer+=decoder.decode(value,{stream:true})
      let end
      while((end=buffer.indexOf('\n'))>=0) {
        const record=JSON.parse(buffer.slice(0,end))
        buffer=buffer.slice(end+1)
        if(record.done)return record
        if(typeof record.delta==='string')onText(record.delta)
      }
    }
  } finally {reader.releaseLock()}
}
async function ask() {
  const box=$('#ai'),stream=$('#stream').checked, question=current
  box.innerHTML='<div class="answer"><strong>千问解答</strong><p></p><small>正在向百炼提问…</small></div>'
  const text=box.querySelector('p'), status=box.querySelector('small')
  try {
    const res=await fetch('/api/answer',{method:'POST',
      headers:{'Content-Type':'application/json','X-Recipe-App':'1'},
      body:JSON.stringify({question,provider:'dashscope',stream})})
    const result=stream&&res.ok?await readStream(res,delta=>{
      text.textContent+=delta
      status.textContent='正在生成…'
    }):await res.json()
    catalog.left=Math.min(result.left??catalog.left,catalog.left)
    if(result.error){box.textContent=result.error;return}
    if(result.answer)text.textContent=result.answer
    if(!text.textContent)throw Error('无正文')
    status.textContent=(result.cached?'已使用缓存 · ':'')+'剩余 '+catalog.left+' 次 · 引用编号对应下方菜谱顺序'
  }catch{box.textContent='连接中断，未自动重试。仍可查阅下方菜谱。'}
}
function popup(html) {
  $('article').innerHTML=html
  if(!dialog.open)dialog.showModal()
  dialog.scrollTop=0
}
async function show(id){
  popup('正在打开菜谱…')
  const article=$('article')
  article.dataset.id=id
  try{
    const d=await api('recipe/'+id)
    if(!dialog.open||article.dataset.id!==id)return
    popup('<div class="title"><h2>'+esc(d.name)+'</h2>'+mark(id)+'</div><small>'+d.category+' · 难度 '+ '★'.repeat(d.stars)+'</small><p>'+esc(d.parts[0])+'</p>'+
    ['原料与工具','用量','做法','小贴士'].map((title,i)=>d.parts[i+1]?'<h3>'+title+'</h3><ol class="part'+i+'">'+lines(d.parts[i+1])+'</ol>':'').join('')+
    '<small>原文 · HowToCook / '+esc(d.path)+'</small>')
  }catch{article.textContent='打开失败，请重试。'}
}
$('#search').onsubmit=e=>{e.preventDefault();if(catalog)search(input.value.trim())}
dialog.onclick=e=>{if(e.target===dialog)dialog.close()}
document.addEventListener('click',e=>{
  const b=e.target.closest('button')
  if(!b||!catalog)return
  const {page:to,cat,open,save:id,replay}=b.dataset
  if(to)navigate(to)
  if(cat){category=cat;$('#tabs .selected').classList.remove('selected');b.classList.add('selected');library()}
  if(open)show(open)
  if(id){
    saved=saved.includes(id)?saved.filter(x=>x!==id):[id,...saved];save('saved',saved)
    document.querySelectorAll('[data-save="'+id+'"]').forEach(el=>el.outerHTML=mark(id))
    if(page==='saved')library()
  }
  if(b.closest('#ideas'))search(b.textContent)
  if(b.id==='swap'){offset=(offset+4)%catalog.featured.length;home()}
  if(b.id==='ask')ask()
  if(b.id==='close')dialog.close()
  if(b.id==='history'){
    $('article').dataset.id=''
    popup('<h2>提问历史</h2>'+(recent.length?recent.map((q,i)=>'<button class="row" data-replay="'+i+'">'+esc(q)+icon('arrow')+'</button>').join('')+'<button id="clear" class="link">清空历史</button>':'<p>还没有提问记录。</p>'))
  }
  if(b.id==='clear'){recent=[];save('recent',recent);dialog.close()}
  if(replay!==undefined){dialog.close();search(recent[+replay])}
})
api('catalog').then(data=>{
  catalog=data;items=Object.fromEntries(data.items.map(d=>[d.id,d]))
  $('#status').textContent=data.items.length+' 份菜谱 · '+(data.dense?'BGE + BM25 混合检索':'BM25 关键词检索')
  navigate('home')
}).catch(()=>content.textContent='菜谱服务尚未就绪，请稍后刷新。')
