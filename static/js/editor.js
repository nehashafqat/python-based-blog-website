(() => {
 const title=document.getElementById('title'),content=document.getElementById('content'),tags=document.getElementById('tags');
 const titleResults=document.getElementById('title-results'),tagResults=document.getElementById('tag-results');
 const csrf=document.querySelector('input[name="csrf_token"]')?.value;
 async function requestSuggestions(endpoint,payload,target,key,input){
  target.replaceChildren();const loading=document.createElement('span');loading.textContent='Preparing suggestions…';target.append(loading);
  try{const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-CSRFToken':csrf||''},body:JSON.stringify(payload)});
   const data=await response.json();if(!response.ok)throw new Error(data.error||'Suggestions could not be generated.');
   target.replaceChildren();const label=document.createElement('span');label.textContent=(data.source==='ai'?'AI suggestions:':'Suggestions:')+' ';target.append(label);
   (data[key]||[]).forEach(value=>{const button=document.createElement('button');button.type='button';button.textContent=value;button.addEventListener('click',()=>{if(key==='tags'){const existing=input.value.split(',').map(x=>x.trim()).filter(Boolean);if(!existing.includes(value))existing.push(value);input.value=existing.join(', ');}else input.value=value;});target.append(button);});
   if(!data[key]?.length)target.textContent='No suggestions found. Try adding more content.';
  }catch(error){target.textContent=error.message;}
 }
 document.getElementById('title-ai')?.addEventListener('click',()=>requestSuggestions('/api/ai/titles',{topic:content.value||title.value},titleResults,'suggestions',title));
 document.getElementById('tags-ai')?.addEventListener('click',()=>requestSuggestions('/api/ai/tags',{content:content.value},tagResults,'tags',tags));
})();