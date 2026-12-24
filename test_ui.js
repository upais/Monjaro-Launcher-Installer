// Local bridge simulation. Executes no ADB or system commands.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync(__dirname+'/build/ui.html','utf8');
assert(html.includes('id="check">Проверить Launcher</button><button id="engineering">'));
let reply='';let active='787dc040db7d8ec7a339c01dfc8e310d8e8fcc098c9690bd5d22834240727b20';
const fields={},events=[],items=[],api={
 property:w=>w?'on':'off',connect:()=>{events.push('+');return ''},disconnect:()=>{},poll:()=>events.shift(),push:s=>{
 items.push(s);if(s==='su\n')return true;
 const id=s.match(/BEGIN%s\\n' (MT\w+);/)[1];
 const body=s.includes('id -u')?'0':'PATH /system/priv-app/oneOS_Launcher3/oneOS_Launcher3.apk\nMOUNT ro\nACTIVE '+active+'\n'+reply+'\nDONE';
 const data=Buffer.from('echo\b\r\nBEGIN'+id+'\r\n'+body+'\r\n\r\n'+id+':0\r\n');
 for(let p=0;p<data.length;p+=17)events.push('@'+data.subarray(p,p+17).toString('base64'));
 return true
 }};
const ctx=vm.createContext({document:{getElementById:id=>fields[id]??={textContent:'',hidden:false,style:{}}},window:{Tools:api},Date,TextDecoder,Uint8Array,atob,setTimeout,clearTimeout,setInterval,console});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
(async()=>{
 let opened=0;
 api.openEngineering=()=>{opened++;return ''};
 fields.engineering.onclick();assert.equal(opened,1);assert.equal(items.length,0);
 api.openEngineering=()=>{throw new Error('missing')};
 fields.engineering.onclick();assert(fields.summary.textContent.includes('вручную'));
 fields.activate.onclick();assert(fields.prop.textContent.includes('активирован'));
 await fields.check.onclick();assert(fields.summary.textContent.includes('MOD v2'),fields.summary.textContent);
 for(let id of ['v1','v2','original','backup','restore','clear']){
  await fields[id].onclick();assert.equal(fields.dialog.hidden,false);fields.cancel.onclick();assert.equal(fields.dialog.hidden,true);
  assert(vm.runInContext("engineCommand('"+id+"')",ctx).includes('"$f" '+id+' "$p"'));
 }
 assert.equal(items.length,4);
 for(active of Object.values(vm.runInContext('sums',ctx))){
  await fields.backup.onclick();
  assert(fields.dialog.hidden && fields.summary.textContent.includes('уже есть в приложении'));
  assert(items[items.length-1].includes('"$f" check "$p"'));
 }
 reply='RESUME Системная версия';
 await fields.check.onclick();assert(!fields.dialog.hidden && fields.cancel.textContent==='Отменить восстановление');
 reply='CANCELLED Системная версия оставлена.';await fields.cancel.onclick();assert(items.at(-1).includes('"$f" cancel_restore "') && fields.summary.textContent.includes('оставлена'));
 reply='RESUME Системная версия';await fields.check.onclick();
 reply='RESTORED /data/app/launcher';await fields.confirm.onclick();assert(items.at(-1).includes('"$f" restore "') && fields.summary.textContent.includes('восстановлен'));
 await fields.v2.onclick();assert(fields.cancel.textContent==='Отмена');fields.cancel.onclick();
 fields.connect.onclick();api.connect=()=>'refused';
 await fields.check.onclick();assert(fields.summary.textContent.includes('перезагрузите Android'));
 assert(fields.summary.textContent.includes('«Инженерное меню» и проверьте, включён ли ADB'));
 assert(!fields.engineering.disabled);
 api.openEngineering=()=>{opened++;return ''};fields.engineering.onclick();assert.equal(opened,2);
 console.log('UI PASS');process.exit(0)
})().catch(e=>{console.error(e);process.exit(1)});
