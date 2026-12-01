const grid=document.querySelector('#news-grid'), search=document.querySelector('#search'), category=document.querySelector('#category'), empty=document.querySelector('#empty');
let stories=[];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function render(){
 const q=search.value.toLowerCase().trim(), cat=category.value;
 const filtered=stories.filter(s=>(cat==='All'||s.category===cat)&&(!q||`${s.title} ${s.summary} ${s.source} ${s.category}`.toLowerCase().includes(q)));
 grid.innerHTML=filtered.map(s=>`<article class="news-card"><div class="card-top"><span class="tag">${esc(s.category||'AI News')}</span><time class="date">${esc(s.date_label||'Recent')}</time></div><h3>${esc(s.title)}</h3><p>${esc(s.summary||'Read the original source for details and context.')}</p><div class="card-bottom"><span>${esc(s.source||'Original source')}</span><a href="${esc(s.url)}" target="_blank" rel="noopener noreferrer">Read source ↗</a></div></article>`).join('');
 empty.hidden=filtered.length!==0;
 if(!filtered.length) grid.innerHTML='';
}
async function load(){
 try{
  const r=await fetch('/data/news.json',{cache:'no-store'});if(!r.ok)throw new Error('News feed unavailable');
  const data=await r.json();stories=Array.isArray(data.articles)?data.articles:[];
  document.querySelector('#updated').textContent=data.updated_at?`Last updated ${new Date(data.updated_at).toLocaleString()}`:'Latest stories';
  if(!stories.length)grid.innerHTML='<div class="loading-card">The next news update is being prepared. Please check back soon.</div>';
  else render();
 }catch(e){grid.innerHTML='<div class="loading-card">News could not be loaded right now. Please refresh shortly.</div>';document.querySelector('#updated').textContent='Feed temporarily unavailable';}
}
search.addEventListener('input',render);category.addEventListener('change',render);
document.querySelectorAll('[data-filter]').forEach(a=>a.addEventListener('click',()=>{category.value=a.dataset.filter;render()}));
document.querySelector('#year').textContent=new Date().getFullYear();load();