const $=id=>document.getElementById(id);
const records=JSON.parse($('records').textContent);
const suites=[
 ['LIBERO','', 'Each task ran 50 times. Spatial and Object tied for the highest success rate at 99.6%.'],
 ['Goal','goal','The policy followed different goals in a shared workspace, from opening drawers to moving objects.','Middle drawer|Bowl on stove|Bottle on cabinet|Bowl in top drawer|Bowl on cabinet|Slide plate|Cheese in bowl|Turn on stove|Bowl on plate|Bottle on rack'],
 ['Spatial','spatial','Each task specifies which black bowl to move to the plate. The labels show where the target bowl starts.','Between plate and ramekin|Next to ramekin|Table center|On cookie box|Inside top drawer|On ramekin|Next to cookie box|On stove|Next to plate|On wooden cabinet'],
 ['Object','object','The instruction names one item to pick up and place in the basket. Only the BBQ sauce task had failed trials.','Alphabet soup|Cream cheese|Salad dressing|BBQ sauce|Ketchup|Tomato sauce|Butter|Milk|Chocolate pudding|Orange juice'],
 ['Long','10','LIBERO-10 tests multi-step instructions. Putting two moka pots on the stove was the hardest task, with 40 successes in 50 trials.','Soup and tomato sauce|Cream cheese and butter|Stove and moka pot|Bowl in bottom drawer|Two mugs on plates|Book in caddy|Mug and pudding|Soup and cream cheese|Two moka pots|Mug in microwave']
];
const pct=n=>n.toFixed(1);
const totals=suites.map((s,i)=>i?records['libero_'+s[1]].successes:Object.values(records).reduce((a,b)=>a+b.successes,0));
const rates=totals.map((n,i)=>n/(i?5:20));
function button(group,label,callback){
 const el=document.createElement('button');el.innerHTML=label;el.onclick=callback;$(group).append(el);return el;
}
function mark(nodes,selected){Array.from(nodes).forEach(el=>el.setAttribute('aria-pressed',el===selected));}
function select(i){
 const [name,key,desc,labels]=suites[i];
 mark($('metrics').children,$('metrics').children[i]);
 $('score').innerHTML=pct(rates[i])+'<span>%</span>';
 $('count').textContent=i?'10 tasks · 500 trials':'40 tasks · 2,000 trials';
 $('note').textContent=totals[i].toLocaleString('en-US')+' successful trials. '+desc;
 const tasks=i?Object.values(records['libero_'+key].tasks):[];
 const bars=i?labels.split('|').map((t,j)=>[t,tasks[j].success_rate*100,tasks[j].task_description]):suites.slice(1).map((s,j)=>[s[0],rates[j+1],s[0]]);
 $('bars').className=i?'tasks':'';
 $('bars').innerHTML=bars.map(([label,rate,full])=>'<div class="bar" title="'+full+'"><span>'+label+'</span><i style="--rate:'+rate+'%"></i><em>'+pct(rate)+'%</em></div>').join('');
}
suites.forEach(([name],i)=>button('metrics',name+'<b>'+pct(rates[i])+'%</b><small>'+(i?'500 trials':'2,000 trials')+'</small>',()=>select(i)));
select(0);
const demos=[
 ['10','Moka pot','Turn on the stove and place the moka pot on it.','Extra objects'],
 ['spatial','Bowl','Move the black bowl from the center of the table to the plate.','Table texture'],
 ['object','Orange juice','Put the orange juice in the basket.','Dimmer lighting'],
 ['goal','Drawer','Open the top drawer and put the bowl inside.','Camera viewpoint']
];
const movie=$('movie'), reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
let speed=1,manual=false;
function play(){movie.play().catch(()=>{});}
function switchDemo(i){
 const [id,,text,variant]=demos[i];
 mark($('choices').children,$('choices').children[i]);
 $('instruction').textContent=text;$('variation').textContent=variant;
 if(movie.getAttribute('src')!=='assets/'+id+'.mp4'){
  movie.poster='assets/'+id+'.jpg';movie.src='assets/'+id+'.mp4';movie.defaultPlaybackRate=speed;movie.playbackRate=speed;
 }
 manual=false;
}
demos.forEach((d,i)=>button('choices',d[1],()=>{switchDemo(i);play()}));
switchDemo(0);
const speeds=document.querySelectorAll('[data-rate]');
for(const el of speeds)el.onclick=()=>{speed=Number(el.dataset.rate);movie.defaultPlaybackRate=speed;movie.playbackRate=speed;mark(speeds,el)};
mark(speeds,speeds[1]);
movie.addEventListener('ratechange',()=>{speed=movie.playbackRate;mark(speeds,Array.from(speeds).find(el=>Number(el.dataset.rate)===speed))});
movie.addEventListener('pause',()=>{if(movie.getBoundingClientRect().bottom>100&&movie.getBoundingClientRect().top<innerHeight)manual=true});
movie.addEventListener('play',()=>manual=false);
if(!reduced)new IntersectionObserver(([entry])=>{if(entry.intersectionRatio>.25&&!manual)play();else if(!entry.isIntersecting)movie.pause()},{threshold:[0,.25]}).observe(movie);
function nav(){
 let current='results';
 for(const id of ['demos','model'])if($(id).getBoundingClientRect().top<innerHeight*.35)current=id;
 if(scrollY+innerHeight>=document.documentElement.scrollHeight-2)current='model';
 document.querySelectorAll('.section').forEach(a=>a.classList.toggle('active',a.hash==='#'+current));
}
addEventListener('scroll',nav,{passive:true});nav();
