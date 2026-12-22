const r=Object.freeze({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"});function c(e){return String(e??"").replace(/[&<>"']/g,t=>r[t])}export{c as e};
