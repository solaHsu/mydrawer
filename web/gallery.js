"use strict";
const byId = id => document.getElementById(id);
let photos = [], onlyStars = false, count = 60, busy = false;
const notice = msg => {byId('notice').textContent = msg};
function screen(online, loggedIn) {
  byId('library').hidden = !loggedIn;
  byId('logoutBtn').hidden = !loggedIn;
  byId('signin').hidden = loggedIn;
  byId('status').textContent = !online ? '连接中断' : '服务器已连接';
  byId('status').classList.toggle('connected',online);
  if (!loggedIn) {
    byId('preview').close();
    byId('full').removeAttribute('src');
    byId('tiles').replaceChildren();
    byId('caption').textContent = '';
    byId('query').value = '';
    byId('total').textContent = '';
    notice('');
    photos = [];
  }
}
async function api(path, body) {
  const options = body === undefined ? {} : {method:'POST', headers:{'X-DrawAI':'library'},body};
  const res = await fetch('/api/'+path, options);
  if (res.status === 401) {
    screen(true,false);
    throw Error(path==='login' ? '密钥不正确，请重新输入' : '请输入密钥');
  }
  if (!res.ok) {
    const msg = {415:'无法识别图片',413:'文件过大或超过 4800 万像素',507:'剩余磁盘空间不足，已停止导入'};
    throw Object.assign(Error(msg[res.status] || '请求失败 '+res.status),{status:res.status});
  }
  return res.json();
}
async function refresh() {
  const [items, storage] = await Promise.all([api('photos'),api('storage')]);
  photos = items;
  screen(true,true);
  byId('status').textContent = '图库可用 '+(storage.available/1024**3).toFixed(1)+' GiB';
  byId('status').title = '已为系统预留 '+storage.reserved/1024**3+' GiB';
  render();
}
function tile(photo) {
  const item = document.createElement('article');
  item.innerHTML = '<button class="photo"><img loading="lazy" alt=""><span></span></button><button class="star"><svg><use href="#heart"/></svg></button>';
  item.querySelector('span').textContent = photo.name;
  item.querySelector('img').src = '/img/'+photo.id+'/thumb';
  item.querySelector('.photo').onclick = () => {
    byId('caption').textContent = photo.name;
    byId('full').src = '/img/'+photo.id+'/original';
    byId('preview').showModal();
  };
  const star = item.querySelector('.star');
  function paint() {
    star.setAttribute('aria-pressed', Boolean(photo.star));
    star.title = photo.star ? '取消收藏' : '收藏图片';
  }
  paint();
  star.onclick = async () => {
    star.disabled = true;
    try {
      photo.star = (await api('photos/'+photo.id+'/star',photo.star?'0':'1')).star;
      if (onlyStars) render(); else paint();
    } catch (err) {notice(err.message)}
    finally {star.disabled = false}
  };
  return item;
}
function render() {
  const q = byId('query').value.trim().toLowerCase();
  const list = photos.filter(p=>(!onlyStars || p.star) && p.name.toLowerCase().includes(q));
  if (byId('order').value === 'old') list.reverse();
  if (byId('order').value === 'name') list.sort((a,b)=>a.name.localeCompare(b.name,'zh-CN',{numeric:true}));
  byId('total').textContent = list.length+' 张';
  byId('welcome').hidden = Boolean(photos.length || onlyStars || q);
  byId('none').hidden = Boolean(list.length || !byId('welcome').hidden);
  byId('tiles').replaceChildren(...list.slice(0,count).map(tile));
  byId('more').hidden = list.length <= count;
}
function filter(stars) {
  onlyStars = stars;
  count = 60;
  byId('all').classList.toggle('current',!stars);
  byId('stars').classList.toggle('current',stars);
  render();
}
async function upload(files) {
  if (busy || !files.length || byId('library').hidden) return;
  if (!confirm('将 '+files.length+' 个文件的原图（含原始元数据）上传到网站服务器？本机文件保持不变。')) return;
  busy = true;
  for (const id of ['choose','start','logoutBtn']) byId(id).disabled = true;
  let ok = 0, dup = 0, errors = 0, last = '';
  for (const file of files) {
    notice('正在导入 '+(ok+dup+errors+1)+' / '+files.length);
    try {
      if (file.size > 32*1024*1024) throw Error('超过 32 MB');
      const result = await api('photos?name='+encodeURIComponent(file.name),file);
      if (result.duplicate) dup++; else ok++;
    } catch (err) {
      errors++; last = ' · '+file.name+' '+err.message;
      if (byId('library').hidden || err instanceof TypeError || err.status>=500) break;
    }
  }
  busy = false;
  for (const id of ['choose','start','logoutBtn']) byId(id).disabled = false;
  if (byId('library').hidden) return;
  notice('已导入 '+ok+' 张 · 跳过重复 '+dup+' 张 · 失败 '+errors+' 张 · 未处理 '+(files.length-ok-dup-errors)+' 张'+last);
  byId('query').value='';
  filter(false);
  try {await refresh()} catch {notice(byId('notice').textContent+' · 请检查连接并刷新')}
}
byId('login').onsubmit = async event => {
  event.preventDefault();
  byId('error').textContent='';
  try {
    await api('login',byId('key').value.trim());
    byId('key').value='';
    await refresh();
  } catch (err) {byId('error').textContent=err.message}
};
byId('logoutBtn').onclick = async () => {
  try {await api('logout','');location.reload()} catch (err) {notice(err.message)}
};
byId('stars').onclick=()=>filter(true);
byId('all').onclick=()=>filter(false);
byId('more').onclick=()=>{count+=60;render()};
byId('query').oninput=byId('order').onchange=()=>filter(onlyStars);
byId('closeBtn').onclick=()=>byId('preview').close();
byId('start').onclick=byId('choose').onclick=()=>byId('files').click();
byId('files').onchange=event=>{upload([...event.target.files]);event.target.value=''};
window.ondragover=event=>event.preventDefault();
window.ondrop=event=>{event.preventDefault();upload([...event.dataTransfer.files])};
api('status').then(status=>status.logged_in ? refresh() : screen(true,false)).catch(err=>{
  if (err.message!=='请输入密钥') {
    screen(false,false);
    byId('error').textContent='无法连接，请检查网络后刷新';
  }
});
