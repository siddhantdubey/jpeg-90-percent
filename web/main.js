// Comparison player. Every image is a precomputed PNG from export.py; every score comes from findings.json.
const levels=f=>[0,...f.sweep]
const score=(f,photo,p,mode)=>f.scores[photo][p][mode]
const $=q=>document.querySelector(q)
const f=await (await fetch('./assets/findings.json')).json()
const stops=levels(f),slider=$('#slider'),compare=$('#compare')
let photo='coffee',mode='dct',held=false
const desc={coffee:'A heart in latte foam beside a recipe',chelsea:'Chelsea the cat',rocket:'Rocket lifting off'}
const reduced=stops.find(p=>f.scores.coffee[p].reducedSize)
$('[data-mode=bicubic]').textContent='Bicubic · '+reduced+'%'
const src=(p,m='dct')=>'./assets/'+photo+'-'+(p?m:'dct')+p+'.png'
const cache=new Map()
function preload(url){
  if(!cache.has(url)){
    const im=new Image()
    im.src=url
    cache.set(url,im)
  }
  return cache.get(url)
}
slider.max=stops.length-1
slider.value=stops.indexOf(f.hook)
stops.forEach((p,i)=>{
  const button=document.createElement('button')
  button.className='tick'
  button.textContent=p+'%'
  button.onclick=()=>{slider.value=i;slider.oninput()}
  $('#ticks').append(button)
})
function group(key,choose){
  for(const b of document.querySelectorAll('[data-'+key+']')){
    b.onclick=()=>{choose(b.dataset[key]);update()}
  }
}
group('photo',v=>photo=v)
group('mode',v=>{
  mode=v
  if(mode==='bicubic')slider.value=stops.indexOf(reduced)
})
function update(){
  const selected=stops[slider.value],p=held?stops[0]:selected
  const url=src(p,mode)
  const meta=f.photos[photo],row=f.scores[photo][p],count=row.masked
  $('figure').style.aspectRatio=meta.width+'/'+meta.height
  $('#fixed').hidden=mode!=='bicubic'
  preload(src(0))
  $('#image').src=preload(url).src
  $('#image').alt=desc[photo]+(p?' after masking':' original')
  $('#score').textContent=score(f,photo,p,p?mode:'dct').toFixed(3)
  $('#pct').textContent=p+'%'
  slider.setAttribute('aria-valuetext',selected+'% '+(mode==='bicubic'?'reduction':'masked'))
  compare.setAttribute('aria-pressed',String(held))
  compare.textContent=held?'Original · release to return':'Hold to see original'
  document.querySelectorAll('.tick').forEach((el,i)=>el.setAttribute('aria-pressed',String(i===Number(slider.value))))
  document.querySelectorAll('[data-photo],[data-mode]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.photo===photo||el.dataset.mode===mode)))
  const n=v=>v.toLocaleString('en-US')
  $('#explain').textContent=!p?'Original image.':mode==='dct'?
    'Changed '+n(row.nonzero)+' of '+n(meta.slots)+' coefficients ('+row.changedPercent.toFixed(2)+'%) across brightness and colour. The mask included '+n(meta.zeros)+' that were already zero.':
    mode==='nearest'?'Removed '+n(count/3)+' random pixels. Each gap takes the colour of the nearest kept pixel.':
    mode==='bicubic'?'Resized to '+row.reducedSize.join(' × ')+' pixels and back with bicubic filtering. Each small pixel blends nearby colours.':
    'Blacked out '+n(count/3)+' random pixels using the same mask as nearest fill. The black paint affects the score.'
}
slider.oninput=()=>{
  if(mode==='bicubic'&&stops[slider.value]!==reduced)mode='nearest'
  update()
}
function hold(v){if(held!==v){held=v;update()}}
compare.onpointerdown=e=>{compare.setPointerCapture(e.pointerId);hold(true)}
for(const ev of ['pointerup','pointercancel','lostpointercapture','blur'])compare.addEventListener(ev,()=>hold(false))
compare.oncontextmenu=e=>e.preventDefault()
compare.onkeydown=e=>{if([' ','Enter'].includes(e.key)){e.preventDefault();hold(true)}}
compare.onkeyup=()=>hold(false)
window.addEventListener('blur',()=>hold(false))
update()
